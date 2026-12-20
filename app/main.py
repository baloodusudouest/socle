"""socle : squelette commun des applis (FastAPI + interface Svelte compilée).

Routes : /health (publique), /api/session, /api/connexion, /api/deconnexion, /api/etat (0.17.0 : dossier de
données et lecture seule), /api/changelog (0.17.0), /api/journal… (0.17.0, voir journal.py),
/api/synthese (mesures réelles du conteneur), /api/reglages et /api/restaurer (0.6.0),
/externe/sauvegarde (jeton commun, pour l'Anneau), /api/maison/services et
/api/maison/services/{id}/verifier (0.10.0, contrat 3 : session ou ANNEAU_CLE, voir maison.monter_services),
puis l'interface.
"""
from __future__ import annotations

import asyncio
import logging
import platform
import re
import shutil
import sqlite3
import time
from collections import Counter
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta
from importlib.metadata import version as version_paquet
from pathlib import Path

from fastapi import Body, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse

from . import __version__, journal as historique, maison
from .auth import COMMUN, DUREE, Sessions, en_https
from .config import APPLI, Config, charger

ETAT: dict = {}
PUBLIQUES = ("/api/connexion", "/api/session")
journal = logging.getLogger("socle")

# ---------------------------------------------------------------- réglages d'usage (0.6.0, contrat 2)
# Ce que l'utilisateur règle dans l'appli : jamais dans la stack. Le type de la valeur par défaut fixe le type.
REGLAGES_DEFAUTS = {
    "message_accueil": "",       # texte affiché en tête de la Synthèse
    "afficher_mesures": True,    # oui/non : le graphique des appels dans la Synthèse
    "webhook_demo": "",          # 0.17.0 : réglage SECRET de démonstration (adresse d'un webhook) ; jamais renvoyé
}
# Réglages secrets (0.17.0, charte § 3.9) : GET /api/reglages rend {"regle", "fin"}, jamais la valeur ; PUT : vide = aucun
# changement, masque (« •••• », « …abcd ») = 400, null = effacer. Hors sauvegarde, hors journal (pas de valeur gardée).
REGLAGES_SECRETS = ("webhook_demo",)
# Libellés du journal : ce que Julien lit (jamais le nom de la clé)
REGLAGES_LIBELLES = {"message_accueil": "Message d'accueil", "afficher_mesures": "Affichage des mesures",
                     "webhook_demo": "Adresse de notification"}
# Anciennes variables de la stack, lues UNE fois (premier démarrage) pour reprendre la valeur, puis plus jamais.
REGLAGES_VARIABLES = {"message_accueil": "APP_MESSAGE_ACCUEIL"}
# Clés à ne jamais sortir de l'appli, en plus de ce que maison.est_secret() écarte déjà (un nom de secret).
# Liste explicite même vide : une appli y met un réglage qui contient un chemin personnel, un nom de proche…
EXCLUS_SAUVEGARDE: tuple[str, ...] = tuple(k for k in REGLAGES_SECRETS if not maison.est_secret(k))
JOUR = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _fichier_generation(cfg: Config) -> Path:
    return cfg.data / "session_generation"


def _lire_generation(cfg: Config) -> int:
    try:
        return int(_fichier_generation(cfg).read_text().strip())
    except (OSError, ValueError):
        return 0


def _essai_ecriture(dossier: Path) -> str:
    """Écrit un fichier d'essai puis l'efface. « ok » ; « ecriture » : l'écriture est refusée (volume plein, en lecture
    seule, parti) ; « effacement » : l'écriture passe mais le fichier d'essai ne s'efface pas (le dossier reste utilisable)."""
    essai = dossier / ".essai-ecriture"
    try:
        essai.write_text("ok")
    except OSError:
        return "ecriture"
    try:
        essai.unlink()
    except OSError:
        return "effacement"
    return "ok"


def _inscriptible(dossier: Path) -> bool:
    resultat = _essai_ecriture(dossier)
    if resultat == "effacement":
        journal.warning("le dossier de données accepte l'écriture mais pas l'effacement du fichier d'essai")
    return resultat != "ecriture"


TACHE_DONNEES = "ecriture-du-dossier"
PERIODE_DONNEES_S = 3600
ID_TUILE_DONNEES = "donnees"


