"""0.17.0 (charte § 11) : journal commun app/journal.py — écriture, pages, annulation « seulement si inchangé »,
gestes, purge, reprise d'un ancien historique, lecture seule, routes. Données inventées."""
import asyncio
import dataclasses
import sqlite3
import threading
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app import journal as historique
from app import main, maison
from app.config import Config
from app.journal import Journal, LigneInconnue, PlusAnnulable

MOT_DE_PASSE = "mot-de-passe-de-test"


class Horloge:
    def __init__(self):
        self.t = datetime(2026, 12, 20, 11, 6, 0, tzinfo=timezone(timedelta(hours=1)))

    def __call__(self):
        return self.t

    def avance(self, **kw):
        self.t += timedelta(**kw)


@pytest.fixture()
def h():
    return Horloge()


@pytest.fixture()
def j(tmp_path, h):
    return Journal(tmp_path / "donnees" / "journal.db", horloge=h)


class Valeurs:
    """Une « appli » minimale : un dictionnaire de valeurs, et ce qui les remet seulement si elles n'ont pas bougé."""

    def __init__(self, j):
        self.v = {"a": 1, "b": 1}
        self.appels = []
        j.annuleur("valeur", self.defaire)

    def defaire(self, avant, apres):
        self.appels.append((avant, apres))
        if any(self.v.get(k) != x for k, x in apres.items()):
            raise PlusAnnulable("La valeur a changé depuis : rien n'a été remis.")
        self.v.update(avant)


# ---------------------------------------------------------------- écrire et lire

def test_ecrire_et_lister_le_plus_recent_en_haut(j, h):
    a = j.ecrire("x", "Première chose", "ecran")
    h.avance(minutes=5)
    b = j.ecrire("x", "Seconde chose", "automatique", service="immich", detail="clé=valeur")
    page = j.lister()
    assert [ligne["id"] for ligne in page["lignes"]] == [b, a]
    assert page["total"] == 2 and page["page"] == 1 and page["pages"] == 1
    ligne = page["lignes"][0]
    assert set(ligne) == {"id", "le", "phrase", "origine", "service", "annulable", "annulee", "geste", "detail", "geste_annulables"}
    assert ligne["le"] == "2026-12-20T11:11:00+01:00"                  # ISO avec fuseau
    assert ligne["phrase"] == "Seconde chose" and ligne["origine"] == "automatique" and ligne["service"] == "immich"
    assert ligne["annulable"] is False and ligne["annulee"] is False and ligne["geste"] is None
    assert ligne["detail"] == "clé=valeur"


def test_origine_et_phrase_controlees(j):
    with pytest.raises(ValueError):
        j.ecrire("x", "Phrase", "ailleurs")
    with pytest.raises(ValueError):
        j.ecrire("x", "   ", "ecran")
    with pytest.raises(ValueError):
        j.lister(origine="ailleurs")
    assert j.lister()["total"] == 0


def test_la_phrase_et_le_detail_masquent_les_secrets_et_sont_bornes(j):
    j.ecrire("x", "Envoi vers https://nom:motdepasse@192.0.2.5/x fait " + "m" * 400, "externe",
             detail="token=abcdef123456 et " + "d" * 3000)
    ligne = j.lister()["lignes"][0]
    assert "motdepasse" not in ligne["phrase"] and len(ligne["phrase"]) <= historique.LONGUEUR_PHRASE
    assert "abcdef123456" not in ligne["detail"] and len(ligne["detail"]) <= historique.LONGUEUR_DETAIL


