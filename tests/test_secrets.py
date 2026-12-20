"""0.17.0 (charte § 3.9) : un réglage secret n'est jamais renvoyé, ni sauvegardé, ni noté avec sa valeur.
Valeurs inventées (adresse en 192.0.2.x, plage réservée à la documentation)."""
import json

import pytest
from fastapi.testclient import TestClient

from app import main, maison
from app.config import Config

MOT_DE_PASSE = "mot-de-passe-de-test"
SECRET = "https://192.0.2.7/hooks/valeur-inventee-9f3a"
FIN = "9f3a"


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("MAISON_JETON", "jeton-commun-de-test")
    main.ETAT.clear()
    main.ETAT["cfg"] = Config(password=MOT_DE_PASSE, data=tmp_path, static=tmp_path / "static", attente_connexion=False)
    with TestClient(main.app) as c:
        assert c.post("/api/connexion", json={"mot_de_passe": MOT_DE_PASSE}).status_code == 200
        yield c
    main.ETAT.clear()


def poser(client, valeur=SECRET):
    r = client.put("/api/reglages", json={"webhook_demo": valeur})
    assert r.status_code == 200, r.text
    return r


def test_get_ne_rend_jamais_la_valeur(client):
    assert client.get("/api/reglages").json()["reglages"]["webhook_demo"] == {"regle": False, "fin": ""}
    r = poser(client)
    assert r.json()["reglages"]["webhook_demo"] == {"regle": True, "fin": FIN}
    lu = client.get("/api/reglages")
    assert lu.json()["reglages"]["webhook_demo"] == {"regle": True, "fin": FIN}
    assert SECRET not in lu.text and SECRET not in r.text and "192.0.2.7" not in lu.text + r.text


def test_la_valeur_est_bien_gardee_cote_serveur(client, tmp_path):
    poser(client)
    assert main.ETAT["reglages"].get("webhook_demo") == SECRET
    assert json.loads((tmp_path / "reglages.json").read_text())["webhook_demo"] == SECRET


def test_put_vide_ou_absent_ne_change_rien(client):
    poser(client)
    for corps in ({"webhook_demo": ""}, {"webhook_demo": "   "}, {"message_accueil": "autre chose"}, {}):
        r = client.put("/api/reglages", json=corps)
        assert r.status_code == 200
        assert r.json()["reglages"]["webhook_demo"] == {"regle": True, "fin": FIN}
    assert main.ETAT["reglages"].get("webhook_demo") == SECRET


@pytest.mark.parametrize("masque", ["••••9f3a", "• • • •", "…9f3a", "  …9f3a", "••••"])
def test_un_masque_est_refuse_avec_le_champ(client, masque):
    poser(client)
    r = client.put("/api/reglages", json={"webhook_demo": masque, "message_accueil": "ne doit pas passer"})
    assert r.status_code == 400
    corps = r.json()
    assert corps["champ"] == "webhook_demo" and "masque" in corps["detail"]
    assert main.ETAT["reglages"].get("webhook_demo") == SECRET
    assert main.ETAT["reglages"].get("message_accueil") == ""          # refus entier : rien d'appliqué


def test_null_efface(client):
    poser(client)
    r = client.put("/api/reglages", json={"webhook_demo": None})
    assert r.status_code == 200 and r.json()["reglages"]["webhook_demo"] == {"regle": False, "fin": ""}
    assert main.ETAT["reglages"].get("webhook_demo") == ""


def test_un_secret_court_ne_montre_pas_de_fin(client):
    poser(client, "abcd")
    assert client.get("/api/reglages").json()["reglages"]["webhook_demo"] == {"regle": True, "fin": ""}


def test_un_secret_se_remplace_par_une_nouvelle_valeur(client):
    poser(client)
    poser(client, "https://192.0.2.8/hooks/autre-valeur-1b2c")
    assert client.get("/api/reglages").json()["reglages"]["webhook_demo"] == {"regle": True, "fin": "1b2c"}


def test_mauvais_type_donne_aussi_le_champ(client):
    r = client.put("/api/reglages", json={"afficher_mesures": "oui"})
    assert r.status_code == 400 and r.json()["champ"] == "afficher_mesures"
    r = client.put("/api/reglages", json={"webhook_demo": {"a": 1}})
    assert r.status_code == 400 and r.json()["champ"] == "webhook_demo"


def test_sauvegarde_sans_le_secret(client):
    poser(client)
    s = client.get("/externe/sauvegarde", headers={"Authorization": "Bearer jeton-commun-de-test"})
    assert s.status_code == 200
    assert "webhook_demo" not in s.json()["reglages"] and SECRET not in s.text and FIN not in s.text
    assert s.json()["ecartes"] == []                       # retiré avant la sauvegarde : ni la valeur ni même son nom


def test_une_restauration_ne_touche_jamais_au_secret(client):
    poser(client)
    main.ETAT["lire_anneau"] = lambda adresse, jeton: (
        {"dates": ["2026-11-15"]} if "?le=" not in adresse else
        {"le": "2026-11-15", "version": "0.16.1", "reglages": {"message_accueil": "ancien", "webhook_demo": "https://192.0.2.99/x"}})
    voir = client.get("/api/restaurer", params={"le": "2026-11-15"}).json()
    assert [d["cle"] for d in voir["differences"]] == ["message_accueil"]
    client.post("/api/restaurer", json={"le": "2026-11-15"})
    assert main.ETAT["reglages"].get("webhook_demo") == SECRET


def test_le_secret_n_entre_ni_au_journal_ni_dans_les_routes_de_l_anneau(client, tmp_path):
    poser(client)
    lignes = client.get("/api/journal").json()["lignes"]
    assert lignes and all(SECRET not in json.dumps(ligne) and FIN not in json.dumps(ligne) for ligne in lignes)
    base = (tmp_path / "journal.db").read_bytes()
    assert SECRET.encode() not in base and FIN.encode() not in base
    for adresse in ("/api/maison/services", "/api/maison/a-traiter"):
        assert SECRET not in client.get(adresse).text


def test_reglages_declares_secrets_doivent_exister_en_texte(tmp_path):
    with pytest.raises(ValueError):
        maison.Reglages(tmp_path / "r.json", {"a": True}, secrets=("a",))
    with pytest.raises(ValueError):
        maison.Reglages(tmp_path / "r.json", {"a": ""}, secrets=("absent",))


def test_vue_d_un_reglage_secret_dont_le_nom_est_anodin(tmp_path):
    """Une clé secrète qui n'a pas l'air d'un secret (nom ordinaire) est masquée aussi."""
    r = maison.Reglages(tmp_path / "r.json", {"adresse_piscine": ""}, secrets=("adresse_piscine",))
    r.changer({"adresse_piscine": "valeur-inventee-longue-77ab"})
    assert r.vue() == {"adresse_piscine": {"regle": True, "fin": "77ab"}}
    assert r.tout() == {"adresse_piscine": "valeur-inventee-longue-77ab"}
    # la sauvegarde ne la connaît pas par son nom : l'appli la met dans `exclus` (main.EXCLUS_SAUVEGARDE le fait seul)
    assert "adresse_piscine" in maison.reglages_publics(r.tout())
    assert "adresse_piscine" not in maison.reglages_publics(r.tout(), exclus=r.secrets)
