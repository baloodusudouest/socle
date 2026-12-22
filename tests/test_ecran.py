"""Tests d'écran (0.6.0) : le socle ouvert dans un vrai navigateur, sur PC et iPhone.

À chaque écran : aucune erreur de page, aucune erreur ni avertissement dans la console (0.12.5), aucun débordement
horizontal, sur PC, iPhone et petit téléphone de 360 px (0.12.5). L'Anneau est un faux (aucun réseau).
0.17.0 : ordre du menu, rail (icône, nom, version, changelog), aucune date au format machine ni identifiant à l'écran,
un seul bouton plein par bloc, boutons (appui maintenu, deux temps, geste long, icônes de ligne), Journal, secrets.
Les routes journal, changelog et état sont SIMULÉES ici (page.route) selon le contrat de la spec : ces tests vérifient
l'interface, pas le serveur (voir tests/test_journal.py et consorts).
Sautés si Playwright ou l'interface compilée manquent (la CI les installe : voir .github/workflows/tests.yml).
Le serveur est partagé entre les deux tailles : un test qui change un état le remet comme il l'a trouvé.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.error
from pathlib import Path

import pytest

pw = pytest.importorskip("playwright.sync_api")
RACINE = Path(__file__).resolve().parents[1]
STATIQUE = RACINE / "app" / "static"
pytestmark = pytest.mark.skipif(not (STATIQUE / "index.html").exists(),
                                reason="interface non compilée (cd frontend && npx vite build)")

MDP = "mot-de-passe-ecran"
TAILLES = {"pc": {"width": 1366, "height": 900}, "iphone": {"width": 390, "height": 844},
           "petit": {"width": 360, "height": 740}}
AUTRES_TAILLES = {"moyen": {"width": 800, "height": 900}, "limite": {"width": 900, "height": 900}}   # bascule du rail : 900 px
SAUVEGARDES = {
    "2026-11-15": {"le": "2026-11-15", "version": "0.6.0",
                   "reglages": {"message_accueil": "Bonjour depuis la sauvegarde", "afficher_mesures": False}},
    "2026-11-14": {"le": "2026-11-14", "version": "0.6.0",
                   "reglages": {"message_accueil": "", "afficher_mesures": True}},
}
ANNEAU = {"panne": False}
ISO = re.compile(r"\d{4}-\d{2}-\d{2}")
UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", re.I)
# Routes simulées par défaut (contrat de la spec) ; chaque test peut les remplacer
JOURNAL_VIDE = {"lignes": [], "total": 0, "page": 1, "pages": 1}
CHANGELOG = {"version": "0.17.0", "versions": [
    {"version": "0.17.0", "date": "2026-12-20", "titre": "Revue des écrans", "texte": "- **Boutons** : appui maintenu et `Journal`.\n- Un lien [le dépôt](https://example.org/depot)."},
    {"version": "0.16.1", "date": "2026-12-19", "titre": "Repliable", "texte": "### Corrigé\n- Repliable sans avertissement."}]}
DEFAUTS = {
    r"/api/etat$": (200, {"donnees_ecriture": True, "lecture_seule": False, "origine_lecture_seule": ""}),
    r"/api/journal(\?.*)?$": (200, JOURNAL_VIDE),
    r"/api/changelog$": (200, CHANGELOG),
}


def faux_anneau(adresse, jeton):
    if ANNEAU["panne"]:
        raise urllib.error.URLError("refusé")
    if "?le=" not in adresse:
        return {"dates": sorted(SAUVEGARDES, reverse=True)}
    return SAUVEGARDES[adresse.split("?le=")[1]]


@pytest.fixture(scope="module")
def adresse(tmp_path_factory):
    import httpx
    import uvicorn

    from app import main
    from app.config import Config
    main.ETAT.clear()
    main.ETAT["cfg"] = Config(password=MDP, data=tmp_path_factory.mktemp("ecran"), static=STATIQUE,
                              attente_connexion=False)
    main.ETAT["lire_anneau"] = faux_anneau
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    serveur = uvicorn.Server(uvicorn.Config(main.app, host="127.0.0.1", port=port, log_level="warning"))
    threading.Thread(target=serveur.run, daemon=True).start()
    for _ in range(200):
        try:
            if httpx.get(f"http://127.0.0.1:{port}/health", timeout=1).status_code == 200:
                break
        except httpx.HTTPError:
            time.sleep(0.05)
    yield f"http://127.0.0.1:{port}"
    serveur.should_exit = True
    main.ETAT.clear()


@pytest.fixture(scope="module")
def navigateur():
    with pw.sync_playwright() as p:
        chrome = os.environ.get("CHROME") or shutil.which("google-chrome")
        b = p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch()
        yield b
        b.close()


def poser_routes(page, routes):
    """Simule des routes de l'API : {motif regex: (statut, json)} ou {motif: fonction(requête) -> (statut, json)}."""
    def fabriquer(reponse):
        def gerer(route):
            statut, corps = reponse(route.request) if callable(reponse) else reponse
            route.fulfill(status=statut, content_type="application/json", body=json.dumps(corps))
        return gerer
    for motif, reponse in routes.items():
        page.route(re.compile(motif), fabriquer(reponse))


def ouvrir(navigateur, adresse, taille, page_hash="reglages", tolere=(), routes=None, **contexte):
    """Ouvre un écran connecté. `erreurs` reçoit les plantages et (0.12.5) les erreurs et avertissements de la console ;
    `tolere` : morceaux de texte d'une erreur de console attendue par le test (service en panne exprès).
    `routes` : routes simulées en plus des DEFAUTS ; `contexte` : options du navigateur (has_touch, reduced_motion…)."""
    ctx = navigateur.new_context(viewport={**TAILLES, **AUTRES_TAILLES}[taille], **contexte)
    page = ctx.new_page()
    erreurs = []
    page.on("pageerror", lambda e: erreurs.append(f"exception : {e}"))

    def console(m):
        if m.type in ("error", "warning") and not any(t in m.text for t in tolere):
            erreurs.append(f"console {m.type} : {m.text}")
    page.on("console", console)
    poser_routes(page, {**DEFAUTS, **(routes or {})})
    page.goto(adresse + "/#/" + page_hash)
    page.fill("#mot-de-passe", MDP)
    page.click("button[type=submit]")
    page.locator("nav[aria-label=Sections]").wait_for()          # connecté (la page de connexion a aussi un titre)
    page.get_by_role("main").get_by_role("heading", level=1).wait_for()
    return page, erreurs


def sans_debordement(page):
    assert not page.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1")


def remettre(page):
    page.evaluate("""fetch('/api/reglages', {method: 'PUT', headers: {'Content-Type': 'application/json'},
                     body: JSON.stringify({message_accueil: '', afficher_mesures: true})})""")


def tuile_nommee(page, nom):
    """Tuile de la planche des composants, retrouvée par son étiquette."""
    return page.locator("section", has=page.get_by_role("heading", name=nom, exact=True))


@pytest.mark.parametrize("taille", TAILLES)
def test_reglages_changer_puis_voir_dans_la_synthese(navigateur, adresse, taille):
    page, erreurs = ouvrir(navigateur, adresse, taille)
    tuile = page.get_by_role("region", name="Réglages", exact=True)
    tuile.wait_for()
    page.get_by_role("region", name="Restaurer les réglages").wait_for()
    enregistrer = tuile.get_by_role("button", name="Enregistrer")
    assert enregistrer.get_attribute("aria-disabled") == "true"          # rien de changé : pourtour seul, pas de bouton plein
    assert enregistrer.evaluate("e => getComputedStyle(e).backgroundColor") == "rgba(0, 0, 0, 0)"
    enregistrer.click(force=True)                                        # un clic ne fait rien
    assert tuile.get_by_text("Réglages enregistrés.").count() == 0
    page.fill("#message-accueil", "Bonjour de l'écran")
    interrupteur = tuile.get_by_role("switch")
    assert interrupteur.get_attribute("aria-checked") == "true"
    interrupteur.click()
    assert interrupteur.get_attribute("aria-checked") == "false"
    assert enregistrer.get_attribute("aria-disabled") is None            # quelque chose à enregistrer : plein
    enregistrer.click()
    tuile.get_by_text("Réglages enregistrés.").wait_for()
    sans_debordement(page)
    page.goto(adresse + "/#/synthese")
    page.get_by_text("Bonjour de l'écran").wait_for()
    page.get_by_text("Appels servis").wait_for()
    assert page.locator("header p.etiquette").count() == 0                # aucun surtitre
    assert page.get_by_text("Appels à l'API, 12 dernières minutes").count() == 0     # graphique masqué
    sans_debordement(page)
    remettre(page)
    assert erreurs == []
    page.close()