def test_pagination_et_filtre_par_origine(j, h):
    for i in range(125):
        h.avance(seconds=1)
        j.ecrire("x", f"Ligne {i}", "ecran" if i % 5 else "automatique")
    p1 = j.lister()
    assert p1["total"] == 125 and p1["pages"] == 3 and len(p1["lignes"]) == 50
    assert p1["lignes"][0]["phrase"] == "Ligne 124"
    p3 = j.lister(page=3)
    assert len(p3["lignes"]) == 25 and p3["lignes"][-1]["phrase"] == "Ligne 0"
    assert j.lister(page=4)["lignes"] == [] and j.lister(page=4)["pages"] == 3
    auto = j.lister(origine="automatique")
    assert auto["total"] == 25 and auto["pages"] == 1 and {x["origine"] for x in auto["lignes"]} == {"automatique"}
    assert j.lister(origine="externe") == {"lignes": [], "total": 0, "page": 1, "pages": 1}


def test_une_base_existante_est_reprise(tmp_path, h):
    chemin = tmp_path / "journal.db"
    Journal(chemin, horloge=h).ecrire("x", "Déjà là", "ecran")
    assert Journal(chemin, horloge=h).lister()["total"] == 1


def test_une_ecriture_qui_echoue_n_laisse_pas_de_transaction_ouverte(j, monkeypatch):
    """Leçon § 25 : après une erreur au milieu d'une écriture, la suivante passe (rien de laissé ouvert, rien de gardé)."""
    vrai = historique._json

    def casse(v):
        if v == {"casse": True}:
            raise RuntimeError("disque plein simulé")
        return vrai(v)

    monkeypatch.setattr(historique, "_json", casse)
    with pytest.raises(RuntimeError):
        j.ecrire("x", "Ne doit pas rester", "ecran", avant={"casse": True})
    assert j.lister()["total"] == 0
    j.ecrire("x", "Celle-ci passe", "ecran")
    assert [x["phrase"] for x in j.lister()["lignes"]] == ["Celle-ci passe"]


def test_ecritures_en_parallele(j):
    def ecrire(n):
        for i in range(20):
            j.ecrire("x", f"fil {n} ligne {i}", "automatique")

    fils = [threading.Thread(target=ecrire, args=(n,)) for n in range(5)]
    [f.start() for f in fils]
    [f.join() for f in fils]
    assert j.lister()["total"] == 100


# ---------------------------------------------------------------- annuler

def test_annuler_remet_et_ajoute_une_ligne(j, h):
    app = Valeurs(j)
    app.v["a"] = 2
    n = j.ecrire("valeur", "Valeur a changée", "ecran", avant={"a": 1}, apres={"a": 2}, annulable=True)
    assert j.lister()["lignes"][0]["annulable"] is True
    h.avance(minutes=1)
    r = j.annuler(n)
    assert app.v["a"] == 1 and r["id"] == n
    lignes = j.lister()["lignes"]
    assert lignes[0]["phrase"] == "Annulé : Valeur a changée" and lignes[0]["id"] == r["nouvelle"]
    assert lignes[0]["annulable"] is False and lignes[0]["origine"] == "ecran"
    ancienne = next(x for x in lignes if x["id"] == n)
    assert ancienne["annulee"] is True and ancienne["annulable"] is False


def test_annuler_refuse_si_la_valeur_a_change(j):
    app = Valeurs(j)
    app.v["a"] = 2
    n = j.ecrire("valeur", "Valeur a changée", "ecran", avant={"a": 1}, apres={"a": 2}, annulable=True)
    app.v["a"] = 3                                           # quelqu'un d'autre l'a changée depuis
    with pytest.raises(PlusAnnulable, match="a changé depuis"):
        j.annuler(n)
    assert app.v["a"] == 3                                   # rien touché
    ligne = j.ligne(n)
    assert ligne["annulee"] is False and ligne["annulable"] is True        # la ligne reste, on peut réessayer
    assert j.lister()["total"] == 1                          # pas de ligne « Annulé »