def verifier_donnees() -> bool:
    """Essaie d'écrire dans le dossier de données (fichier d'essai créé puis retiré) et garde le résultat dans ETAT.
    Au démarrage, puis toutes les heures (tâche « ecriture-du-dossier »). Un refus devient une tuile « À traiter », ET
    le tour échoue (OSError) : la tâche passe en erreur dans /health. Un fichier d'essai qui ne s'efface pas n'est pas
    un refus d'écriture (avertissement seulement)."""
    cfg = ETAT.get("cfg")
    if cfg is None:
        return False
    avant = ETAT.get("donnees_ecriture")
    ok = _inscriptible(cfg.data)
    ETAT["donnees_ecriture"] = ok
    if avant is not ok and "a_traiter" in ETAT:
        ETAT["a_traiter"].oublier()          # l'« À traiter » se recalcule à la prochaine lecture
    if not ok:
        journal.warning("le dossier de données refuse l'écriture")
        raise OSError("le dossier de données refuse l'écriture")
    return ok


def tuiles_a_traiter() -> list[dict]:
    """Le calcul « À traiter » du socle : une tuile seulement quand le dossier de données refuse l'écriture
    (nom générique, rien d'acceptable : il n'y a qu'à réparer le volume)."""
    if ETAT.get("donnees_ecriture", True):
        return []
    return [{"id": ID_TUILE_DONNEES, "nom": "Dossier de données", "nombre": 1}]


async def surveiller_donnees(dormir=asyncio.sleep, tours: int | None = None) -> None:
    """Boucle d'une heure (tâche régulière du registre TACHES) ; `dormir` et `tours` servent aux tests."""
    fait = 0
    while tours is None or fait < tours:
        await dormir(PERIODE_DONNEES_S)
        try:
            async with maison.TACHES.tour_async(TACHE_DONNEES):
                await asyncio.to_thread(verifier_donnees)
        except Exception as exc:                                  # noqa: BLE001 — la boucle ne meurt pas
            journal.warning("essai d'écriture du dossier de données raté (%s)", maison.message_erreur(exc))
        fait += 1


@asynccontextmanager
async def cycle(app: FastAPI):
    cfg = ETAT.get("cfg") or charger()
    cfg.data.mkdir(parents=True, exist_ok=True)
    ETAT.update(cfg=cfg, sessions=Sessions(APPLI, cfg.password, _lire_generation(cfg)),
                demarrage=datetime.now().astimezone(), debut=time.monotonic(),
                total=0, minutes=Counter())
    reglages = maison.Reglages(cfg.data / "reglages.json", REGLAGES_DEFAUTS, REGLAGES_VARIABLES, REGLAGES_SECRETS)
    for k in reglages.repris:      # le nom seulement : la valeur peut être personnelle
        journal.warning("réglage « %s » repris de la variable %s (dernière lecture de cette variable)",
                        k, REGLAGES_VARIABLES[k])
    ETAT["reglages"] = reglages
    ETAT.setdefault("lire_anneau", None)     # les tests y mettent un faux Anneau (argument lire= de maison)
    ETAT["a_traiter"] = A_TRAITER
    # 0.17.0 : le dossier de données s'essaie d'abord (au démarrage puis toutes les heures) ; un refus fait échouer le tour,
    # jamais le démarrage
    maison.TACHES.declarer(TACHE_DONNEES, PERIODE_DONNEES_S)
    try:
        with maison.TACHES.tour(TACHE_DONNEES):
            verifier_donnees()
    except OSError:
        pass                                  # déjà dit : ETAT["donnees_ecriture"] vaut False, la tâche est en erreur
    # journal commun (journal.db). Si la base ne s'ouvre pas (dossier refusé, fichier abîmé), l'appli démarre quand même :
    # journal absent (None), ses routes répondent 503 « Le journal n'est pas encore prêt. »
    try:
        app.state.journal = ETAT["journal"] = historique.Journal(cfg.data / "journal.db")
        ETAT["journal"].annuleur("reglage", _defaire_reglage)
    except (OSError, sqlite3.Error) as exc:
        app.state.journal = ETAT["journal"] = None
        journal.warning("journal indisponible (%s)", maison.message_erreur(exc))
    fonds = [asyncio.create_task(surveiller_donnees())]
    if ETAT["journal"] is not None:
        fonds.append(asyncio.create_task(ETAT["journal"].planifier_purge()))
    try:
        yield
    finally:
        for f in fonds:
            f.cancel()
        await asyncio.gather(*fonds, return_exceptions=True)


