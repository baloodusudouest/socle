"""0.17.0, revue d'Ultron sur la partie serveur du lot 0 (points R1 à R18 et /health). Valeurs inventées."""
import shutil
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import journal as historique
from app import main, maison
from app.config import Config
from app.journal import Journal, PlusAnnulable

MOT_DE_PASSE = "mot-de-passe-de-test"
RACINE = Path(__file__).resolve().parent.parent


def demarrer(tmp_path, monkeypatch=None):
    main.ETAT.clear()
    main.ETAT["cfg"] = Config(password=MOT_DE_PASSE, data=tmp_path, static=tmp_path / "static", attente_connexion=False)
    return TestClient(main.app)


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("MAISON_JETON", "jeton-commun-de-test")
    monkeypatch.setattr(maison, "TACHES", maison.Taches())
    with demarrer(tmp_path) as c:
        assert c.post("/api/connexion", json={"mot_de_passe": MOT_DE_PASSE}).status_code == 200
        yield c
    main.ETAT.clear()


@pytest.fixture()
def j(tmp_path):
    return Journal(tmp_path / "j" / "journal.db")


# ---------------------------------------------------------------- R1 masquage

@pytest.mark.parametrize("texte,reste", [
    ("échec {'api_key': 'valeur-1234'}", "valeur-1234"),
    ('échec {"webhook": "https://192.0.2.5/x"}', "192.0.2.5"),
    ("POST /webhook/AbC123xyz a échoué", "AbC123xyz"),
    ("POST https://192.0.2.5/hooks/T0k3nSecret?x=1", "T0k3nSecret"),
    ("webhook=https://192.0.2.5/abc", "192.0.2.5"),
    ("api_key: valeur-1234", "valeur-1234"),
])
def test_masquer_secrets_formes_du_journal(texte, reste):
    assert reste not in maison.masquer_secrets(texte)


def test_le_journal_masque_phrase_et_detail(j):
    j.ecrire("x", "Envoi vers /webhook/AbC123xyz", "externe", detail="{'api_key': 'valeur-1234'}")
    ligne = j.lister()["lignes"][0]
    assert "AbC123xyz" not in ligne["phrase"] and "valeur-1234" not in ligne["detail"]


def test_migrer_ne_recopie_jamais_un_champ_secret(j):
    j.migrer([{"phrase": "Ancienne", "webhook": "https://192.0.2.5/abc-secret", "api_key": "cle-secrete-1",
               "jeton_ancien": "jeton-secret-2", "lieu": "salon"}], cle="v1")
    ligne = j.lister()["lignes"][0]
    assert ligne["detail"] == "lieu : salon"
    brut = (j.chemin).read_bytes()
    assert b"abc-secret" not in brut and b"cle-secrete-1" not in brut and b"jeton-secret-2" not in brut


# ---------------------------------------------------------------- R2 annulations qui plantent

def test_route_annuler_panne_donne_502_avec_une_phrase(client):
    j = main.ETAT["journal"]

    def casse(avant, apres):
        raise RuntimeError("Connection refused vers http://192.0.2.9:8080")

    j.annuleur("service", casse)
    n = j.ecrire("service", "Un service touché", "ecran", annulable=True)
    r = client.post(f"/api/journal/{n}/annuler")
    assert r.status_code == 502 and "annulation a échoué" in r.json()["detail"] and "192.0.2.9" not in r.text
    assert j.ligne(n)["annulee"] is False


def test_geste_une_panne_n_empeche_ni_les_autres_ni_le_marquage(j):
    appels = []

    def defaire(avant, apres):
        if avant["n"] == 2:
            raise RuntimeError("service injoignable")
        appels.append(avant["n"])

    j.annuleur("s", defaire)
    with j.geste("Lot", "automatique") as g:
        for n in (1, 2, 3):
            j.ecrire("s", f"Ligne {n}", "automatique", avant={"n": n}, apres={}, annulable=True)
    r = j.annuler_geste(g)
    assert r["annulees"] == 2 and len(r["refusees"]) == 1 and r["refusees"][0].startswith("Ligne 2 : RuntimeError")
    assert sorted(appels) == [1, 3]
    marquees = {x["phrase"]: x["annulee"] for x in j.lister()["lignes"] if x["geste"] == g}
    assert marquees == {"Ligne 1": True, "Ligne 2": False, "Ligne 3": True}