@pytest.mark.parametrize("taille", TAILLES)
def test_restaurer_les_reglages(navigateur, adresse, taille):
    page, erreurs = ouvrir(navigateur, adresse, taille)
    tuile = page.get_by_role("region", name="Restaurer les réglages")
    assert tuile.locator("#date-sauvegarde").count() == 0                # rien n'est lu avant le geste
    tuile.get_by_role("button", name="Voir les sauvegardes").click()
    choix = tuile.locator("#date-sauvegarde")
    choix.wait_for()
    assert choix.input_value() == "2026-11-15"                          # la plus récente d'abord
    assert choix.locator("option").all_inner_texts() == ["15 nov. 2026", "14 nov. 2026"]   # jamais AAAA-MM-JJ
    differences = tuile.get_by_role("list", name="Différences")
    differences.wait_for()
    assert differences.locator("li").count() == 2
    assert "Bonjour depuis la sauvegarde" in differences.inner_text()
    choix.select_option("2026-11-14")
    tuile.get_by_text("Rien ne diffère des réglages actuels.").wait_for()
    choix.select_option("2026-11-15")
    differences.wait_for()
    sans_debordement(page)
    tuile.get_by_role("button", name="Restaurer").click()
    groupe = tuile.get_by_role("group", name="Confirmer la restauration")
    groupe.get_by_role("button", name="Annuler").click()                 # annuler : rien ne change
    assert page.input_value("#message-accueil") == ""
    tuile.get_by_role("button", name="Restaurer").click()
    groupe.get_by_role("button", name="Confirmer").click()
    tuile.get_by_text("2 réglages restaurés.").wait_for()
    assert page.input_value("#message-accueil") == "Bonjour depuis la sauvegarde"   # la tuile Réglages suit
    sans_debordement(page)
    remettre(page)
    assert erreurs == []
    page.close()


@pytest.mark.parametrize("taille", TAILLES)
def test_restaurer_anneau_injoignable(navigateur, adresse, taille):
    ANNEAU["panne"] = True
    try:
        page, erreurs = ouvrir(navigateur, adresse, taille, tolere=("status of 503",))   # panne voulue
        tuile = page.get_by_role("region", name="Restaurer les réglages")
        tuile.get_by_role("button", name="Voir les sauvegardes").click()
        tuile.get_by_text("L'Anneau ne répond pas").wait_for()
        tuile.get_by_role("button", name="Vérifier").wait_for()
        page.get_by_role("region", name="Réglages", exact=True).get_by_role("button", name="Enregistrer").wait_for()
        sans_debordement(page)
        assert erreurs == []
        page.close()
    finally:
        ANNEAU["panne"] = False


# ---------------------------------------------------------------- Connexion (0.10.0, contrat 3)

def _ajouter_faux(n):
    """Ajoute n faux services au registre du socle (essai immédiat, sans réseau) ; rend une fonction qui les retire."""
    from app import main
    reg = main.SERVICES
    ids = [f"faux-{i}" for i in range(n)]
    for i, id_ in enumerate(ids):
        reg.ajouter(id_, f"Service {i + 1}", lit="Les fiches et leurs photos.", ecrit="Rien." if i % 2 else "Les albums de la soirée.",
                    regle=i != 2, reglage="FAUX_URL", essai=lambda: (True, "Version 1.0."),
                    geste={"id": "synchroniser", "nom": "Synchroniser"} if i == 0 else None,
                    guide={"reglages": [{"nom": "Adresse appelée", "valeur": "http://192.0.2.9:8000"}],
                           "allumer": ["Allumer le PC.", "Ouvrir le calculateur."],
                           "pannes": [{"signe": "« PC injoignable »", "faire": ["Le PC est-il allumé ?"], "commandes": ["ipconfig"]}],
                           "terminal": "Les commandes se tapent dans PowerShell sur le PC."} if i == 0 else None)

    def retirer():
        for id_ in ids:
            reg._ordre.remove(id_)
            reg._def.pop(id_, None)
            reg._dernier.pop(id_, None)
    return retirer


@pytest.mark.parametrize("taille", TAILLES)
def test_connexion_fiches_depliees_jusqu_a_trois(navigateur, adresse, taille):
    retirer = _ajouter_faux(1)          # l'Anneau + 1 : deux fiches dépliées
    try:
        page, erreurs = ouvrir(navigateur, adresse, taille, "connexion")
        page.get_by_role("heading", name="Service 1").wait_for()
        assert page.get_by_text("Ce qui est lu").count() == 2 and page.get_by_text("Ce qui est écrit").count() == 2
        assert page.locator("[aria-expanded]").count() == 0                   # pas de tuiles
        carte = page.locator("article", has=page.get_by_role("heading", name="Service 1"))
        carte.get_by_role("button", name="Vérifier").click()
        carte.get_by_text("Répond", exact=True).wait_for()
        carte.get_by_text("Vérifié à l'instant").wait_for()
        assert carte.get_by_role("button", name="Synchroniser").count() == 0   # le socle ne porte pas de geste
        # 0.11.0 : le guide (réglages lus, Allumer normalement, En cas de problème, commande à copier)
        carte.get_by_text("Allumer normalement").wait_for()
        carte.get_by_text("http://192.0.2.9:8000").wait_for()
        carte.get_by_text("« PC injoignable »").click()
        carte.get_by_role("button", name="Copier la commande").click()
        carte.get_by_text("Copié").wait_for()
        sans_debordement(page)
        assert erreurs == []
        page.close()
    finally:
        retirer()


@pytest.mark.parametrize("taille", TAILLES)
def test_connexion_tuiles_a_partir_de_quatre(navigateur, adresse, taille):
    retirer = _ajouter_faux(4)          # l'Anneau + 4 : tuiles
    try:
        page, erreurs = ouvrir(navigateur, adresse, taille, "connexion")
        tuile = page.locator("#tuile-faux-0")
        tuile.wait_for()
        assert page.get_by_text("Ce qui est lu").count() == 0
        assert tuile.get_attribute("aria-expanded") == "false"
        hauteur = tuile.bounding_box()["height"]
        assert hauteur >= 44                                                 # cible au doigt
        tuile.click()
        assert tuile.get_attribute("aria-expanded") == "true"
        page.get_by_text("Ce qui est lu").wait_for()
        assert page.evaluate("document.activeElement.id") == "fiche-ouverte"
        page.locator("#tuile-faux-2").click()                                # une seule ouverte
        page.get_by_text("Pour le relier, dans la stack").wait_for()
        page.get_by_text("FAUX_URL").wait_for()
        page.keyboard.press("Escape")
        page.get_by_text("Touche un service").wait_for()
        assert page.evaluate("document.activeElement.id") == "tuile-faux-2"
        sans_debordement(page)
        assert erreurs == []
        page.close()
    finally:
        retirer()


# ---------------------------------------------------------------- 0.13.0 : Champ, Vide, Attente, échelle

@pytest.mark.parametrize("taille", TAILLES)
def test_composants_champ_vide_attente(navigateur, adresse, taille):
    page, erreurs = ouvrir(navigateur, adresse, taille, "composants")
    champ = page.get_by_label("Anniversaire")
    champ.wait_for()
    # l'erreur est sous le champ, reliée à lui, et part dès que la saisie est lisible
    assert champ.get_attribute("aria-invalid") == "true"
    erreur = page.get_by_text("Date illisible. Écris 15/03/1985, ou 15/03 sans année.")
    erreur.wait_for()
    assert erreur.get_attribute("id") in (champ.get_attribute("aria-describedby") or "").split()
    champ.fill("15/03/1985")
    erreur.wait_for(state="detached")
    assert champ.get_attribute("aria-invalid") is None
    assert "aide-" in (champ.get_attribute("aria-describedby") or "")               # l'aide reste reliée
    # Vide : une action sur place
    page.get_by_text("Personne n'est attendu pour l'instant.").wait_for()
    page.get_by_role("button", name="Nouveau séjour").click()
    page.get_by_text("1 séjour noté.").wait_for()
    page.get_by_text("Rien à traiter.").wait_for()
    # Attente : lue par le lecteur d'écran, blocs gris cachés
    attente = page.get_by_role("status").filter(has_text="Lecture des tuiles…")
    assert attente.get_attribute("aria-busy") == "true"
    # échelle : le corps est à 15 px, le titre à 32 px, l'étiquette à 12 px
    tailles = page.evaluate("""[getComputedStyle(document.body).fontSize,
        getComputedStyle(document.querySelector('h1.titre')).fontSize,
        getComputedStyle(document.querySelector('.etiquette')).fontSize]""")
    assert tailles == ["15px", "32px", "12px"]
    sans_debordement(page)
    assert erreurs == []
    page.close()


# ---------------------------------------------------------------- 0.15.0 : Repliable