def test_annuler_deux_fois_et_cas_refuses(j):
    app = Valeurs(j)
    app.v["a"] = 2
    n = j.ecrire("valeur", "Valeur a changée", "ecran", avant={"a": 1}, apres={"a": 2}, annulable=True)
    j.annuler(n)
    with pytest.raises(PlusAnnulable, match="Déjà annulé"):
        j.annuler(n)
    simple = j.ecrire("valeur", "Pas annulable", "ecran", avant={"a": 1}, apres={"a": 1})
    with pytest.raises(PlusAnnulable):
        j.annuler(simple)
    sans_annuleur = j.ecrire("inconnu", "Sans annuleur", "ecran", annulable=True)
    with pytest.raises(PlusAnnulable):
        j.annuler(sans_annuleur)
    with pytest.raises(LigneInconnue):
        j.annuler(9999)
    assert len(app.appels) == 1


def test_une_erreur_de_l_annuleur_ne_marque_rien(j):
    def casse(avant, apres):
        raise RuntimeError("service injoignable")

    j.annuleur("valeur", casse)
    n = j.ecrire("valeur", "x", "ecran", avant={}, apres={}, annulable=True)
    with pytest.raises(historique.AnnulationEchouee):
        j.annuler(n)
    assert j.ligne(n)["annulee"] is False and j.lister()["total"] == 1


def test_geste_groupe_annule_d_un_coup(j, h):
    app = Valeurs(j)
    with j.geste("Rangement de la nuit", "automatique") as g:
        for k in ("a", "b"):
            app.v[k] = 2
            h.avance(seconds=1)
            j.ecrire("valeur", f"Valeur {k} rangée", "automatique", avant={k: 1}, apres={k: 2}, annulable=True)
    hors = j.ecrire("valeur", "Hors geste", "ecran")
    lignes = {x["phrase"]: x for x in j.lister()["lignes"]}
    assert lignes["Valeur a rangée"]["geste"] == lignes["Valeur b rangée"]["geste"] == g
    assert lignes["Hors geste"]["geste"] is None
    h.avance(minutes=1)
    r = j.annuler_geste(g)
    assert r == {"geste": g, "annulees": 2, "refusees": []}
    assert app.v == {"a": 1, "b": 1}
    assert [a[1] for a in app.appels] == [{"b": 2}, {"a": 2}]            # la plus récente d'abord
    haut = j.lister()["lignes"][0]
    assert haut["phrase"] == "Annulé : Rangement de la nuit"
    assert all(x["annulee"] for x in j.lister()["lignes"] if x["geste"] == g)
    with pytest.raises(PlusAnnulable, match="Déjà annulé"):
        j.annuler_geste(g)
    assert j.ligne(hors)["annulee"] is False


def test_geste_en_partie_refuse(j, h):
    app = Valeurs(j)
    with j.geste("Lot", "automatique") as g:
        for k in ("a", "b"):
            app.v[k] = 2
            h.avance(seconds=1)
            j.ecrire("valeur", f"Valeur {k} changée", "automatique", avant={k: 1}, apres={k: 2}, annulable=True)
    app.v["a"] = 9                                                      # a a bougé depuis
    r = j.annuler_geste(g)
    assert r["annulees"] == 1 and len(r["refusees"]) == 1 and "Valeur a changée" in r["refusees"][0]
    assert app.v == {"a": 9, "b": 1}
    # rien n'a pu être défait : refus entier
    app.v["b"] = 7
    with pytest.raises(PlusAnnulable):
        j.annuler_geste(g)


def test_geste_inconnu_ou_non_annulable(j):
    with pytest.raises(LigneInconnue):
        j.annuler_geste("nexistepas")
    with j.geste("Rien d'annulable", "externe") as g:
        j.ecrire("x", "Une ligne", "externe")
    with pytest.raises(PlusAnnulable):
        j.annuler_geste(g)
    with pytest.raises(ValueError):
        with j.geste("x", "ailleurs"):
            pass