def test_geste_tout_en_panne_leve_annulation_echouee(j):
    j.annuleur("s", lambda a, b: (_ for _ in ()).throw(RuntimeError("panne")))
    with j.geste("Lot", "automatique") as g:
        j.ecrire("s", "Ligne", "automatique", annulable=True)
    with pytest.raises(historique.AnnulationEchouee):
        j.annuler_geste(g)


def test_geste_interrompu_marque_quand_meme_ce_qui_est_fait(j):
    def defaire(avant, apres):
        if avant["n"] == 1:                      # la plus récente (n=3) passe, puis n=2 passe, puis n=1 interrompt
            raise KeyboardInterrupt

    j.annuleur("s", defaire)
    with j.geste("Lot", "automatique") as g:
        for n in (1, 2, 3):
            j.ecrire("s", f"Ligne {n}", "automatique", avant={"n": n}, apres={}, annulable=True)
    with pytest.raises(KeyboardInterrupt):
        j.annuler_geste(g)
    etat = {x["phrase"]: x["annulee"] for x in j.lister()["lignes"] if x["geste"] == g}
    assert etat == {"Ligne 1": False, "Ligne 2": True, "Ligne 3": True}
    assert j.lister()["lignes"][0]["phrase"] == "Annulé : Lot"


# ---------------------------------------------------------------- R3 journal en mode dégradé

def test_base_du_journal_illisible_l_appli_demarre_sans_journal(tmp_path, monkeypatch):
    monkeypatch.setattr(maison, "TACHES", maison.Taches())
    (tmp_path / "journal.db").mkdir()                              # impossible à ouvrir comme base
    with demarrer(tmp_path) as c:
        c.post("/api/connexion", json={"mot_de_passe": MOT_DE_PASSE})
        assert main.ETAT["journal"] is None and c.app.state.journal is None
        r = c.get("/api/journal")
        assert r.status_code == 503 and r.json()["detail"] == "Le journal n'est pas encore prêt."
        assert c.post("/api/journal/1/annuler").status_code == 503
        assert c.put("/api/reglages", json={"message_accueil": "Bonjour"}).status_code == 200     # le réglage passe
        assert c.get("/health").status_code == 200
    main.ETAT.clear()


def test_dossier_refuse_et_journal_absent(tmp_path, monkeypatch):
    monkeypatch.setattr(maison, "TACHES", maison.Taches())
    monkeypatch.setattr(main, "_inscriptible", lambda dossier: False)

    def refuse(chemin, horloge=None):
        raise sqlite3.OperationalError("unable to open database file")

    monkeypatch.setattr(historique, "Journal", refuse)
    with demarrer(tmp_path) as c:
        c.post("/api/connexion", json={"mot_de_passe": MOT_DE_PASSE})
        assert c.get("/api/etat").json()["donnees_ecriture"] is False
        assert c.get("/api/journal").status_code == 503
        assert not (tmp_path / "journal.db").exists()
        t = next(t for t in maison.TACHES.etat() if t["nom"] == main.TACHE_DONNEES)
        assert t["etat"] != "ok"
    main.ETAT.clear()


def test_l_essai_du_dossier_passe_avant_le_journal(tmp_path, monkeypatch):
    ordre = []
    monkeypatch.setattr(maison, "TACHES", maison.Taches())
    vrai = main.verifier_donnees
    monkeypatch.setattr(main, "verifier_donnees", lambda: ordre.append("dossier") or vrai())
    vrai_journal = historique.Journal

    def espion(chemin, horloge=None):
        ordre.append("journal")
        return vrai_journal(chemin, horloge)

    monkeypatch.setattr(historique, "Journal", espion)
    with demarrer(tmp_path):
        assert ordre[:2] == ["dossier", "journal"]
    main.ETAT.clear()


# ---------------------------------------------------------------- R4, R5 reprise