@pytest.mark.parametrize("taille", TAILLES)
def test_composants_repliable(navigateur, adresse, taille):
    page, erreurs = ouvrir(navigateur, adresse, taille, "composants")
    longue = page.locator("details[data-repliable]").filter(has_text="Papiers vus")
    courte = page.locator("[data-repliable]").filter(has_text="Courte liste").last
    longue.wait_for()
    # plus de 5 éléments : flèche, replié au départ ; titre, nombre et bouton d'en-tête toujours visibles
    assert longue.get_attribute("open") is None
    assert longue.locator("summary svg").count() == 1
    assert longue.get_by_text("12", exact=True).is_visible()
    assert longue.get_by_role("button", name="Chercher").is_visible()
    assert not page.get_by_text("Papier n° 12").is_visible()
    # 5 éléments ou moins : ni flèche ni repli, mais le titre et le nombre
    assert courte.evaluate("e => e.tagName") == "DIV" and courte.locator("summary").count() == 0
    assert courte.locator("svg").count() == 0
    assert courte.get_by_text("2", exact=True).is_visible()
    assert page.get_by_text("Avis 2025").is_visible()
    # le bouton d'en-tête agit sans déplier
    longue.get_by_role("button", name="Chercher").click()
    assert longue.get_attribute("open") is None
    # l'en-tête déplie ; pas de défilement interne
    longue.locator("summary").click()
    page.get_by_text("Papier n° 12").wait_for()
    assert longue.get_attribute("open") is not None
    assert longue.locator("ul").evaluate("e => e.scrollHeight <= e.clientHeight + 1")
    sans_debordement(page)
    assert erreurs == []
    page.close()


# ---------------------------------------------------------------- 0.17.0 : rail, menu, écran d'ouverture

@pytest.mark.parametrize("taille", TAILLES)
def test_ordre_du_menu_et_rail(navigateur, adresse, taille):
    page, erreurs = ouvrir(navigateur, adresse, taille, "synthese")
    entrees = page.locator("nav[aria-label=Sections] > a")
    assert [e.get_attribute("aria-label") for e in entrees.all()] == ["À traiter", "Synthèse", "Connexion", "Réglages"]
    assert page.locator("nav[aria-label=Sections] > a[aria-current=page]").get_attribute("aria-label") == "Synthèse"
    if taille == "pc":
        rail = page.get_by_role("navigation", name="Sections")
        assert rail.locator("img[src='/icone.svg']").is_visible()            # l'icône de l'appli, puis son nom
        assert rail.get_by_text("socle", exact=True).is_visible()
        assert rail.get_by_role("list", name="Autres écrans").get_by_role("link").all_inner_texts() == ["Documents", "Composants"]
        assert re.fullmatch(r"socle \d+\.\d+\.\d+", rail.locator("[data-version]").inner_text().strip())
    else:
        assert not page.locator("nav[aria-label=Sections] img").is_visible()
        page.goto(adresse + "/#/reglages")
        page.get_by_role("heading", name="Autres écrans").wait_for()          # iPhone : les liens rares sont en bas de Réglages
    sans_debordement(page)
    assert erreurs == []
    page.close()


@pytest.mark.parametrize("taille", ["iphone", "petit"])
def test_rail_neuf_entrees_tiennent_sur_iphone(navigateur, adresse, taille):
    """0.17.5 : à 9 entrées (Bastide) le rail débordait ; les entrées se partagent la largeur. Le socle n'en a que 4 :
    on en clone 5 (mêmes classes), dont une avec compteur."""
    page, erreurs = ouvrir(navigateur, adresse, taille, "synthese")
    page.evaluate("""() => {
        const nav = document.querySelector('nav[aria-label=Sections]')
        const modele = nav.querySelector(':scope > a')
        for (let i = 0; i < 5; i++) {
            const a = modele.cloneNode(true)
            a.setAttribute('aria-label', 'Écran ' + i)
            a.removeAttribute('aria-current')
            nav.appendChild(a)
        }
    }""")
    nav = page.locator("nav[aria-label=Sections]")
    liens = nav.locator(":scope > a")
    assert liens.count() == 9
    assert not page.evaluate("(n => n.scrollWidth > n.clientWidth + 1)(document.querySelector('nav[aria-label=Sections]'))")
    sans_debordement(page)
    largeur = TAILLES[taille]["width"]
    for b in (l.bounding_box() for l in liens.all()):
        assert b["x"] >= -0.5 and b["x"] + b["width"] <= largeur + 0.5 and b["width"] >= 30
    page.close()
    assert erreurs == []


def test_ecran_d_ouverture_et_adresses_precises(navigateur, adresse):
    page, erreurs = ouvrir(navigateur, adresse, "pc", "")                    # adresse vide : l'écran principal
    assert page.get_by_role("heading", level=1).inner_text() == "Synthèse"
    page.goto(adresse + "/#/a-traiter?tuile=donnees")                        # adresse précise : l'écran demandé
    page.get_by_role("heading", level=1, name="À traiter").wait_for()
    page.goto(adresse + "/#/reglages")
    page.get_by_role("heading", level=1, name="Réglages").wait_for()
    assert erreurs == []
    page.close()


@pytest.mark.parametrize("taille", ["pc", "iphone"])
def test_a_traiter_tuile_et_compteur(navigateur, adresse, taille):
    tuile = {"contrat": 4, "lien": "#/a-traiter", "total": 1, "le": "2026-12-20T10:00:00+00:00",
             "tuiles": [{"id": "donnees", "nom": "Le dossier de données refuse l'écriture", "nombre": 1, "lien": "#/a-traiter?tuile=donnees"},
                        {"id": "vide", "nom": "Rien ici", "nombre": 0, "lien": "#/a-traiter?tuile=vide"}]}
    page, erreurs = ouvrir(navigateur, adresse, taille, "a-traiter", routes={r"/api/maison/a-traiter$": (200, tuile)})
    page.get_by_text("Le dossier de données refuse l'écriture").wait_for()
    assert page.locator("#donnees").is_visible()
    assert page.get_by_text("Rien ici").count() == 0                         # une tuile à 0 ne s'affiche pas
    assert page.locator("nav[aria-label=Sections] > a[aria-label='À traiter, 1']").count() == 1
    sans_debordement(page)
    assert erreurs == []
    page.close()


@pytest.mark.parametrize("taille", ["pc", "iphone"])
def test_a_traiter_rien(navigateur, adresse, taille):
    vide = {"contrat": 4, "lien": "#/a-traiter", "total": 0, "tuiles": [], "le": "2026-12-20T10:00:00+00:00"}
    page, erreurs = ouvrir(navigateur, adresse, taille, "a-traiter", routes={r"/api/maison/a-traiter$": (200, vide)})
    page.get_by_text("Rien à traiter.").wait_for()
    assert page.get_by_role("main").get_by_role("button").count() == 0       # une bonne nouvelle : aucune action
    assert erreurs == []
    page.close()


# ---------------------------------------------------------------- 0.17.0 : changelog

MD_PIEGE = {"version": "0.17.0", "versions": [
    {"version": "0.17.0", "date": "2026-12-20", "titre": "Essai",
     "texte": "- **Gras** et `code`\n- <img src=x onerror=window.pirate=1> [piège](javascript:window.pirate=2) [sûr](https://example.org/a)\n<script>window.pirate=3</script>"}]}


@pytest.mark.parametrize("taille", ["pc", "iphone"])
def test_changelog_panneau(navigateur, adresse, taille):
    page, erreurs = ouvrir(navigateur, adresse, taille, "reglages", routes={r"/api/changelog$": (200, MD_PIEGE)})
    ouvreur = page.locator("[data-version]") if taille == "pc" else page.get_by_role("button", name=re.compile("Nouveautés de la version"))
    ouvreur.click()
    dialogue = page.get_by_role("dialog")
    dialogue.get_by_text("Gras", exact=True).wait_for()
    assert "20 déc. 2026" in dialogue.inner_text()                            # date en forme commune
    assert not ISO.search(dialogue.inner_text())
    assert dialogue.locator("strong").inner_text() == "Gras"
    assert dialogue.locator("code").first.inner_text() == "code"
    # tout le reste est du texte : rien ne s'exécute, aucun lien dangereux
    assert page.evaluate("window.pirate") is None
    assert dialogue.locator("script, img").count() == 0
    assert "<script>" in dialogue.inner_text()
    assert dialogue.get_by_role("link").count() == 1
    assert dialogue.get_by_role("link", name="sûr").get_attribute("href") == "https://example.org/a"
    assert dialogue.get_by_text("piège").count() == 1
    assert page.evaluate("document.activeElement.getAttribute('aria-label')") == "Fermer"
    sans_debordement(page)
    page.keyboard.press("Escape")
    dialogue.wait_for(state="detached")
    assert ouvreur.evaluate("e => e === document.activeElement")
    assert erreurs == []
    page.close()


# ---------------------------------------------------------------- 0.17.0 : Journal