def test_gestes_imbriques_dans_des_fils_distincts(j):
    vus = {}

    def faire(nom):
        with j.geste(nom, "automatique") as g:
            j.ecrire("x", f"ligne de {nom}", "automatique")
            vus[nom] = g

    fils = [threading.Thread(target=faire, args=(n,)) for n in ("un", "deux")]
    [f.start() for f in fils]
    [f.join() for f in fils]
    par_phrase = {x["phrase"]: x["geste"] for x in j.lister()["lignes"]}
    assert par_phrase["ligne de un"] == vus["un"] != vus["deux"] == par_phrase["ligne de deux"]


# ---------------------------------------------------------------- entretien

def test_purge_des_lignes_trop_vieilles(j, h):
    j.ecrire("x", "Très ancienne", "ecran")
    with j.geste("Vieux lot", "automatique"):
        j.ecrire("x", "Ancienne du lot", "automatique")
    h.avance(days=300)
    j.ecrire("x", "Moyenne", "ecran")
    h.avance(days=120)                                 # la première a maintenant 420 jours, la moyenne 120
    j.ecrire("x", "Récente", "ecran")
    assert j.conserver() == 2
    assert [x["phrase"] for x in j.lister()["lignes"]] == ["Récente", "Moyenne"]
    assert j.conserver() == 0
    with sqlite3.connect(j.chemin) as c:
        assert c.execute("SELECT COUNT(*) FROM gestes").fetchone()[0] == 0     # le geste vide est purgé aussi
    assert j.conserver(jours=10) == 1                  # durée réglable