def test_la_purge_ne_touche_pas_aux_lignes_reprises(tmp_path):
    t = [datetime(2026, 12, 20, 11, 0, tzinfo=timezone.utc)]
    j = Journal(tmp_path / "j.db", horloge=lambda: t[0])
    j.migrer([{"phrase": "Ancienne reprise", "le": "2020-01-01T10:00:00+00:00"}], cle="v1")
    j.ecrire("x", "Vieille ligne ordinaire", "ecran")
    t[0] += timedelta(days=500)
    assert j.conserver() == 1
    assert [x["phrase"] for x in j.lister()["lignes"]] == ["Ancienne reprise"]


def test_migrer_exige_une_cle(j):
    with pytest.raises(TypeError):
        j.migrer([{"phrase": "A"}])
    for cle in ("", "  ", None):
        with pytest.raises(ValueError):
            j.migrer([{"phrase": "A"}], cle=cle)
    assert j.lister()["total"] == 0


# ---------------------------------------------------------------- R6 noms

def test_l_en_tete_de_journal_py_dit_comment_l_importer():
    assert "from . import journal as historique" in historique.__doc__
    assert main.historique is historique and main.journal.name == "socle"      # le logger garde son nom


# ---------------------------------------------------------------- R7 secrets au nom anodin

def test_un_secret_au_nom_non_detecte_ne_sort_jamais(tmp_path, monkeypatch):
    """Ni exclus de la sauvegarde, ni nom suspect : seule la déclaration `secrets` le protège."""
    monkeypatch.setenv("MAISON_JETON", "jeton-commun-de-test")
    monkeypatch.setattr(maison, "TACHES", maison.Taches())
    assert not maison.est_secret("adresse_piscine")
    monkeypatch.setattr(main, "REGLAGES_DEFAUTS", {**main.REGLAGES_DEFAUTS, "adresse_piscine": ""})
    monkeypatch.setattr(main, "REGLAGES_SECRETS", ("webhook_demo", "adresse_piscine"))
    monkeypatch.setattr(main, "EXCLUS_SAUVEGARDE", ())
    valeur = "https://192.0.2.7/piscine/valeur-inventee-88ee"
    main.ETAT.clear()
    main.ETAT["lire_anneau"] = lambda adresse, jeton: (
        {"dates": ["2026-11-15"]} if "?le=" not in adresse else
        {"le": "2026-11-15", "version": "0.16.1",
         "reglages": {"message_accueil": "ancien", "adresse_piscine": "https://192.0.2.99/autre"}})
    main.ETAT["cfg"] = Config(password=MOT_DE_PASSE, data=tmp_path, static=tmp_path / "static", attente_connexion=False)
    with TestClient(main.app) as c:
        c.post("/api/connexion", json={"mot_de_passe": MOT_DE_PASSE})
        assert c.put("/api/reglages", json={"adresse_piscine": valeur}).json()["reglages"]["adresse_piscine"] == \
            {"regle": True, "fin": "88ee"}
        s = c.get("/externe/sauvegarde", headers={"Authorization": "Bearer jeton-commun-de-test"})
        assert "adresse_piscine" not in s.json()["reglages"] and valeur not in s.text
        voir = c.get("/api/restaurer", params={"le": "2026-11-15"}).json()
        assert [d["cle"] for d in voir["differences"]] == ["message_accueil"] and valeur not in str(voir)
        c.post("/api/restaurer", json={"le": "2026-11-15"})
        assert main.ETAT["reglages"].get("adresse_piscine") == valeur
    main.ETAT.clear()


def test_publics_retire_les_secrets_declares(tmp_path):
    r = maison.Reglages(tmp_path / "r.json", {"a": "x", "b": ""}, secrets=("b",))
    assert r.publics() == {"a": "x"} and set(r.tout()) == {"a", "b"}


# ---------------------------------------------------------------- R8 bornes