def _lignes():
    base = {"service": None, "geste": None, "detail": None, "annulee": False, "annulable": True, "geste_annulables": 0}
    return [
        {**base, "id": 1, "le": "2026-12-20T11:06:00+01:00", "phrase": "Message d'accueil changé", "origine": "ecran",
         "detail": "reglages.message_accueil: '' -> 'Bonjour'"},
        {**base, "id": 2, "le": "2026-12-19T03:00:00+01:00", "phrase": "Sauvegarde de nuit faite", "origine": "automatique",
         "annulable": False, "geste": "nuit1"},
        {**base, "id": 3, "le": "2026-12-18T09:15:00+01:00", "phrase": "Un réglage remis comme avant", "origine": "externe", "annulee": True},
        {**base, "id": 4, "le": "2026-12-17T09:15:00+01:00", "phrase": "Graphique masqué", "origine": "ecran"},
        {**base, "id": 5, "le": "2026-12-16T09:15:00+01:00", "phrase": "Graphique affiché", "origine": "ecran"},
        {**base, "id": 6, "le": "2026-12-15T09:15:00+01:00", "phrase": "Restauration d'une sauvegarde", "origine": "ecran"},
        {**base, "id": 7, "le": "2026-12-14T03:00:00+01:00", "phrase": "Nettoyage de nuit (1)", "origine": "automatique", "geste": "nuit0", "geste_annulables": 12,
         "detail": "ligne 7 : réglage 123e4567-e89b-12d3-a456-426614174000 le 2026-12-14"},
        {**base, "id": 8, "le": "2026-12-14T03:00:00+01:00", "phrase": "Nettoyage de nuit (2)", "origine": "automatique", "geste": "nuit0", "geste_annulables": 12},
    ]


@pytest.mark.parametrize("taille", TAILLES)
def test_journal_lire_filtrer_annuler(navigateur, adresse, taille):
    demandes, annulations, corps = [], [], []

    def journal(req):
        demandes.append(req.url)
        o = re.search(r"origine=(\w+)", req.url)
        lignes = [l for l in _lignes() if not o or l["origine"] == o.group(1)]
        return 200, {"lignes": lignes, "total": 120 if not o else len(lignes), "page": 1, "pages": 3 if not o else 1}

    def annuler(req):
        annulations.append(req.url)
        corps.append(req.post_data or "")
        return 409, {"detail": "Le message d'accueil a changé depuis : il ne peut plus être annulé."}

    page, erreurs = ouvrir(navigateur, adresse, taille, "reglages", tolere=("status of 409",),   # refus voulu
                           routes={r"/api/journal(\?.*)?$": journal, r"/api/journal/[^/]+/annuler$": annuler, r"/api/journal/geste/[^/]+/annuler$": lambda r: (200, {"ok": True, "geste": "nuit0", "annulees": 12, "refusees": []})})
    bloc = page.get_by_role("region", name="Journal")
    bloc.get_by_text("Dernières lignes").wait_for()
    assert page.get_by_text("Message d'accueil changé").is_hidden()          # plus de 5 lignes : replié au départ
    bloc.locator("summary").first.click()
    page.get_by_text("Message d'accueil changé").wait_for()
    texte = bloc.inner_text()
    assert re.search(r"20 déc\. 2026, \d\d:\d\d", texte)                      # dates par dates.ts
    assert not ISO.search(texte) and not UUID.search(texte)
    assert "reglages.message_accueil" not in texte                           # le détail technique est replié
    bloc.get_by_text("Détail").first.click()
    assert "reglages.message_accueil" in bloc.inner_text()
    for nom in ("Tout", "Écran", "Automatique", "Autre appli"):
        assert bloc.get_by_role("button", name=nom, exact=True).count() == 1
    assert bloc.get_by_role("button", name="Tout", exact=True).get_attribute("aria-pressed") == "true"
    assert bloc.get_by_role("button", name="Annuler", exact=True).count() == 6     # 1, 4, 5, 6, 7, 8
    assert bloc.get_by_role("button", name="Annuler les 12 lignes").count() == 1     # F19 : le nombre vient du serveur, une seule fois par geste
    bloc.get_by_role("button", name="Annuler", exact=True).first.click()
    bloc.get_by_text("a changé depuis").first.wait_for()
    assert len(annulations) == 1 and annulations[0].endswith("/api/journal/1/annuler")
    assert '"le"' in corps[0] and '"phrase"' in corps[0]                  # 0.17.6 : la ligne vue part avec le numéro
    bloc.get_by_role("button", name="Automatique", exact=True).click()
    bloc.locator("button[aria-pressed=true]", has_text="Automatique").wait_for()
    assert any("origine=automatique" in u for u in demandes)
    sans_debordement(page)
    assert erreurs == []
    page.close()


def test_journal_vide(navigateur, adresse):
    page, erreurs = ouvrir(navigateur, adresse, "pc", "reglages")
    page.get_by_role("region", name="Journal").get_by_text("Le journal est vide.").wait_for()
    assert erreurs == []
    page.close()


# ---------------------------------------------------------------- 0.17.0 : réglage secret

@pytest.mark.parametrize("taille", ["pc", "iphone"])
def test_reglage_secret_jamais_affiche(navigateur, adresse, taille):
    corps = []

    def reglages(req):
        if req.method == "PUT":
            corps.append(json.loads(req.post_data))
        return 200, {"reglages": {"message_accueil": "", "afficher_mesures": True, "webhook_demo": {"regle": True, "fin": "9f3a"}}}

    page, erreurs = ouvrir(navigateur, adresse, taille, "reglages", routes={r"/api/reglages$": reglages})
    bloc = page.get_by_role("region", name="Alertes")
    bloc.get_by_text("Réglée (…9f3a)").wait_for()
    champ = bloc.get_by_label("Remplacer")
    assert champ.input_value() == ""                                         # jamais la valeur, jamais un masque
    enregistrer = bloc.get_by_role("button", name="Enregistrer")
    assert enregistrer.get_attribute("aria-disabled") == "true"              # champ vide : rien ne change
    champ.fill("••••9f3a")                                                   # un masque ne remplace rien
    enregistrer.click()
    bloc.get_by_text("Écris l'adresse en entier").wait_for()
    assert corps == [] and champ.get_attribute("aria-invalid") == "true"
    champ.fill("https://example.org/hook/nouvelle")
    enregistrer.click()
    bloc.get_by_text("Adresse enregistrée.").wait_for()
    assert corps == [{"webhook_demo": "https://example.org/hook/nouvelle"}]
    assert champ.input_value() == ""
    assert "example.org" not in page.inner_text("body")
    assert bloc.get_by_role("button", name="Effacer").count() == 1
    sans_debordement(page)
    assert erreurs == []
    page.close()


# ---------------------------------------------------------------- 0.17.0 : aucune donnée technique, aucune date machine

PAGES = ["a-traiter", "synthese", "connexion", "reglages", "composants"]


@pytest.mark.parametrize("page_hash", PAGES)
@pytest.mark.parametrize("taille", TAILLES)
def test_aucune_date_machine_ni_identifiant_a_l_ecran(navigateur, adresse, taille, page_hash):
    lignes = {r"/api/journal(\?.*)?$": (200, {"lignes": _lignes(), "total": 8, "page": 1, "pages": 1})}
    page, erreurs = ouvrir(navigateur, adresse, taille, page_hash, routes=lignes)
    page.wait_for_timeout(500)
    # tout déplier (listes repliables, « Détail ») avant de lire : le contenu replié ne compte pas dans inner_text
    page.evaluate("document.querySelectorAll('details').forEach((d) => { d.open = true })")
    page.wait_for_timeout(200)
    texte = page.inner_text("body")
    if page_hash == "reglages":                                              # le Détail est du texte technique : il est affiché replié seulement
        texte = texte.replace("ligne 7 : réglage 123e4567-e89b-12d3-a456-426614174000 le 2026-12-14", "")
    assert not ISO.search(texte), ISO.search(texte)
    assert not UUID.search(texte)
    assert "APP_LECTURE_SEULE" not in texte and "MAISON_LECTURE_SEULE" not in texte
    sans_debordement(page)                                                   # y compris à 360 px
    assert erreurs == []
    page.close()


