"""Contrat 4 (socle 0.12.0) : nombres « À traiter » lus par l'Anneau (GET /api/maison/a-traiter)."""
from __future__ import annotations

import threading
import time

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import maison


def _appli(calcul, session=False, lien="#/a-traiter"):
    app = FastAPI()

    @app.middleware("http")
    async def garde(request, appel):                  # la garde de l'appli : tout fermé
        from starlette.responses import JSONResponse
        return JSONResponse({"detail": "garde"}, status_code=401)

    reg = maison.monter_a_traiter(app, calcul, lambda r: session, lien=lien)
    return TestClient(app), reg


def test_acces_cle_de_l_anneau_ou_session(monkeypatch):
    monkeypatch.setenv("ANNEAU_CLE", "cle-anneau")
    monkeypatch.setenv("MAISON_JETON", "jeton-commun")
    c, _ = _appli(lambda: [{"id": "doublons", "nom": "Doublons", "nombre": 2}])
    assert c.get("/api/maison/a-traiter").status_code == 401
    assert c.get("/api/maison/a-traiter", headers={"Authorization": "Bearer jeton-commun"}).status_code == 401
    r = c.get("/api/maison/a-traiter", headers={"Authorization": "Bearer cle-anneau"})
    assert r.status_code == 200 and r.headers["cache-control"] == "no-store"
    assert r.json()["tuiles"] == [{"id": "doublons", "nom": "Doublons", "nombre": 2, "lien": "#/a-traiter?tuile=doublons"}]
    assert r.json()["total"] == 2 and r.json()["contrat"] == maison.CONTRAT_A_TRAITER and r.json()["lien"] == "#/a-traiter"
    assert c.post("/api/maison/a-traiter", headers={"Authorization": "Bearer cle-anneau"}).status_code == 405
    c2, _ = _appli(lambda: [], session=True)
    assert c2.get("/api/maison/a-traiter").status_code == 200
    assert c2.get("/api/autre").json() == {"detail": "garde"}              # le reste passe par la garde


def test_tuiles_relues_et_nettoyees():
    brutes = [{"id": "ok", "nom": "Contacts", "nombre": 3}, {"id": "Majuscule", "nom": "x", "nombre": 1},
              {"id": "neg", "nom": "x", "nombre": -1}, {"id": "vrai", "nom": "x", "nombre": True},
              {"id": "ok", "nom": "doublon d'id", "nombre": 1}, "pas un dict",
              {"id": "adr", "nom": "Voir http://192.0.2.5:8000/x", "nombre": 0}]
    t = maison.tuiles_a_traiter(brutes, "#/traiter")
    assert [x["id"] for x in t] == ["ok", "adr"]
    assert "192.0.2.5" not in t[1]["nom"] and t[1]["lien"] == "#/traiter?tuile=adr"


def test_lien_doit_etre_une_route():
    with pytest.raises(ValueError):
        maison.ATraiter(lambda: [], lien="https://ailleurs")


def test_calcul_garde_une_minute_puis_oublie():
    appels = []
    horloge = [0.0]
    reg = maison.ATraiter(lambda: appels.append(1) or [{"id": "a", "nom": "A", "nombre": len(appels)}],
                          horloge=lambda: horloge[0])
    assert reg.lire()["total"] == 1 and reg.lire()["total"] == 1
    horloge[0] = 61
    assert reg.lire()["total"] == 2
    reg.oublier()
    assert reg.lire()["total"] == 3


def test_erreur_lisible_sans_secret():
    def casse():
        raise RuntimeError("Gramps injoignable sur http://192.0.2.9:5000 avec Bearer abc123")
    r = maison.ATraiter(casse).lire()
    assert r["tuiles"] == [] and "192.0.2.9" not in r["erreur"] and "abc123" not in r["erreur"]


def test_calcul_lent_ne_bloque_pas_la_reponse():
    feu = threading.Event()

    def lent():
        feu.wait(5)
        return [{"id": "a", "nom": "A", "nombre": 1}]
    reg = maison.ATraiter(lent)
    debut = time.monotonic()
    r = reg.lire(delai=0.2)
    assert time.monotonic() - debut < 2 and "erreur" in r
    feu.set()
    time.sleep(0.2)
    assert reg.lire()["total"] == 1