app = FastAPI(title=APPLI, version=__version__, lifespan=cycle, docs_url=None, redoc_url=None)


# ================================================================ sécurité

@app.middleware("http")
async def garde(request: Request, appel):
    # /externe/… n'est pas gardé ici : chaque route y vérifie le jeton commun elle-même.
    chemin = request.url.path
    if chemin.startswith("/api/"):
        if chemin not in PUBLIQUES and not ETAT["sessions"].connecte(request.cookies):
            return JSONResponse({"detail": "Connexion nécessaire."}, status_code=401)
        # Compteur réel affiché dans la synthèse
        ETAT["total"] += 1
        ETAT["minutes"][datetime.now().strftime("%H:%M")] += 1
    reponse = await appel(request)
    if chemin.startswith(("/api/", "/externe/")):
        reponse.headers["Cache-Control"] = "no-store"
    return reponse


class LectureSeule(Exception):
    """Écriture refusée : l'appli tourne en lecture seule (MAISON_LECTURE_SEULE, ou APP_LECTURE_SEULE pour elle seule)."""


def exiger_ecriture(quoi: str = "") -> None:
    """À appeler en tête de toute route, et de toute fonction, qui écrit chez un service extérieur
    (iCloud, Immich, fichiers d'une photothèque…). Le refus arrive avant toute trace dans un journal."""
    if ETAT["cfg"].lecture_seule:
        raise LectureSeule(f"Mode lecture seule : rien n'est écrit{' dans ' + quoi if quoi else ''}.")


# ================================================================ fiches « Connexion » (0.10.0, contrat 3)
# Une fiche par service extérieur : ce que l'appli y lit, ce qu'elle y écrit, la variable qui le relie, et un essai
# LÉGER (rien d'écrit, rien de payant, rien de réveillé). Le dossier de données n'est pas un service : il est dans
# Réglages. Le socle n'a qu'un service : l'Anneau (annuaire et sauvegardes, pour « Restaurer »).
SERVICES = maison.Services(APPLI)
SERVICES.ajouter(
    "anneau", "L'Anneau", genre="maison", cible="anneau",
    lit="L'annuaire des adresses des applis et les sauvegardes de nuit des réglages, pour « Restaurer ».",
    ecrit="Rien.",
    regle=lambda: bool(maison.jeton_a_envoyer()), reglage="MAISON_JETON",
    essai=lambda: maison.essai_http(maison.adresse_anneau()),
)
# Monté APRÈS la garde : le dernier middleware ajouté passe en premier (la garde ne voit pas ces deux routes).
maison.monter_services(app, SERVICES, lambda r: "sessions" in ETAT and ETAT["sessions"].connecte(r.cookies))
# 0.14.0 (contrat 4) : nombres « À traiter » lus par l'Anneau. Une appli passe ici le MÊME calcul que son écran :
# [{"id": "doublons", "nom": "Doublons", "nombre": 3}, …]. 0.17.0 : le socle y met le refus d'écriture du dossier de
# données (id « donnees », nom générique, jamais acceptable : il n'y a qu'à réparer le volume).
A_TRAITER = maison.monter_a_traiter(app, tuiles_a_traiter,
                                    lambda r: "sessions" in ETAT and ETAT["sessions"].connecte(r.cookies))


@app.exception_handler(LectureSeule)
async def _lecture_seule(_: Request, exc: LectureSeule):
    return JSONResponse({"detail": str(exc)}, status_code=409)


# ================================================================ public

@app.get("/health")
def sante(request: Request):
    # 0.9.0 : version_socle, taches, copie_base (maison.sante) ; messages d'erreur seulement avec le jeton commun
    # ou une session. Le socle n'a ni boucle ni base : taches vide, copie_base null.
    session_ok = "sessions" in ETAT and ETAT["sessions"].connecte(request.cookies)
    return {"ok": True, "version": __version__, **maison.sante(request, session_ok=session_ok)}