@pytest.mark.parametrize("page_hash", PAGES)
@pytest.mark.parametrize("taille", ["pc", "iphone"])
def test_un_seul_bouton_plein_par_bloc_et_hauteur_commune(navigateur, adresse, taille, page_hash):
    page, erreurs = ouvrir(navigateur, adresse, taille, page_hash)
    page.wait_for_timeout(500)
    plein = page.evaluate("""() => {
        const sonde = document.createElement('i'); sonde.style.background = 'var(--primary)'; document.body.append(sonde)
        const primaire = getComputedStyle(sonde).backgroundColor; sonde.remove()
        const sortie = []
        for (const bloc of document.querySelectorAll('section')) {
          const n = [...bloc.querySelectorAll('[data-slot=button]')].filter((b) =>
            b.closest('section') === bloc && !b.hasAttribute('aria-pressed') && getComputedStyle(b).backgroundColor === primaire).length   // 0.17.9 : un bouton à bascule choisi est un état, pas un geste
          if (n > 1) sortie.push((bloc.getAttribute('aria-label') || bloc.querySelector('h2')?.textContent || '?') + ' : ' + n)
        }
        return sortie
    }""")
    assert plein == [], f"plus d'un bouton plein dans : {plein}"
    # Tous les boutons du socle sont mesurés, icônes comprises ; seules les lignes d'étape de la frise (hautes par nature) non.
    attendu = 40 if taille == "pc" else 44
    mesures = page.evaluate("""() => [...document.querySelectorAll('[data-slot=button]')]
        .filter((b) => b.getBoundingClientRect().height > 0 && !b.matches('[data-etape-bouton]'))
        .map((b) => [(b.getAttribute('aria-label') || b.textContent).trim(), Math.round(b.getBoundingClientRect().height)])""")
    fautifs = [(nom, h) for nom, h in mesures if h != attendu]
    assert not fautifs, (attendu, fautifs)
    if page_hash in ("reglages", "composants"):
        assert mesures, "aucun bouton mesuré"
    assert erreurs == []
    page.close()