def test_page_et_numero_bornes(client):
    for page in ("0", "-3", "100001", "99999999999999999999"):
        r = client.get("/api/journal", params={"page": page})
        assert r.status_code == 400, page
    assert client.get("/api/journal", params={"page": "100000"}).status_code == 200
    for n in ("0", "-5", "99999999999999999999", str(2**63)):
        assert client.post(f"/api/journal/{n}/annuler").status_code == 404, n
    assert client.post("/api/journal/geste/" + "x" * 500 + "/annuler").status_code == 404


# ---------------------------------------------------------------- R9, R10 réglages sous verrou

def test_changer_si_refuse_sans_attendu_et_si_la_valeur_a_bouge(tmp_path):
    r = maison.Reglages(tmp_path / "r.json", {"a": "un", "n": 1})
    with pytest.raises(maison.ValeurChangee):
        r.changer_si({}, {"a": "x"})
    with pytest.raises(maison.ValeurChangee):
        r.changer_si({"a": "autre"}, {"a": "x"})
    assert r.get("a") == "un"
    r.changer_si({"a": "un"}, {"a": "deux"})
    assert r.get("a") == "deux"
    with pytest.raises(maison.ValeurRefusee):
        r.changer_si({"a": "deux"}, {"n": "pas un entier"})
    assert r.get("a") == "deux"


def test_defaire_un_reglage_sans_apres_est_refuse(client):
    j = main.ETAT["journal"]
    n = j.ecrire("reglage", "Réglage modifié : x", "ecran", avant={"message_accueil": "x"}, apres={}, annulable=True)
    with pytest.raises(PlusAnnulable):
        j.annuler(n)
    assert main.ETAT["reglages"].get("message_accueil") == ""


def test_changer_avec_avant_rend_l_avant_pris_sous_le_verrou(tmp_path):
    r = maison.Reglages(tmp_path / "r.json", {"a": "un", "b": "b"})
    avant, apres = r.changer_avec_avant({"a": "deux"})
    assert avant == {"a": "un", "b": "b"} and apres == {"a": "deux", "b": "b"}
    assert r.changer({"a": "trois"}) == {"a": "trois", "b": "b"}


# ---------------------------------------------------------------- R11, R12 masques et fin

SECRET = "https://192.0.2.7/hooks/valeur-inventee-9f3a"


@pytest.mark.parametrize("v", ["...9f3a", "● ● ● ●", "●●●●9f3a", "\u200b••••", "\u200b\u200d …9f3a", "  \u00a0•••",
                               "Réglé (…9f3a)", "x ●9f3a y", "valeur ...9f3a"])
def test_masques_refuses(tmp_path, v):
    r = maison.Reglages(tmp_path / "r.json", {"a": ""}, secrets=("a",))
    r.changer({"a": SECRET})
    with pytest.raises(maison.ValeurRefusee) as e:
        r.changer({"a": v})
    assert e.value.champ == "a" and r.get("a") == SECRET


@pytest.mark.parametrize("v", [True, False, 12, 1.5, ["x"], {"a": 1}])
def test_un_secret_texte_refuse_le_reste(tmp_path, v):
    r = maison.Reglages(tmp_path / "r.json", {"a": ""}, secrets=("a",))
    with pytest.raises(maison.ValeurRefusee):
        r.changer({"a": v})
    assert r.get("a") == ""


def test_une_vraie_valeur_qui_contient_des_points_passe(tmp_path):
    r = maison.Reglages(tmp_path / "r.json", {"a": ""}, secrets=("a",))
    r.changer({"a": "https://exemple.invalide/x...y/9f3a"})
    assert r.get("a").endswith("9f3a")                       # pas de signe juste avant la fin : pas un masque


def test_fin_montree_seulement_au_dela_de_seize_caracteres(tmp_path):
    assert maison.FIN_SECRET_MIN == 16
    r = maison.Reglages(tmp_path / "r.json", {"a": ""}, secrets=("a",))
    r.changer({"a": "x" * 15})
    assert r.vue()["a"] == {"regle": True, "fin": ""}
    r.changer({"a": "y" * 12 + "wxyz"})
    assert r.vue()["a"] == {"regle": True, "fin": "wxyz"}


# ---------------------------------------------------------------- R15 lignes non annulables nommées