# ================================================================ connexion

@app.get("/api/session")
def session(request: Request):
    s = ETAT["sessions"]
    return {"connecte": s.connecte(request.cookies), "version": __version__,
            "lecture_seule": ETAT["cfg"].lecture_seule,
            "origine_lecture_seule": ETAT["cfg"].origine_lecture_seule}


@app.post("/api/connexion")
async def connexion(request: Request, corps: dict = Body(...)):
    s = ETAT["sessions"]
    if ETAT["cfg"].attente_connexion:
        await asyncio.sleep(s.attente())
    if not s.verifier_mot_de_passe(str(corps.get("mot_de_passe", ""))):
        raise HTTPException(401, "Mot de passe incorrect.")
    r = JSONResponse({"ok": True})
    r.set_cookie(s.cookie, s.creer(), max_age=DUREE, httponly=True, samesite="strict", secure=en_https(request))
    return r


@app.post("/api/deconnexion")
def deconnexion():
    s = ETAT["sessions"]
    s.generation += 1
    try:
        _fichier_generation(ETAT["cfg"]).write_text(str(s.generation))
    except OSError:
        pass  # volume en lecture seule : la déconnexion vaut jusqu'au prochain redémarrage
    r = JSONResponse({"ok": True})
    r.delete_cookie(s.cookie)
    r.delete_cookie(COMMUN)      # « Se déconnecter » ferme aussi la connexion commune
    return r


# ================================================================ état du dossier de données et de l'écriture (0.17.0)
# 0.17.0 : la route « essai d'écriture » (fichier témoin à la demande) est retirée. L'appli essaie d'écrire dans son
# dossier au démarrage puis toutes les heures (verifier_donnees) ; l'écran lit le résultat ici.

@app.get("/api/etat")
def etat():
    cfg: Config = ETAT["cfg"]
    return {"donnees_ecriture": bool(ETAT.get("donnees_ecriture")), "lecture_seule": cfg.lecture_seule,
            "origine_lecture_seule": cfg.origine_lecture_seule}


# ================================================================ journal des versions (0.17.0)

CHANGELOG = Path(__file__).resolve().parent.parent / "CHANGELOG.md"    # dans l'image : /app/CHANGELOG.md (Dockerfile)


@app.get("/api/changelog")
def changelog():
    """Les 10 dernières versions (Markdown brut, jamais d'HTML) : {"version", "versions": [{version, date, titre, texte}]}."""
    cfg: Config = ETAT["cfg"]
    return {"version": __version__, "versions": maison.lire_changelog(cfg.changelog or CHANGELOG, 10)}


# ================================================================ synthèse

@app.get("/api/synthese")
def synthese():
    cfg: Config = ETAT["cfg"]
    disque = shutil.disk_usage(cfg.data)
    maintenant = datetime.now()
    minutes = [(maintenant - timedelta(minutes=i)).strftime("%H:%M") for i in range(11, -1, -1)]
    compteur: Counter = ETAT["minutes"]
    for cle in [c for c in compteur if c not in minutes]:   # on ne garde que la fenêtre affichée
        del compteur[cle]
    return {
        "version": __version__,
        "demarrage": ETAT["demarrage"].isoformat(timespec="seconds"),
        "en_service_secondes": int(time.monotonic() - ETAT["debut"]),
        "appels_total": ETAT["total"],
        "appels_par_minute": [{"minute": m, "appels": compteur.get(m, 0)} for m in minutes],
        "disque": {"total": disque.total, "utilise": disque.used,
                   "pourcentage": round(100 * disque.used / disque.total, 1) if disque.total else 0},
        "donnees_inscriptibles": _inscriptible(cfg.data),
        "versions": [
            {"nom": APPLI, "version": __version__},
            {"nom": "Python", "version": platform.python_version()},
            {"nom": "FastAPI", "version": version_paquet("fastapi")},
            {"nom": "Uvicorn", "version": version_paquet("uvicorn")},
        ],
    }


# ================================================================ réglages (0.6.0)
# Réglages internes de l'appli : les changer ou les restaurer est permis même en lecture seule
# (la lecture seule ne protège que les services extérieurs).

