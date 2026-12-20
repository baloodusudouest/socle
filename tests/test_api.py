"""Tests du socle : santé, garde des routes, connexion, déconnexion, synthèse."""
import pytest
from fastapi.testclient import TestClient

from app import main
from app.config import Config

MOT_DE_PASSE = "mot-de-passe-de-test"


@pytest.fixture()
def client(tmp_path):
    main.ETAT.clear()
    main.ETAT["cfg"] = Config(password=MOT_DE_PASSE, data=tmp_path, static=tmp_path / "static",
                              attente_connexion=False)
    with TestClient(main.app) as c:
        yield c
    main.ETAT.clear()


def connecter(client):
    r = client.post("/api/connexion", json={"mot_de_passe": MOT_DE_PASSE})
    assert r.status_code == 200


def test_sante_publique(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["ok"] is True


def test_api_fermee_sans_connexion(client):
    assert client.get("/api/synthese").status_code == 401
    assert client.get("/api/session").json()["connecte"] is False


def test_mauvais_mot_de_passe_refuse(client):
    r = client.post("/api/connexion", json={"mot_de_passe": "faux"})
    assert r.status_code == 401
    assert client.get("/api/synthese").status_code == 401


def test_connexion_puis_synthese(client):
    connecter(client)
    s = client.get("/api/synthese").json()
    assert len(s["appels_par_minute"]) == 12
    assert s["appels_total"] >= 2
    assert s["donnees_inscriptibles"] is True
    assert 0 <= s["disque"]["pourcentage"] <= 100
    assert r_no_store(client)


def r_no_store(client):
    return client.get("/api/session").headers["cache-control"] == "no-store"


def test_deconnexion_invalide_les_anciens_cookies(client, tmp_path):
    connecter(client)
    ancien = client.cookies.get("socle_session")
    assert client.post("/api/deconnexion").status_code == 200
    client.cookies.set("socle_session", ancien)
    assert client.get("/api/synthese").status_code == 401
    # La génération est écrite sur disque : elle survit à un redémarrage
    assert (tmp_path / "session_generation").read_text() == "1"


def test_cookie_falsifie_refuse(client):
    client.cookies.set("socle_session", "0.9999999999.deadbeef")
    assert client.get("/api/synthese").status_code == 401


def test_interface_non_compilee_signalee(client):
    r = client.get("/")
    assert r.status_code == 404 and "non compilée" in r.json()["detail"]


def test_lecture_seule_dans_la_session_et_l_etat(client):
    import dataclasses
    connecter(client)
    assert client.get("/api/session").json()["lecture_seule"] is False
    assert client.get("/api/etat").json() == {"donnees_ecriture": True, "lecture_seule": False,
                                              "origine_lecture_seule": ""}
    main.ETAT["cfg"] = dataclasses.replace(main.ETAT["cfg"], lecture_seule=True, origine_lecture_seule="maison")
    assert client.get("/api/session").json()["lecture_seule"] is True
    assert client.get("/api/etat").json() == {"donnees_ecriture": True, "lecture_seule": True,
                                              "origine_lecture_seule": "maison"}
    assert client.get("/api/synthese").status_code == 200           # la lecture continue


def test_lecture_seule_refuse_avant_d_ecrire(client):
    """Un annuleur qui touche un service appelle `exiger_ecriture` : refus 409 avant toute écriture (le journal, lui,
    ne refuse rien d'office : l'annuleur des réglages reste permis)."""
    import dataclasses
    connecter(client)
    journal = main.ETAT["journal"]
    journal.annuleur("service", lambda avant, apres: main.exiger_ecriture("un service"))
    n = journal.ecrire("service", "Un service touché", "ecran", annulable=True)
    main.ETAT["cfg"] = dataclasses.replace(main.ETAT["cfg"], lecture_seule=True)
    r = client.post(f"/api/journal/{n}/annuler")
    assert r.status_code == 409 and "lecture seule" in r.json()["detail"]
    assert journal.ligne(n)["annulee"] is False


def test_la_route_du_fichier_temoin_n_existe_plus(client, tmp_path):
    connecter(client)
    assert client.post("/api/essai-ecriture").status_code in (404, 405)
    assert not (tmp_path / "temoin.txt").exists()


def test_cookie_secure_seulement_en_https(client):
    """Audit du 17/11/2026 : en https (direct, X-Forwarded-Proto ou origine), le cookie porte « Secure »."""
    r = client.post("/api/connexion", json={"mot_de_passe": MOT_DE_PASSE})
    assert "secure" not in r.headers["set-cookie"].lower()
    r = client.post("/api/connexion", json={"mot_de_passe": MOT_DE_PASSE}, headers={"X-Forwarded-Proto": "https"})
    assert "secure" in r.headers["set-cookie"].lower()
    r = client.post("/api/connexion", json={"mot_de_passe": MOT_DE_PASSE}, headers={"Origin": "https://nas.exemple.ts.net:8090"})
    assert "secure" in r.headers["set-cookie"].lower()


def test_adresse_de_programme_inconnue_repond_404(client, tmp_path):
    """0.12.5 (audit du 12/12/2026) : /api, /ha, /externe inconnus répondent 404 en JSON, jamais la page d'accueil."""
    statique = tmp_path / "static"
    statique.mkdir()
    (statique / "index.html").write_text("<!doctype html><title>socle</title>")
    connecter(client)
    for adresse in ("/api/nexiste-pas", "/api/a-traiter-v2/1", "/ha/nexiste-pas", "/externe/nexiste-pas", "/api"):
        r = client.get(adresse)
        assert r.status_code == 404, adresse
        assert r.headers["content-type"].startswith("application/json"), adresse
        assert r.json()["detail"] == "Adresse inconnue.", adresse
    # l'interface, elle, répond toujours, même pour un écran inconnu (le routage se fait dans la page)
    for adresse in ("/", "/ecran-inconnu", "/apiculture"):
        r = client.get(adresse)
        assert r.status_code == 200 and "<title>socle</title>" in r.text, adresse


def test_adresse_inconnue_sans_session_reste_fermee(client):
    assert client.get("/api/nexiste-pas").status_code == 401