def test_controle_boutons_et_tailles():
    r = subprocess.run([sys.executable, str(RACINE / "tools" / "controle_boutons.py")], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


# ---------------------------------------------------------------- 0.17.0 : boutons

def _centre(element):
    b = element.bounding_box()
    return b["x"] + b["width"] / 2, b["y"] + b["height"] / 2


def test_bouton_maintenu_souris_et_clavier(navigateur, adresse):
    page, erreurs = ouvrir(navigateur, adresse, "pc", "composants")
    tuile = tuile_nommee(page, "Supprimer")
    corbeille = tuile.get_by_role("button", name="Supprimer", exact=True).first
    etat = tuile.locator("[data-efface]")
    corbeille.wait_for()
    assert corbeille.get_attribute("title") is None                          # jamais d'info-bulle par appui long
    x, y = _centre(corbeille)
    page.mouse.move(x, y)
    page.mouse.down()
    page.wait_for_timeout(600)                                               # relâché trop tôt : rien n'est supprimé
    page.mouse.up()
    page.wait_for_timeout(300)
    assert etat.inner_text() == ""
    page.mouse.click(x, y)                                                   # clic court : rien
    page.wait_for_timeout(300)
    assert etat.inner_text() == ""
    corbeille.locator(".bm-nom").wait_for(state="visible")                    # le nom se déplie au survol (après ~400 ms)
    page.mouse.down()
    page.wait_for_timeout(1800)                                              # maintenu 1,5 s : supprimé
    page.mouse.up()
    assert etat.inner_text() == "Supprimé : la corbeille"
    page.mouse.move(5, 5)
    autre = tuile.get_by_role("button", name="Tout vider")
    autre.focus()
    page.keyboard.down("Space")
    page.wait_for_timeout(500)
    page.keyboard.up("Space")
    page.wait_for_timeout(300)
    assert etat.inner_text() == "Supprimé : la corbeille"                    # rien de nouveau : relâché trop tôt
    page.keyboard.down("Enter")
    page.keyboard.down("Enter")                                              # répétition automatique de la touche
    page.wait_for_timeout(1800)
    page.keyboard.up("Enter")
    assert etat.inner_text() == "Tout est vidé."
    assert erreurs == []
    page.close()


def test_bouton_maintenu_lecteur_d_ecran_deux_temps(navigateur, adresse):
    page, erreurs = ouvrir(navigateur, adresse, "pc", "composants")
    tuile = tuile_nommee(page, "Supprimer")
    corbeille = tuile.get_by_role("button", name="Supprimer", exact=True).first
    corbeille.evaluate("e => e.click()")                                     # activation sans appui, comme un lecteur d'écran
    valider = tuile.get_by_role("button", name=re.compile("^Valider"))
    valider.wait_for()
    assert page.evaluate("document.activeElement.textContent.includes('Valider')")
    assert tuile.locator("[data-efface]").inner_text() == ""
    page.wait_for_timeout(700)                                               # garde contre le double toucher (F1)
    valider.click()
    assert tuile.locator("[data-efface]").inner_text() == "Supprimé : la corbeille"
    assert erreurs == []
    page.close()


def test_bouton_maintenu_animations_reduites_deux_temps(navigateur, adresse):
    page, erreurs = ouvrir(navigateur, adresse, "pc", "composants", reduced_motion="reduce")
    tuile = tuile_nommee(page, "Supprimer")
    tuile.get_by_role("button", name="Supprimer", exact=True).first.click()
    page.wait_for_timeout(700)
    tuile.get_by_role("button", name=re.compile("^Valider")).click()
    assert tuile.locator("[data-efface]").inner_text() == "Supprimé : la corbeille"
    assert erreurs == []
    page.close()


def test_bouton_maintenu_ecran_tactile_deux_temps(navigateur, adresse):
    page, erreurs = ouvrir(navigateur, adresse, "iphone", "composants", has_touch=True, is_mobile=True)
    tuile = tuile_nommee(page, "Supprimer")
    corbeille = tuile.get_by_role("button", name="Supprimer", exact=True).first
    etat = tuile.locator("[data-efface]")
    assert page.evaluate("matchMedia('(hover: hover) and (pointer: fine)').matches") is False
    corbeille.tap()
    valider = tuile.get_by_role("button", name=re.compile("^Valider"))
    valider.wait_for()
    assert etat.inner_text() == ""
    sans_debordement(page)
    page.wait_for_timeout(5600)                                              # le « Valider » s'efface après 5 s
    assert valider.count() == 0 and etat.inner_text() == ""
    corbeille.tap()
    page.wait_for_timeout(700)
    tuile.get_by_role("button", name=re.compile("^Valider")).tap()
    assert etat.inner_text() == "Supprimé : la corbeille"
    assert erreurs == []
    page.close()


@pytest.mark.parametrize("taille", TAILLES)
def test_geste_long_progression_et_echec(navigateur, adresse, taille):
    page, erreurs = ouvrir(navigateur, adresse, taille, "composants")
    tuile = tuile_nommee(page, "Geste long")
    envoi = tuile.get_by_role("button", name=re.compile("^Envoyer les photos"))
    envoi.click()
    tuile.locator(".bl-bouton[aria-busy=true]").first.wait_for()
    assert re.search(r"\d+ %", tuile.locator(".bl-bouton[aria-busy=true]").first.inner_text())   # progression connue
    tuile.get_by_role("button", name="Fait").wait_for()                       # coche « Fait »
    sans_debordement(page)
    tuile.get_by_role("button", name=re.compile("^Envoyer les photos")).wait_for(timeout=6000)   # repos après 3 s
    tuile.get_by_role("button", name=re.compile("^Analyser les albums")).click()
    en_cours = tuile.get_by_role("button", name=re.compile("Lecture des albums"))
    en_cours.wait_for()
    assert "%" not in en_cours.inner_text()                                  # jamais de faux pourcentage
    assert tuile.locator(".bl-defile").count() == 1
    tuile.get_by_role("alert").filter(has_text="Le service ne répond pas").wait_for()
    tuile.get_by_role("button", name="Relancer").click()
    tuile.get_by_role("button", name="Fait").wait_for()
    sans_debordement(page)
    assert erreurs == []
    page.close()


def test_geste_long_animations_reduites(navigateur, adresse):
    page, erreurs = ouvrir(navigateur, adresse, "pc", "composants", reduced_motion="reduce")
    tuile = tuile_nommee(page, "Geste long")
    tuile.get_by_role("button", name=re.compile("^Analyser les albums")).click()
    barre = tuile.locator(".bl-defile")
    barre.wait_for()
    assert barre.evaluate("e => getComputedStyle(e).animationName") == "none"
    assert erreurs == []
    page.close()


@pytest.mark.parametrize("taille", TAILLES)
def test_icones_de_ligne(navigateur, adresse, taille):
    page, erreurs = ouvrir(navigateur, adresse, taille, "composants")
    rangee = page.get_by_role("list", name="Albums").get_by_role("listitem").first.get_by_role("group")
    rangee.wait_for()
    noms = rangee.evaluate("e => [...e.querySelectorAll('a[aria-label], button[aria-label]')].map(x => x.getAttribute('aria-label'))")
    if taille != "pc":                                                        # sous 400 px (iPhone 390 et 360) : une icône, puis ⋯
        assert noms == ["Ouvrir dans le service", "Plus d'actions"]
    else:                                                                     # icônes, ⋯, puis la corbeille en dernier
        assert noms == ["Ouvrir dans le service", "Modifier", "Plus d'actions", "Supprimer"]
    for cible in rangee.locator("a[aria-label], button[aria-label]").all():  # zone de toucher de 44 px
        b = cible.bounding_box()
        assert b["width"] >= 43.5 and b["height"] >= 43.5, cible.get_attribute("aria-label")
    menu = rangee.get_by_role("button", name="Plus d'actions")
    menu.click()
    assert menu.get_attribute("aria-expanded") == "true"
    items = page.get_by_role("menu").get_by_role("menuitem")
    assert "Copier le lien" in [t.strip() for t in items.all_inner_texts()]
    assert page.evaluate("document.activeElement.getAttribute('role')") == "menuitem"
    if taille != "pc":
        page.get_by_role("menu").get_by_role("menuitem", name="Supprimer").wait_for()   # la corbeille est dans le menu
    sans_debordement(page)
    page.keyboard.press("Escape")
    page.get_by_role("menu").wait_for(state="detached")
    assert menu.evaluate("e => e === document.activeElement")
    assert erreurs == []
    page.close()


def test_icones_depliees_sans_deplacer_les_voisines(navigateur, adresse):
    page, erreurs = ouvrir(navigateur, adresse, "pc", "composants")
    rangee = page.get_by_role("list", name="Albums").get_by_role("listitem").first.get_by_role("group")
    modifier = rangee.get_by_role("button", name="Modifier")
    cibles = rangee.locator("a[aria-label], button[aria-label]")
    avant = [c.bounding_box() for c in cibles.all()]
    modifier.hover()
    assert not modifier.locator(".il-nom").is_visible()                      # pas tout de suite : un passage rapide ne déplie rien
    modifier.locator(".il-nom").wait_for(state="visible")                     # le nom apparaît après ~400 ms de survol
    assert modifier.bounding_box()["width"] > avant[1]["width"]
    apres = [c.bounding_box() for c in cibles.all()]
    assert apres[0] == avant[0] and apres[2] == avant[2] and apres[3] == avant[3]   # les voisines ne bougent pas
    assert erreurs == []
    page.close()


def test_icones_au_toucher_rien_ne_se_deplie(navigateur, adresse):
    page, erreurs = ouvrir(navigateur, adresse, "iphone", "composants", has_touch=True, is_mobile=True)
    rangee = page.get_by_role("list", name="Albums").get_by_role("listitem").first.get_by_role("group")
    plus = rangee.get_by_role("button", name="Plus d'actions")
    plus.tap()
    assert not plus.locator(".il-nom").is_visible()                          # au toucher, aucun nom ne se déplie
    assert erreurs == []
    page.close()


@pytest.mark.parametrize("taille", ["pc", "iphone"])
def test_composants_dates_et_boutons(navigateur, adresse, taille):
    page, erreurs = ouvrir(navigateur, adresse, taille, "composants")
    dates = page.locator("[data-dates]")
    dates.wait_for()
    assert " ".join(dates.inner_text().split()) == "Date 20 déc. 2026 Date et heure 20 déc. 2026, 11:06 Récent il y a 15 s Séjour 3 nuits Impossible date illisible"
    boutons = tuile_nommee(page, "Boutons")
    enregistrer = boutons.get_by_role("button", name="Enregistrer")
    assert enregistrer.get_attribute("aria-disabled") == "true"
    boutons.get_by_role("button", name="Simuler un changement").click()
    assert enregistrer.get_attribute("aria-disabled") is None                # plein dès qu'il y a quelque chose à enregistrer
    assert boutons.get_by_role("button", name="Valider").locator("svg").count() == 1     # la coche
    couleurs = page.evaluate("""() => { const s = document.createElement('i'); s.style.borderColor = 'var(--primary)'
        s.style.borderStyle = 'solid'; document.body.append(s); const c = getComputedStyle(s).borderTopColor; s.remove()
        return [...document.querySelectorAll('section [data-slot=button]')].filter(b => !b.disabled && !b.matches('[class*=variant-link]'))
          .map(b => [getComputedStyle(b).borderTopColor, c, getComputedStyle(b).borderTopWidth]) }""")
    assert couleurs and all(c[0] == c[1] and c[2] == "1px" for c in couleurs)     # pourtour de l'appli, 1 px
    assert erreurs == []
    page.close()


# ---------------------------------------------------------------- revue d'Ultron (boucle pompier) : F1, F6, F9, F20, F22

def test_valider_ignore_le_double_toucher(navigateur, adresse):
    """F1 : le « Valider » arrive sous le doigt ; un deuxième toucher 80 ms après ne supprime rien."""
    page, erreurs = ouvrir(navigateur, adresse, "iphone", "composants", has_touch=True, is_mobile=True)
    tuile = tuile_nommee(page, "Supprimer")
    corbeille = tuile.get_by_role("button", name="Supprimer", exact=True).first
    etat = tuile.locator("[data-efface]")
    x, y = _centre(corbeille)
    corbeille.tap()
    page.wait_for_timeout(80)
    page.touchscreen.tap(x, y)                                               # double toucher : tombe sur « Valider »
    page.wait_for_timeout(200)
    assert etat.inner_text() == ""
    valider = tuile.get_by_role("button", name=re.compile("^Valider"))
    valider.wait_for()                                                       # toujours là, rien n'a été supprimé
    page.wait_for_timeout(700)                                               # un toucher voulu, après la garde, confirme
    valider.tap()
    assert etat.inner_text() == "Supprimé : la corbeille"
    assert erreurs == []
    page.close()


def test_appui_maintenu_annule_si_on_sort_du_bouton(navigateur, adresse):
    """F2 : glisser hors du bouton pendant l'appui annule."""
    page, erreurs = ouvrir(navigateur, adresse, "pc", "composants")
    tuile = tuile_nommee(page, "Supprimer")
    corbeille = tuile.get_by_role("button", name="Supprimer", exact=True).first
    etat = tuile.locator("[data-efface]")
    x, y = _centre(corbeille)
    page.mouse.move(x, y)
    page.mouse.down()
    page.wait_for_timeout(500)
    page.mouse.move(x - 150, y - 150, steps=5)                               # on sort du rectangle
    page.wait_for_timeout(1500)
    page.mouse.up()
    assert etat.inner_text() == ""
    assert erreurs == []
    page.close()


def test_journal_erreur_visible_avec_des_donnees_et_retour_au_filtre(navigateur, adresse):
    """F6 : un échec de lecture s'affiche même quand une liste est déjà là, et le filtre revient à celui qui marche."""
    def journal(req):
        if "origine=externe" in req.url:
            return 503, {"detail": "Le journal est occupé, réessaie dans un instant."}
        return 200, {"lignes": _lignes(), "total": 8, "page": 1, "pages": 1}
    page, erreurs = ouvrir(navigateur, adresse, "pc", "reglages", tolere=("status of 503",), routes={r"/api/journal(\?.*)?$": journal})
    bloc = page.get_by_role("region", name="Journal")
    bloc.locator("summary").first.click()
    bloc.get_by_text("Message d'accueil changé").wait_for()
    bloc.get_by_role("button", name="Autre appli", exact=True).click()
    bloc.get_by_role("alert").get_by_text("Le journal est occupé").wait_for()
    assert bloc.get_by_text("Message d'accueil changé").is_visible()          # la liste reste là
    assert bloc.get_by_role("button", name="Tout", exact=True).get_attribute("aria-pressed") == "true"   # filtre revenu
    assert erreurs == []
    page.close()


def test_de_bout_en_bout_sans_route_simulee(navigateur, adresse):
    """F9 : le vrai serveur, aucune route simulée : régler, retrouver la ligne au Journal, l'annuler, la valeur revient ;
    ouvrir le vrai changelog ; lire le vrai état."""
    ctx = navigateur.new_context(viewport=TAILLES["pc"])
    page = ctx.new_page()
    erreurs = []
    page.on("pageerror", lambda e: erreurs.append(f"exception : {e}"))
    page.on("console", lambda m: erreurs.append(f"console {m.type} : {m.text}") if m.type in ("error", "warning") else None)
    page.goto(adresse + "/#/reglages")
    page.fill("#mot-de-passe", MDP)
    page.click("button[type=submit]")
    tuile = page.get_by_role("region", name="Réglages", exact=True)
    tuile.wait_for()
    page.get_by_text("écriture possible").wait_for()                          # GET /api/etat réel
    page.fill("#message-accueil", "Bonjour de bout en bout")
    tuile.get_by_role("button", name="Enregistrer").click()
    tuile.get_by_text("Réglages enregistrés.").wait_for()
    journal = page.get_by_role("region", name="Journal")
    journal.locator("p", has_text="Message d'accueil").first.wait_for(state="attached")   # la ligne du Journal
    if journal.locator("details[data-repliable]:not([open])").count():                    # liste longue : repliée au départ
        journal.locator("summary").first.click()
    ligne = journal.get_by_role("listitem").filter(has_text="Message d'accueil").first
    ligne.get_by_role("button", name="Annuler", exact=True).click()
    page.get_by_text("Annulé.").wait_for()
    page.reload()
    page.locator("#message-accueil").wait_for()
    assert page.input_value("#message-accueil") == ""                          # la valeur est revenue
    # changelog réel
    page.locator("[data-version]").click()
    dialogue = page.get_by_role("dialog")
    dialogue.get_by_role("heading", level=3).first.wait_for()
    assert re.search(r"\d+\.\d+\.\d+", dialogue.inner_text())
    titres = dialogue.get_by_role("heading", level=3).all_inner_texts()        # les dates des versions sont en forme commune
    assert titres and all(not ISO.search(t) for t in titres)
    assert erreurs == [], erreurs
    page.close()


def test_changelog_fond_inerte_et_focus(navigateur, adresse):
    """F22 : modale ouverte, le reste de la page est inerte ; le focus revient à l'ouverture."""
    page, erreurs = ouvrir(navigateur, adresse, "pc", "reglages")
    ouvreur = page.locator("[data-version]")
    ouvreur.focus()
    ouvreur.press("Enter")
    page.get_by_role("dialog").wait_for()
    assert page.evaluate("document.querySelector('nav[aria-label=Sections]').closest('[inert]') !== null")
    page.get_by_role("dialog").get_by_text("Revue des écrans").wait_for(state="visible", timeout=5000)   # le titre de la version (chargé après l'ouverture)
    page.keyboard.press("Escape")
    page.get_by_role("dialog").wait_for(state="detached")
    assert page.evaluate("document.querySelector('[inert]')") is None
    assert ouvreur.evaluate("e => e === document.activeElement")
    assert erreurs == []
    page.close()


def test_bascule_du_rail_a_900_px_et_adresse_inconnue(navigateur, adresse):
    """F20 : barre du bas sous 900 px, rail à partir de 900 px ; onglet actif à la couleur de l'appli ; adresse inconnue réécrite."""
    page, erreurs = ouvrir(navigateur, adresse, "moyen", "synthese")
    nav = page.locator("nav[aria-label=Sections]")
    assert nav.bounding_box()["y"] > 700                                      # collée en bas
    actif = nav.locator("a[aria-current=page]")
    assert actif.evaluate("e => getComputedStyle(e).backgroundColor") == page.evaluate(
        "(() => { const i = document.createElement('i'); i.style.background = 'var(--primary)'; document.body.append(i); const c = getComputedStyle(i).backgroundColor; i.remove(); return c })()")
    page.close()
    page, erreurs = ouvrir(navigateur, adresse, "limite", "synthese")
    assert page.locator("nav[aria-label=Sections]").bounding_box()["x"] == 0 and page.locator("nav[aria-label=Sections]").bounding_box()["y"] < 5   # rail à gauche
    page.goto(adresse + "/#/nimportequoi")
    page.get_by_role("heading", level=1, name="Synthèse").wait_for()
    assert page.evaluate("location.hash") == "#/synthese"
    assert erreurs == []
    page.close()


# ---------------------------------------------------------------- 0.17.9 : boutons à bascule (aria-pressed)

_RVB = """(couleur) => { const c = document.createElement('canvas'); c.width = c.height = 1
    const x = c.getContext('2d', {colorSpace: 'srgb'}); x.clearRect(0, 0, 1, 1); x.fillStyle = couleur; x.fillRect(0, 0, 1, 1)
    return [...x.getImageData(0, 0, 1, 1).data] }"""


def _lum(c):
    def f(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2])