def test_geste_nomme_les_lignes_non_annulables(j):
    j.annuleur("s", lambda a, b: None)
    with j.geste("Lot mixte", "automatique") as g:
        j.ecrire("s", "Ligne défaisable", "automatique", annulable=True)
        j.ecrire("s", "Ligne sans retour", "automatique", annulable=False)
    r = j.annuler_geste(g)
    assert r["annulees"] == 1 and r["refusees"] == ["Ligne sans retour : ne peut pas être annulée"]


# ---------------------------------------------------------------- R16 montage

def test_monter_refuse_une_route_fourre_tout_deja_montee():
    app = FastAPI()

    @app.get("/{chemin:path}")
    def tout(chemin: str):
        return {}

    with pytest.raises(RuntimeError, match="AVANT la route fourre-tout"):
        historique.monter(app, lambda r: True, lambda q="": None)


def test_monter_accepte_une_appli_sans_fourre_tout(tmp_path):
    app = FastAPI()
    j = Journal(tmp_path / "j.db")
    historique.monter(app, lambda r: True, lambda q="": None, j)

    @app.get("/{chemin:path}")
    def tout(chemin: str):
        return {"page": chemin}

    c = TestClient(app)
    assert c.get("/api/journal").json()["total"] == 0 and c.get("/autre").json() == {"page": "autre"}


def test_l_annuleur_recoit_la_garde_de_l_appli(tmp_path):
    app = FastAPI()
    j = Journal(tmp_path / "j.db")
    garde = lambda q="": None  # noqa: E731
    historique.monter(app, lambda r: True, garde, j)
    assert j.exiger_ecriture is garde


# ---------------------------------------------------------------- R17 date de restauration

@pytest.mark.parametrize("le", ["2026-13-45", "2026-02-30", "0000-00-00", "2026-00-10"])
def test_restaurer_refuse_une_date_impossible(client, le):
    assert client.get("/api/restaurer", params={"le": le}).status_code == 400
    assert client.post("/api/restaurer", json={"le": le}).status_code == 400


# ---------------------------------------------------------------- R18 amorcer

def test_amorcer_ignore_une_reussite_future():
    h = [1_800_000_000.0]
    reg = maison.Taches(horloge=lambda: h[0])
    reg.declarer("boucle", 3600)
    reg.amorcer("boucle", h[0] + 3600)
    e = reg.etat()[0]
    assert e["derniere_reussite"] is None and e["etat"] == "jamais"
    reg.amorcer("boucle", h[0])                              # « maintenant » exactement : acceptée
    assert reg.etat()[0]["etat"] == "ok"


# ---------------------------------------------------------------- /health : fichiers communs

def test_health_donne_les_versions_des_fichiers_communs(client):
    s = client.get("/health").json()
    f = s["fichiers_communs"]
    assert set(f) == {"maison", "journal", "paperless"}
    assert all(v == {"version_socle": maison.VERSION_SOCLE, "retouche": False} for v in f.values())


def test_health_signale_une_copie_retouchee_ou_absente(tmp_path, monkeypatch):
    dossier = tmp_path / "app"
    dossier.mkdir()
    for nom in ("maison.py", "journal.py"):
        shutil.copyfile(RACINE / "app" / nom, dossier / nom)       # pas de paperless.py : cette appli n'en a pas
    monkeypatch.setattr(maison, "__file__", str(dossier / "maison.py"))
    monkeypatch.setattr(maison, "_COMMUNS_CACHE", {})
    assert maison.fichiers_communs() == {"maison": {"version_socle": maison.VERSION_SOCLE, "retouche": False},
                                         "journal": {"version_socle": maison.VERSION_SOCLE, "retouche": False}}
    texte = (dossier / "journal.py").read_text(encoding="utf-8")
    (dossier / "journal.py").write_text(texte.replace('ORIGINES = ("ecran"', 'ORIGINES = ("ecran", "pirate"'), encoding="utf-8")
    f = maison.fichiers_communs()
    assert f["journal"]["retouche"] is True and f["maison"]["retouche"] is False
    assert "retouche" in maison.sante()["fichiers_communs"]["journal"]