def test_purge_de_nuit_sous_la_tache_du_registre(j, monkeypatch):
    monkeypatch.setattr(maison, "TACHES", maison.Taches())
    vues = []
    ordre = []
    instants = iter([datetime.now(timezone.utc) + timedelta(hours=5), datetime.now(timezone.utc)])
    monkeypatch.setattr(maison, "prochaine_copie", lambda heure: ordre.append(heure) or next(instants))

    async def dormir(s):
        vues.append(s)
        monkeypatch.setattr(historique, "datetime", _Apres)         # le temps a passé : la cible est atteinte

    class _Apres(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime.now(tz) + timedelta(hours=6)

    j.ecrire("x", "Récente", "ecran")
    asyncio.run(j.planifier_purge(dormir=dormir, tours=1))
    assert ordre == [historique.HEURE_PURGE] and vues == [3600]         # par morceaux d'une heure au plus
    t = next(t for t in maison.TACHES.etat() if t["nom"] == historique.TACHE_PURGE)
    assert t["periode_s"] == 86400 and t["derniere_reussite"] and t["etat"] == "ok"


def test_purge_de_nuit_survit_a_une_erreur(j, monkeypatch):
    monkeypatch.setattr(maison, "TACHES", maison.Taches())

    async def dormir(s):
        pass

    monkeypatch.setattr(maison, "prochaine_copie", lambda heure: datetime.now(timezone.utc))

    def casse(jours):
        raise RuntimeError("base verrouillée")

    monkeypatch.setattr(j, "conserver", casse)
    asyncio.run(j.planifier_purge(dormir=dormir, tours=2))
    t = next(t for t in maison.TACHES.etat(avec_messages=True) if t["nom"] == historique.TACHE_PURGE)
    assert t["derniere_erreur"] and "base verrouillée" in t["message"]


# ---------------------------------------------------------------- reprise d'un ancien historique

def test_migrer_sans_perte_et_non_annulable(j):
    anciennes = [
        {"le": "2025-03-04T09:15:00+01:00", "phrase": "Ancienne ligne un", "service": "immich", "ancien_id": 41},
        {"texte": "Ancienne ligne deux", "origine": "automatique", "detail": "résumé", "operateur": "nuit"},
        {"phrase": "Sans date ni origine", "origine": "inconnue"},
    ]
    assert j.migrer(anciennes, cle="test") == 3
    lignes = {x["phrase"]: x for x in j.lister()["lignes"]}
    un = lignes["Ancienne ligne un"]
    assert un["le"] == "2025-03-04T09:15:00+01:00" and un["annulable"] is False and un["service"] == "immich"
    assert "ancien_id : 41" in un["detail"]                                   # champ inconnu gardé, rien de perdu
    deux = lignes["Ancienne ligne deux"]
    assert deux["origine"] == "automatique" and "résumé" in deux["detail"] and "operateur : nuit" in deux["detail"]
    assert lignes["Sans date ni origine"]["origine"] == "ecran"
    assert [x["phrase"] for x in j.lister()["lignes"]][-1] == "Ancienne ligne un"      # classées par date
    with pytest.raises(PlusAnnulable):
        j.annuler(un["id"])


def test_migrer_une_seule_fois_et_tout_ou_rien(j):
    assert j.migrer([{"phrase": "A"}], cle="v1") == 1
    assert j.migrer([{"phrase": "A"}], cle="v1") == 0
    assert j.lister()["total"] == 1
    with pytest.raises(ValueError):
        j.migrer([{"phrase": "B"}, "pas un dictionnaire"], cle="v2")
    assert j.lister()["total"] == 1
    assert j.migrer([{"phrase": "B"}], cle="v2") == 1                          # la clé du lot raté n'est pas consommée


def test_date_courte():
    assert historique.date_courte("2026-12-20") == "20 déc. 2026"
    assert historique.date_courte("2026-03-04T10:00:00+01:00") == "4 mars 2026"


# ---------------------------------------------------------------- routes

@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("MAISON_JETON", "jeton-commun-de-test")
    main.ETAT.clear()
    main.ETAT["cfg"] = Config(password=MOT_DE_PASSE, data=tmp_path, static=tmp_path / "static", attente_connexion=False)
    with TestClient(main.app) as c:
        assert c.post("/api/connexion", json={"mot_de_passe": MOT_DE_PASSE}).status_code == 200
        yield c
    main.ETAT.clear()


def test_routes_fermees_sans_session(tmp_path, monkeypatch):
    main.ETAT.clear()
    main.ETAT["cfg"] = Config(password=MOT_DE_PASSE, data=tmp_path, static=tmp_path / "static", attente_connexion=False)
    with TestClient(main.app) as c:
        assert c.get("/api/journal").status_code == 401
        assert c.post("/api/journal/1/annuler").status_code == 401
        assert c.post("/api/journal/geste/abc/annuler").status_code == 401
    main.ETAT.clear()


def test_changer_un_reglage_s_ecrit_et_s_annule(client):
    client.put("/api/reglages", json={"message_accueil": "Bonjour"})
    page = client.get("/api/journal").json()
    ligne = page["lignes"][0]
    assert ligne["phrase"] == "Réglage modifié : Message d'accueil" and ligne["origine"] == "ecran"
    assert ligne["annulable"] is True and "message_accueil" not in ligne["phrase"]
    assert client.get("/api/journal", params={"origine": "externe"}).json()["total"] == 0
    r = client.post(f"/api/journal/{ligne['id']}/annuler")
    assert r.status_code == 200 and r.json()["ok"] is True and r.json()["id"] == ligne["id"]
    assert client.get("/api/reglages").json()["reglages"]["message_accueil"] == ""
    haut = client.get("/api/journal").json()["lignes"][0]
    assert haut["phrase"] == "Annulé : Réglage modifié : Message d'accueil" and haut["id"] == r.json()["nouvelle"]


def test_annuler_un_reglage_change_depuis_est_refuse_en_409(client):
    client.put("/api/reglages", json={"message_accueil": "Un"})
    premiere = client.get("/api/journal").json()["lignes"][0]["id"]
    client.put("/api/reglages", json={"message_accueil": "Deux"})
    r = client.post(f"/api/journal/{premiere}/annuler")
    assert r.status_code == 409 and "a changé depuis" in r.json()["detail"]
    assert client.get("/api/reglages").json()["reglages"]["message_accueil"] == "Deux"
    assert client.post(f"/api/journal/{premiere}/annuler").status_code == 409


def test_un_changement_sans_effet_n_ecrit_rien(client):
    client.put("/api/reglages", json={"message_accueil": ""})
    client.put("/api/reglages", json={"webhook_demo": ""})
    assert client.get("/api/journal").json()["total"] == 0


def test_restaurer_s_ecrit_et_s_annule(client):
    main.ETAT["lire_anneau"] = lambda adresse, jeton: (
        {"dates": ["2026-11-15"]} if "?le=" not in adresse else
        {"le": "2026-11-15", "version": "0.16.1", "reglages": {"message_accueil": "ancien", "afficher_mesures": False}})
    client.post("/api/restaurer", json={"le": "2026-11-15"})
    ligne = client.get("/api/journal").json()["lignes"][0]
    assert ligne["phrase"].startswith("Réglages restaurés depuis la sauvegarde du 15 nov. 2026")
    assert "Affichage des mesures" in ligne["phrase"] and ligne["annulable"] is True
    assert client.post(f"/api/journal/{ligne['id']}/annuler").status_code == 200
    r = client.get("/api/reglages").json()["reglages"]
    assert r["message_accueil"] == "" and r["afficher_mesures"] is True


def test_routes_refus_clairs(client):
    assert client.post("/api/journal/9999/annuler").status_code == 404
    assert client.post("/api/journal/geste/inconnu/annuler").status_code == 404
    assert client.get("/api/journal", params={"origine": "ailleurs"}).status_code == 400
    assert client.get("/api/journal", params={"page": "x"}).status_code == 422
    client.put("/api/reglages", json={"message_accueil": "Bonjour"})
    n = client.get("/api/journal").json()["lignes"][0]["id"]
    client.post(f"/api/journal/{n}/annuler")
    r = client.post(f"/api/journal/{n}/annuler")
    assert r.status_code == 409 and r.json()["detail"] == "Déjà annulé."
    assert r.headers["cache-control"] == "no-store"


def test_route_de_geste(client):
    j = main.ETAT["journal"]
    app = Valeurs(j)
    app.v["a"] = 2
    with j.geste("Lot de test", "automatique") as g:
        j.ecrire("valeur", "Valeur a changée", "automatique", avant={"a": 1}, apres={"a": 2}, annulable=True)
    r = client.post(f"/api/journal/geste/{g}/annuler")
    assert r.status_code == 200 and r.json() == {"ok": True, "geste": g, "annulees": 1, "refusees": []}
    assert app.v["a"] == 1
    assert client.post(f"/api/journal/geste/{g}/annuler").status_code == 409


def test_lecture_seule_les_reglages_restent_annulables_les_services_non(client):
    """Le journal ne refuse rien d'office en lecture seule : chaque annuleur décide (charte § 8)."""
    client.put("/api/reglages", json={"message_accueil": "Bonjour"})
    n = client.get("/api/journal").json()["lignes"][0]["id"]
    j = main.ETAT["journal"]
    j.annuleur("service", lambda avant, apres: main.exiger_ecriture("un service"))
    s = j.ecrire("service", "Un service touché", "ecran", annulable=True)
    main.ETAT["cfg"] = dataclasses.replace(main.ETAT["cfg"], lecture_seule=True)
    r = client.post(f"/api/journal/{s}/annuler")
    assert r.status_code == 409 and "lecture seule" in r.json()["detail"] and j.ligne(s)["annulee"] is False
    assert client.get("/api/journal").status_code == 200
    assert client.post(f"/api/journal/{n}/annuler").status_code == 200           # réglage interne : permis
    assert client.get("/api/reglages").json()["reglages"]["message_accueil"] == ""
    with j.geste("Lot de services", "automatique") as g:
        j.ecrire("service", "Un autre service touché", "automatique", annulable=True)
    r = client.post(f"/api/journal/geste/{g}/annuler")
    assert r.status_code == 409 and "lecture seule" in r.json()["detail"].lower()


def test_journal_avant_la_route_fourre_tout(client):
    """Une adresse /api/journal… ne tombe jamais dans « Adresse inconnue » de l'interface."""
    assert client.get("/api/journal").json()["lignes"] == []
    assert client.get("/api/journal/autre").status_code in (404, 405)


def test_le_journal_n_est_pas_lu_par_l_anneau(client):
    client.put("/api/reglages", json={"message_accueil": "Bonjour"})
    for adresse in ("/api/maison/services", "/api/maison/a-traiter"):
        assert "Réglage modifié" not in client.get(adresse).text


def test_empreinte_de_journal_py():
    assert maison.empreinte_calculee(historique.__file__) == maison.empreinte_ecrite(historique.__file__)


def test_geste_annulables_compte_tout_le_geste_hors_page(tmp_path):
    """F19 : `geste_annulables` = lignes annulables et non annulées du même geste, toutes pages comprises."""
    from app.journal import Journal
    j = Journal(tmp_path / "journal.db")
    with j.geste("Nuit", "automatique"):
        for i in range(3):
            j.ecrire("q", f"Ligne {i}", "automatique", annulable=True)
        j.ecrire("q", "Ligne fixe", "automatique", annulable=False)
    j.ecrire("q", "Seule", "ecran", annulable=True)
    page = j.lister(page=1, par_page=2)                       # le geste déborde sur la page suivante
    comptes = {l["phrase"]: l["geste_annulables"] for l in page["lignes"]}
    assert comptes["Seule"] == 0
    assert comptes["Ligne fixe"] == 3
    assert j.ligne(page["lignes"][1]["id"])["geste_annulables"] == page["lignes"][1]["geste_annulables"]


# ---------------------------------------------------------------- 0.17.6 : annuler la ligne vue, pas seulement le numéro

def test_annuler_refuse_une_ligne_qui_n_est_plus_celle_de_l_ecran(j):
    app = Valeurs(j)
    app.v["a"] = 2
    n = j.ecrire("valeur", "Valeur a changée", "ecran", avant={"a": 1}, apres={"a": 2}, annulable=True)
    vue = j.ligne(n)
    with pytest.raises(PlusAnnulable, match="a changé, recharge le Journal"):
        j.annuler(n, le="2026-01-01T00:00:00+01:00", phrase=vue["phrase"])      # base restaurée : autre date
    with pytest.raises(PlusAnnulable, match="a changé, recharge le Journal"):
        j.annuler(n, le=vue["le"], phrase="Une tout autre phrase")             # autre phrase
    assert app.v["a"] == 2 and j.ligne(n)["annulee"] is False                  # rien touché
    assert j.annuler(n, le=vue["le"], phrase=vue["phrase"])["id"] == n         # la bonne ligne passe
    assert app.v["a"] == 1


def test_route_annuler_verifie_la_ligne_vue_et_reste_compatible(client):
    client.put("/api/reglages", json={"message_accueil": "Bonjour"})
    ligne = client.get("/api/journal").json()["lignes"][0]
    r = client.post(f"/api/journal/{ligne['id']}/annuler", json={"le": "2020-01-01T00:00:00+01:00", "phrase": ligne["phrase"]})
    assert r.status_code == 409 and "recharge le Journal" in r.json()["detail"]
    assert client.get("/api/reglages").json()["reglages"]["message_accueil"] == "Bonjour"      # rien touché
    r = client.post(f"/api/journal/{ligne['id']}/annuler", json={"le": ligne["le"], "phrase": ligne["phrase"]})
    assert r.status_code == 200
    assert client.get("/api/reglages").json()["reglages"]["message_accueil"] == ""


def test_route_annuler_sans_corps_reste_acceptee(client):
    client.put("/api/reglages", json={"message_accueil": "Bonjour"})
    n = client.get("/api/journal").json()["lignes"][0]["id"]
    assert client.post(f"/api/journal/{n}/annuler").status_code == 200          # appli pas encore rediffusée


# ---------------------------------------------------------------- 0.17.8 : une annulation lente ne fige pas l'appli

def test_annulation_lente_ne_fige_pas_la_boucle(tmp_path):
    import time

    import httpx
    from fastapi import FastAPI

    app = FastAPI()
    j = Journal(tmp_path / "journal.db")
    j.annuleur("lent", lambda avant, apres: time.sleep(2))          # un service distant qui répond lentement
    n = j.ecrire("lent", "Chose lente", "ecran", avant={"a": 1}, apres={"a": 2}, annulable=True)

    @app.get("/health")
    async def sante():
        return {"ok": True}

    historique.monter(app, lambda request: True, lambda quoi: None, j)

    async def scenario():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as c:
            lent = asyncio.create_task(c.post(f"/api/journal/{n}/annuler"))
            await asyncio.sleep(0.3)                                 # l'annulation dort dans son fil
            debut = time.monotonic()
            r = await c.get("/health")
            attente = time.monotonic() - debut
            assert r.status_code == 200 and attente < 1.0, f"/health a attendu {attente:.2f} s"
            assert not lent.done()                                   # l'annulation n'est pas finie
            assert (await lent).status_code == 200

    asyncio.run(scenario())
    assert j.ligne(n)["annulee"] is True


# ---------------------------------------------------------------- 0.18.0 : annuler qui efface (appui maintenu)

def test_maintenir_porte_par_la_ligne_et_par_son_geste(j):
    Valeurs(j)
    simple = j.ecrire("valeur", "Date changée", "ecran", avant={"a": 0}, apres={"a": 1}, annulable=True)
    with j.geste("Dates de la nuit", "automatique"):
        ajout = j.ecrire("valeur", "Date ajoutée", "automatique", avant={"b": 0}, apres={"b": 1}, annulable=True,
                         maintenir=True)
        autre = j.ecrire("valeur", "Date corrigée", "automatique", avant={"a": 0}, apres={"a": 1}, annulable=True)
    fige = j.ecrire("valeur", "Sans retour", "ecran", maintenir=True)
    par_id = {ligne["id"]: ligne for ligne in j.lister()["lignes"]}
    assert "maintenir" not in par_id[simple] and "geste_maintenir" not in par_id[simple]
    assert "maintenir" not in par_id[fige]                              # rien à annuler : rien à maintenir
    assert par_id[ajout]["maintenir"] is True and par_id[ajout]["geste_maintenir"] is True
    assert "maintenir" not in par_id[autre] and par_id[autre]["geste_maintenir"] is True
    assert j.ligne(autre)["geste_maintenir"] is True
    j.annuler(ajout)
    assert "geste_maintenir" not in j.ligne(autre) and "maintenir" not in j.ligne(ajout)


def test_base_d_avant_gagne_la_colonne_sans_rien_perdre(tmp_path):
    chemin = tmp_path / "journal.db"
    ancien = historique.SCHEMA.replace(",\n    maintenir INTEGER NOT NULL DEFAULT 0", "")
    assert "maintenir" not in ancien
    cx = sqlite3.connect(chemin)
    cx.executescript(ancien)
    cx.execute("INSERT INTO lignes (ts, le, quoi, phrase, origine, annulable) VALUES "
               "(1, '2026-12-01T10:00:00+01:00', 'x', 'Ancienne ligne', 'ecran', 1)")
    cx.commit()
    cx.close()
    j = Journal(chemin)
    Journal(chemin)                                                      # deux démarrages : pas d'erreur
    n = j.ecrire("x", "Nouvelle", "ecran", annulable=True, maintenir=True)
    nouvelle, vieille = j.lister()["lignes"]
    assert nouvelle["id"] == n and nouvelle["maintenir"] is True
    assert vieille["phrase"] == "Ancienne ligne" and "maintenir" not in vieille