def _contraste(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


@pytest.mark.parametrize("taille", ["pc", "iphone"])
def test_boutons_a_bascule_choisi_pas_choisi_et_propre(navigateur, adresse, taille):
    page, erreurs = ouvrir(navigateur, adresse, taille, "composants")
    tuile = tuile_nommee(page, "Boutons à bascule")
    favoris = tuile.get_by_role("button", name="Favoris", exact=True)
    alcool = tuile.get_by_role("button", name="Sans alcool", exact=True)
    propre = tuile.get_by_role("button", name="Style propre", exact=True)
    favoris.wait_for()
    assert favoris.get_attribute("aria-pressed") == "true" and alcool.get_attribute("aria-pressed") == "false"

    def rvb(couleur):
        return page.evaluate(_RVB, couleur)

    def lire(b):
        return page.evaluate("""(b) => { const s = getComputedStyle(b); const r = document.documentElement
            return {fond: s.backgroundColor, texte: s.color, bord: s.borderTopColor, largeur: s.borderTopWidth,
                    app: getComputedStyle(r).getPropertyValue('--app'), appTexte: getComputedStyle(r).getPropertyValue('--app-texte'),
                    contraste: getComputedStyle(r).getPropertyValue('--app-contraste')} }""", b.element_handle())

    page.mouse.move(0, 0)
    c, p = lire(favoris), lire(alcool)
    app, app_texte, contraste = rvb(c["app"]), rvb(c["appTexte"]), rvb(c["contraste"])
    # choisi : fond plein --app, texte --app-contraste, pourtour --app
    assert rvb(c["fond"]) == app and rvb(c["bord"]) == app and rvb(c["texte"]) == contraste
    assert _contraste(rvb(c["texte"]), rvb(c["fond"])) >= 4.5
    # pas choisi : fond transparent, pourtour --app, texte --app-texte, contraste sur la carte >= 4,5
    assert rvb(p["fond"])[3] == 0 and rvb(p["bord"]) == app and rvb(p["texte"]) == app_texte and p["largeur"] == "1px"
    carte = rvb("#1f1c19")
    assert _contraste(rvb(p["texte"]), carte) >= 4.5
    # un clic inverse les deux états
    alcool.click()
    favoris.click()
    page.mouse.move(0, 0)
    page.wait_for_timeout(500)                                               # fin de la transition
    assert alcool.get_attribute("aria-pressed") == "true" and rvb(lire(alcool)["fond"]) == app
    assert rvb(lire(favoris)["fond"])[3] == 0 and rvb(lire(favoris)["texte"]) == app_texte
    # survol et focus visibles, dans les deux états
    if taille == "pc":
        for b in (alcool, favoris):
            avant = lire(b)["fond"]
            b.hover()
            page.wait_for_timeout(500)
            assert lire(b)["fond"] != avant, "le survol ne se voit pas"
            page.mouse.move(0, 0)
            page.wait_for_timeout(500)
    for b in (alcool, favoris):
        page.keyboard.press("Tab")
    b = alcool
    b.focus()
    page.keyboard.press("Shift+Tab")
    page.keyboard.press("Tab")
    assert page.evaluate("(b) => getComputedStyle(b).boxShadow", b.element_handle()) != "none"
    # le style propre est gardé : ni fond --app, ni texte --app-contraste
    q = lire(propre)
    assert propre.get_attribute("aria-pressed") == "true"
    assert rvb(q["fond"]) != app and rvb(q["texte"]) != contraste
    # un bouton sans aria-pressed ne change pas : pourtour --app, fond propre à sa variante
    autre = page.get_by_role("button", name="Vérifier", exact=True)
    assert autre.get_attribute("aria-pressed") is None
    assert rvb(lire(autre)["bord"]) == app
    assert erreurs == []
    page.close()


# ---------------------------------------------------------------- 0.18.0 : « En attente » et annuler qui efface

@pytest.mark.parametrize("taille", ["pc", "iphone"])
def test_connexion_fiche_en_attente_grise_avec_sa_phrase(navigateur, adresse, taille):
    fiche = {"id": "dime", "nom": "Dîme", "genre": "maison", "cible": "dime", "etat": "attente", "lit": "Les taux.",
             "ecrit": "Rien.", "reglage": None, "detail": "Aucun taux publié par Dîme pour l'instant.",
             "verifie_le": None, "derniere_ecriture": None, "gestes": [], "guide": None, "contenu": None,
             "importe_le": None, "reglages": []}
    page, erreurs = ouvrir(navigateur, adresse, taille, "connexion", routes={
        r"/api/maison/services$": (200, {"contrat": 3, "appli": "socle", "simule": False, "services": [fiche]})})
    carte = page.locator("article", has=page.get_by_role("heading", name="Dîme"))
    carte.get_by_text("En attente", exact=True).wait_for()
    carte.get_by_text("Aucun taux publié par Dîme").wait_for()
    couleurs = carte.evaluate("""a => { const voyant = a.querySelector('span[aria-hidden]')
        const rouge = document.createElement('i'); rouge.className = 'text-destructive'; a.append(rouge)
        const sortie = { classes: voyant.className, rouge: getComputedStyle(rouge).color,
                         textes: [...a.querySelectorAll('span, p, dd')].map(e => getComputedStyle(e).color) }
        rouge.remove(); return sortie }""")
    assert "bg-muted-foreground" in couleurs["classes"] and "destructive" not in couleurs["classes"]
    assert couleurs["rouge"] not in couleurs["textes"]
    sans_debordement(page)
    assert erreurs == []
    page.close()


def test_journal_annuler_qui_efface_demande_l_appui_maintenu(navigateur, adresse):
    annulations = []
    base = {"service": None, "geste": None, "detail": None, "annulee": False, "annulable": True, "geste_annulables": 0,
            "origine": "ecran"}
    lignes = [
        {**base, "id": 1, "le": "2026-12-20T11:06:00+01:00", "phrase": "Date ajoutée", "maintenir": True},
        {**base, "id": 2, "le": "2026-12-19T11:06:00+01:00", "phrase": "Date changée"},
        {**base, "id": 3, "le": "2026-12-18T03:00:00+01:00", "phrase": "Date de nuit", "geste": "n1",
         "geste_annulables": 2, "geste_maintenir": True},
    ]

    def noter(req):
        annulations.append(req.url)
        return 200, {"ok": True, "id": 1, "nouvelle": 9, "geste": "n1", "annulees": 2, "refusees": []}

    page, erreurs = ouvrir(navigateur, adresse, "pc", "reglages", routes={
        r"/api/journal(\?.*)?$": (200, {"lignes": lignes, "total": 3, "page": 1, "pages": 1}),
        r"/api/journal/[^/]+/annuler$": noter, r"/api/journal/geste/[^/]+/annuler$": noter})
    bloc = page.get_by_role("region", name="Journal")
    bloc.get_by_text("Date ajoutée").wait_for()
    boutons = bloc.get_by_role("button", name="Annuler", exact=True)
    assert boutons.count() == 3
    assert bloc.locator(".bm").count() == 2                              # la ligne 1 et « Annuler les 2 lignes »
    maintenu = bloc.locator(".bm button").first
    maintenu.click()                                                     # un clic court n'efface rien
    page.wait_for_timeout(300)
    assert annulations == []
    maintenu.hover()
    page.mouse.down()
    page.wait_for_timeout(1800)
    page.mouse.up()
    bloc.get_by_text("Annulé.").wait_for()
    assert len(annulations) == 1 and annulations[0].endswith("/api/journal/1/annuler")
    page.wait_for_timeout(300)                                           # clic court puis appui aussitôt : pas de « Valider » après coup
    assert bloc.get_by_role("button", name=re.compile("^Valider")).count() == 0
    boutons.nth(1).click()                                               # la ligne ordinaire : un clic suffit
    page.wait_for_timeout(300)
    assert annulations[-1].endswith("/api/journal/2/annuler")
    assert bloc.locator(".bm button", has_text="Annuler les 2 lignes").count() == 1
    assert erreurs == []
    page.close()


# ---------------------------------------------------------------- 0.19.0 : parcours en frise

MOTS_FRISE = {"fait": "Fait", "date_passee": "Date passée", "manque": "Il manque quelque chose", "en_cours": "En cours",
              "sans_objet": "Sans objet", "a_venir": "À venir"}


def _couleur(page, variable):
    return page.evaluate("""(v) => { const s = document.createElement('i'); s.style.color = `var(${v})`
        document.body.append(s); const c = getComputedStyle(s).color; s.remove(); return c }""", variable)


@pytest.mark.parametrize("taille", [*TAILLES, "limite", "moyen"])
def test_frise_statuts_couleurs_panneau_et_largeur(navigateur, adresse, taille):
    page, erreurs = ouvrir(navigateur, adresse, taille, "composants")
    frise = page.locator("[data-frise=complete]")
    liste = frise.get_by_role("list", name="Un parcours d’exemple")
    assert liste.evaluate("e => e.tagName") == "OL" and liste.locator("> li").count() == 6
    rouge, orange = _couleur(page, "--destructive"), _couleur(page, "--relancer")
    for statut, mot in MOTS_FRISE.items():
        ligne = liste.locator(f"> li[data-etape={statut}]")
        texte = ligne.locator("[data-statut]")
        assert texte.inner_text() == mot
        couleur = texte.evaluate("e => getComputedStyle(e).color")
        assert (couleur == rouge) == (statut == "date_passee") and (couleur == orange) == (statut == "manque"), statut
    # dates, mention neutre par date, confirmation tombée et confirmation à la main
    liste.get_by_text("confirmé à la main le 4 janv. 2027").wait_for()
    liste.get_by_text("confirmation retirée le 12 avr. 2027 : les données ont changé").wait_for()
    assert liste.locator("li[data-etape=fait] [data-date]").inner_text() == "1 janv. 2027"
    mentions = {"manque": "date provisoire", "en_cours": "date non vérifiée"}
    for statut, mot in mentions.items():
        assert liste.locator(f"li[data-etape={statut}] [data-mention]").inner_text().strip() == mot
    assert liste.locator("[data-mention]").count() == 2                       # « vérifiée » n'affiche rien
    assert liste.locator("li[data-etape=a_venir] [data-date]").inner_text() == "date non publiée"
    assert liste.locator("li[data-etape=sans_objet] [data-date]").count() == 0
    # la date et sa mention restent neutres : orange et rouge ne disent que des statuts
    neutre = _couleur(page, "--muted-foreground")
    for element in liste.locator("[data-date], [data-mention]").all():
        assert element.evaluate("e => getComputedStyle(e).color") == neutre
    colores = liste.evaluate("""(ol, c) => [...ol.querySelectorAll('*')]
        .filter((e) => c.includes(getComputedStyle(e).backgroundColor))
        .map((e) => e.closest('[data-marque]')?.dataset.marque ?? 'hors marque')""", [rouge, orange])
    assert sorted(colores) == ["date_passee", "manque"]
    # étape en cours annoncée ; choisir ouvre le panneau sans changer l'étape en cours
    en_cours = liste.locator("[aria-current=step]")
    assert en_cours.count() == 1 and "Analyse et vérification" in en_cours.inner_text()
    assert en_cours.get_attribute("aria-expanded") == "true"
    page.locator("[data-panneau=analyse]").wait_for()
    liste.get_by_role("button", name="Papiers rassemblés").click()
    page.locator("[data-panneau=papiers]").wait_for()
    frise.get_by_role("heading", name="3. Papiers rassemblés").wait_for()
    assert "Analyse et vérification" in liste.locator("[aria-current=step]").inner_text()
    # clavier : flèches, début, fin (sans sortir de la liste), Entrée ouvre
    premier = liste.get_by_role("button", name="Fiche à jour")
    premier.focus()
    for touche, attendu in (("ArrowUp", "Fiche à jour"), ("ArrowDown", "Gestes avant"), ("End", "Réponse reçue"),
                            ("ArrowDown", "Réponse reçue"), ("Home", "Fiche à jour")):
        page.keyboard.press(touche)
        assert attendu in page.evaluate("document.activeElement.textContent"), touche
    page.keyboard.press("Enter")
    page.locator("[data-panneau=profil]").wait_for()
    # 900 px et plus : panneau à droite de la frise ; plus étroit : dessous
    a, b = liste.bounding_box(), frise.locator("section").bounding_box()
    if taille in ("pc", "limite"):
        assert b["x"] >= a["x"] + a["width"]
    else:
        assert b["y"] >= a["y"] + a["height"]
    for ligne in liste.locator("[data-etape-bouton]").all():          # rien de coupé dans une ligne ; cible de 44 px
        assert ligne.evaluate("e => e.scrollWidth <= e.clientWidth + 1 && e.getBoundingClientRect().height >= 44")
    sans_debordement(page)
    assert erreurs == []
    page.close()


@pytest.mark.parametrize("taille", TAILLES)
def test_frise_en_consultation_sans_bouton_ni_ecriture(navigateur, adresse, taille):
    page, erreurs = ouvrir(navigateur, adresse, taille, "composants")
    demandes = []
    page.on("request", lambda r: demandes.append(r.method) if r.method != "GET" else None)
    frise = page.locator("[data-frise=lecture]")
    lignes = frise.locator("ol > li")
    lignes.first.wait_for()
    assert lignes.count() == 2                                        # l'étape en cours et la suivante
    assert "4. Analyse et vérification" in lignes.nth(0).inner_text() and lignes.nth(0).get_attribute("aria-current") == "step"
    assert "6. Réponse reçue" in lignes.nth(1).inner_text()           # « sans objet » sauté
    assert lignes.nth(1).get_attribute("aria-current") is None
    assert frise.locator("button, a, input, select, [data-panneau]").count() == 0
    lignes.nth(0).click()
    assert demandes == []
    sans_debordement(page)
    assert erreurs == []
    page.close()
