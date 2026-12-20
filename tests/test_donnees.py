"""0.17.0 (charte § 8 « Lignes d'état ») : le dossier de données s'essaie au démarrage puis toutes les heures ;
plus de route « fichier témoin » ; l'état est lu par GET /api/etat ; un refus devient une tuile « À traiter »."""
import asyncio
import dataclasses

import pytest
from fastapi.testclient import TestClient

from app import main, maison
from app.config import Config

MOT_DE_PASSE = "mot-de-passe-de-test"


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(maison, "TACHES", maison.Taches())
    main.ETAT.clear()
    main.ETAT["cfg"] = Config(password=MOT_DE_PASSE, data=tmp_path, static=tmp_path / "static", attente_connexion=False)
    with TestClient(main.app) as c:
        assert c.post("/api/connexion", json={"mot_de_passe": MOT_DE_PASSE}).status_code == 200
        yield c
    main.ETAT.clear()


def tuiles(client):
    return client.get("/api/maison/a-traiter").json()


def test_etat_normal_au_demarrage(client):
    assert client.get("/api/etat").json() == {"donnees_ecriture": True, "lecture_seule": False, "origine_lecture_seule": ""}
    assert tuiles(client)["tuiles"] == [] and tuiles(client)["total"] == 0


def test_etat_ferme_sans_session(tmp_path):
    main.ETAT.clear()
    main.ETAT["cfg"] = Config(password=MOT_DE_PASSE, data=tmp_path, static=tmp_path / "static", attente_connexion=False)
    with TestClient(main.app) as c:
        assert c.get("/api/etat").status_code == 401
    main.ETAT.clear()


def test_l_essai_ecriture_au_demarrage_laisse_le_dossier_propre(client, tmp_path):
    assert not (tmp_path / ".essai-ecriture").exists() and not (tmp_path / "temoin.txt").exists()


def test_un_dossier_refuse_au_demarrage_se_voit_tout_de_suite(tmp_path, monkeypatch):
    monkeypatch.setattr(maison, "TACHES", maison.Taches())
    monkeypatch.setattr(main, "_inscriptible", lambda dossier: False)
    main.ETAT.clear()
    main.ETAT["cfg"] = Config(password=MOT_DE_PASSE, data=tmp_path, static=tmp_path / "static", attente_connexion=False)
    with TestClient(main.app) as c:
        c.post("/api/connexion", json={"mot_de_passe": MOT_DE_PASSE})
        assert c.get("/api/etat").json()["donnees_ecriture"] is False
        assert tuiles(c)["tuiles"] == [{"id": "donnees", "nom": "Dossier de données", "nombre": 1,
                                        "lien": "#/a-traiter?tuile=donnees"}]
    main.ETAT.clear()


def test_un_refus_apparait_puis_disparait_quand_le_dossier_revient(client, monkeypatch):
    monkeypatch.setattr(main, "_inscriptible", lambda dossier: False)
    with pytest.raises(OSError):                              # le tour échoue quand l'écriture est refusée
        main.verifier_donnees()
    assert client.get("/api/etat").json()["donnees_ecriture"] is False
    t = tuiles(client)                                        # l'« À traiter » est recalculé tout de suite (oublier)
    assert [x["id"] for x in t["tuiles"]] == ["donnees"] and t["total"] == 1
    assert "/" not in t["tuiles"][0]["nom"] and "data" not in t["tuiles"][0]["nom"].lower()   # nom générique, aucun chemin
    monkeypatch.setattr(main, "_inscriptible", lambda dossier: True)
    assert main.verifier_donnees() is True
    assert client.get("/api/etat").json()["donnees_ecriture"] is True
    assert tuiles(client)["tuiles"] == []


def test_un_vrai_refus_d_ecriture_du_systeme(client, tmp_path, monkeypatch):
    """Sans monter de faux : l'essai échoue réellement quand le dossier n'existe plus."""
    import shutil
    shutil.rmtree(tmp_path)
    with pytest.raises(OSError):
        main.verifier_donnees()
    tmp_path.mkdir()
    assert main.verifier_donnees() is True