@app.get("/api/reglages")
def lire_reglages():
    # 0.17.0 : un secret n'y est que {"regle", "fin"} ; `noms` : la table des libellés, la même que celle du Journal
    # (une seule table pour le serveur et l'écran, F15 bis)
    return {"reglages": ETAT["reglages"].vue(), "noms": REGLAGES_LIBELLES}


def _libelle_reglage(cle: str) -> str:
    return REGLAGES_LIBELLES.get(cle, "Un réglage")


def _noter_reglages(avant: dict, apres: dict, debut: str = "Réglage modifié") -> None:
    """Écrit au journal ce qui a changé : une ligne annulable pour les réglages ordinaires, une ligne qui ne garde
    AUCUNE valeur (et n'est pas annulable) pour les secrets. Une panne du journal n'empêche jamais le réglage."""
    changes = [k for k in apres if apres[k] != avant.get(k)]
    ordinaires = [k for k in changes if k not in REGLAGES_SECRETS]
    secrets = [k for k in changes if k in REGLAGES_SECRETS]
    j = ETAT.get("journal")
    if j is None:
        return                                # journal indisponible (voir cycle) : le réglage est fait, rien n'est noté
    try:
        if ordinaires:
            noms = ", ".join(_libelle_reglage(k) for k in ordinaires)
            j.ecrire("reglage", f"{debut} : {noms}", "ecran", None, avant={k: avant.get(k) for k in ordinaires},
                     apres={k: apres[k] for k in ordinaires}, annulable=True)
        if secrets:
            noms = ", ".join(_libelle_reglage(k) for k in secrets)
            j.ecrire("reglage-secret", f"{debut} : {noms}", "ecran", None, annulable=False)
    except Exception as exc:                                       # noqa: BLE001 — le réglage est déjà fait
        journal.warning("réglage fait, mais non noté au journal (%s)", maison.message_erreur(exc))


def _defaire_reglage(avant, apres) -> None:
    """Annuleur du journal : remet l'ancienne valeur seulement si la valeur actuelle est encore celle d'après. La
    vérification et l'écriture se font sous le même verrou (Reglages.changer_si). Permis en lecture seule : les
    réglages sont internes à l'appli (charte § 8), l'annuleur d'un service extérieur appellerait exiger_ecriture."""
    try:
        ETAT["reglages"].changer_si(apres or {}, avant or {})
    except maison.ValeurChangee as exc:
        raise historique.PlusAnnulable("Ce réglage a changé depuis : rien n'a été remis.") from exc


@app.put("/api/reglages")
def changer_reglages(corps=Body(...)):
    if not isinstance(corps, dict):
        raise HTTPException(400, "Réglages attendus sous la forme {clé: valeur}.")
    reglages = ETAT["reglages"]
    try:
        avant, apres = reglages.changer_avec_avant(corps)
    except maison.ValeurRefusee as exc:
        return JSONResponse({"detail": f"Valeur refusée : {exc}.", "champ": exc.champ}, status_code=400)
    except (TypeError, ValueError) as exc:
        raise HTTPException(400, f"Valeur refusée : {exc}.") from exc
    _noter_reglages(avant, apres)
    return {"reglages": reglages.vue()}


# ================================================================ sauvegarde (contrat de sauvegarde 1)

@app.get("/externe/sauvegarde")
def externe_sauvegarde(request: Request):
    """Lue chaque nuit par l'Anneau, avec le jeton commun. Réglages publics et version seulement."""
    acceptes = maison.jetons()
    if not acceptes:
        raise HTTPException(404, "Not Found")                 # MAISON_JETON vide : porte fermée
    if not maison.jeton_valide(maison.jeton_propose(request.headers), acceptes):
        raise HTTPException(401, "Jeton commun manquant ou invalide.")
    return maison.sauvegarde(APPLI, __version__, ETAT["reglages"].publics(), exclus=EXCLUS_SAUVEGARDE)