def test_la_lecture_seule_n_est_pas_un_refus_du_dossier(client):
    main.ETAT["cfg"] = dataclasses.replace(main.ETAT["cfg"], lecture_seule=True, origine_lecture_seule="appli")
    assert client.get("/api/etat").json() == {"donnees_ecriture": True, "lecture_seule": True,
                                              "origine_lecture_seule": "appli"}
    assert tuiles(client)["tuiles"] == []


def test_la_tache_horaire_est_declaree_et_essayee_au_demarrage(client):
    t = next(t for t in maison.TACHES.etat() if t["nom"] == main.TACHE_DONNEES)
    assert t["type"] == "reguliere" and t["periode_s"] == 3600 and t["etat"] == "ok" and t["derniere_reussite"]
    sante = client.get("/health").json()
    assert main.TACHE_DONNEES in [x["nom"] for x in sante["taches"]]


def test_la_boucle_horaire_refait_l_essai_sous_la_tache(client, monkeypatch):
    vues, appels = [], []
    monkeypatch.setattr(main, "verifier_donnees", lambda: appels.append(1) or True)

    async def dormir(s):
        vues.append(s)

    asyncio.run(main.surveiller_donnees(dormir=dormir, tours=3))
    assert vues == [3600, 3600, 3600] and len(appels) == 3


def test_la_boucle_horaire_survit_a_une_erreur(client, monkeypatch):
    def casse():
        raise RuntimeError("volume parti")

    monkeypatch.setattr(main, "verifier_donnees", casse)

    async def dormir(s):
        pass

    asyncio.run(main.surveiller_donnees(dormir=dormir, tours=2))
    t = next(t for t in maison.TACHES.etat(avec_messages=True) if t["nom"] == main.TACHE_DONNEES)
    assert t["derniere_erreur"] and "volume parti" in t["message"]


def test_plus_de_route_fichier_temoin(client, tmp_path):
    assert client.post("/api/essai-ecriture").status_code in (404, 405)
    assert not (tmp_path / "temoin.txt").exists()
    assert "essai_ecriture" not in vars(main)


def test_un_refus_fait_echouer_le_tour_de_la_tache(tmp_path, monkeypatch):
    """Au démarrage : l'appli démarre quand même, mais la tâche est en erreur dans /health (message à la clé commune)."""
    monkeypatch.setattr(maison, "TACHES", maison.Taches())
    monkeypatch.setattr(main, "_inscriptible", lambda dossier: False)
    main.ETAT.clear()
    main.ETAT["cfg"] = Config(password=MOT_DE_PASSE, data=tmp_path, static=tmp_path / "static", attente_connexion=False)
    with TestClient(main.app) as c:
        t = next(t for t in maison.TACHES.etat(avec_messages=True) if t["nom"] == main.TACHE_DONNEES)
        assert t["derniere_erreur"] and t["derniere_reussite"] is None and "refuse l'écriture" in t["message"]
        assert c.get("/health").status_code == 200
    main.ETAT.clear()


def test_ecriture_refusee_et_effacement_refuse_sont_distingues(tmp_path, monkeypatch):
    assert main._essai_ecriture(tmp_path) == "ok" and not (tmp_path / ".essai-ecriture").exists()
    assert main._essai_ecriture(tmp_path / "absent") == "ecriture"
    vrai_unlink = type(tmp_path).unlink

    def casse(self, *a, **k):
        if self.name == ".essai-ecriture":
            raise PermissionError("effacement refusé")
        return vrai_unlink(self, *a, **k)

    monkeypatch.setattr(type(tmp_path), "unlink", casse)
    assert main._essai_ecriture(tmp_path) == "effacement"
    assert main._inscriptible(tmp_path) is True                # l'écriture passe : ce n'est pas un refus du dossier
    monkeypatch.undo()
    (tmp_path / ".essai-ecriture").unlink()