def _demander_anneau(le: str = "") -> dict:
    """Demande à l'Anneau ; ses pannes deviennent des messages clairs (404 rien à restaurer, 503 injoignable)."""
    if le:
        try:
            if not JOUR.match(le):
                raise ValueError(le)
            date.fromisoformat(le)                                # « 2026-13-45 » a la bonne forme mais n'est pas une date
        except ValueError as exc:
            raise HTTPException(400, "Date attendue sous la forme AAAA-MM-JJ.") from exc
    try:
        reponse = maison.lire_sauvegarde(APPLI, le, lire=ETAT.get("lire_anneau"))
    except Exception as exc:                                  # noqa: BLE001 — urllib, réseau, JSON…
        if getattr(exc, "code", None) == 404:
            raise HTTPException(404, "L'Anneau n'a aucune sauvegarde du socle"
                                     f"{' le ' + le if le else ''}.") from exc
        raise HTTPException(503, "L'Anneau ne répond pas : restauration impossible pour l'instant "
                                 f"({exc.__class__.__name__}).") from exc
    if not isinstance(reponse, dict):
        raise HTTPException(503, "Réponse de l'Anneau illisible.")
    if le and not isinstance(reponse.get("reglages"), dict):
        raise HTTPException(404, f"L'Anneau n'a aucune sauvegarde du socle le {le}.")
    return reponse


@app.get("/api/restaurer")
def restaurer_voir(le: str = ""):
    if not le:
        dates = _demander_anneau().get("dates") or []
        return {"dates": [d for d in dates if isinstance(d, str)]}
    sauve = _demander_anneau(le)
    return {"le": le, "version": sauve.get("version", ""),
            "differences": maison.differences(ETAT["reglages"].publics(), sauve["reglages"], EXCLUS_SAUVEGARDE)}


@app.post("/api/restaurer")
def restaurer(corps: dict = Body(...)):
    le = str(corps.get("le", ""))
    if not le:
        raise HTTPException(400, "Choisis la date de la sauvegarde à restaurer.")
    sauve = _demander_anneau(le)
    reglages = ETAT["reglages"]
    avant: dict = {}                           # valeurs d'avant, prises sous le verrou à chaque changement
    appliques, ignores = [], []
    for d in maison.differences(reglages.publics(), sauve["reglages"], EXCLUS_SAUVEGARDE):
        try:
            d_avant, _ = reglages.changer_avec_avant({d["cle"]: d["sauve"]})
            avant.setdefault(d["cle"], d_avant[d["cle"]])
            appliques.append(d["cle"])
        except (TypeError, ValueError):
            ignores.append(d["cle"])          # valeur d'une ancienne version qui n'a plus le bon type
    journal.warning("réglages restaurés depuis la sauvegarde du %s : %s", le, ", ".join(appliques) or "aucun")
    if appliques:
        apres_tout = reglages.tout()
        _noter_reglages(avant, {k: apres_tout[k] for k in appliques}, f"Réglages restaurés depuis la sauvegarde du {historique.date_courte(le)}")
    return {"le": le, "appliques": appliques, "ignores": ignores, "reglages": reglages.vue()}


# ================================================================ journal commun (0.17.0)
# AVANT la route qui sert l'interface (adresse fourre-tout), APRÈS la garde et la lecture seule.
historique.monter(app, lambda r: "sessions" in ETAT and ETAT["sessions"].connecte(r.cookies), exiger_ecriture)


# ================================================================ interface

PREFIXES_MACHINE = ("api", "ha", "externe")   # 0.12.5 : adresses lues par des programmes, jamais la page d'accueil


@app.get("/{chemin:path}")
def interface(chemin: str):
    # 0.12.5 : une adresse de programme inconnue répond 404 en JSON. Avant, elle recevait index.html en 200 :
    # api.js n'arrivait pas à lire le JSON, rendait null et l'écran restait sur « Lecture… » (audit du 12/12/2026).
    if chemin.split("/", 1)[0] in PREFIXES_MACHINE:
        raise HTTPException(404, "Adresse inconnue.")
    statique = ETAT["cfg"].static
    fichier = (statique / chemin).resolve() if chemin else None
    if fichier and fichier.is_file() and statique.resolve() in fichier.parents:
        return FileResponse(fichier)
    index = statique / "index.html"
    if index.is_file():
        return FileResponse(index, headers={"Cache-Control": "no-cache"})
    return JSONResponse({"detail": "Interface non compilée."}, status_code=404)
