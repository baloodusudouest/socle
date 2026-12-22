"""Signe les fichiers communs du socle et, si on lui donne des dossiers d'applis, les y copie tels quels.

Fichiers communs :
  app/maison.py                                   empreinte en dernière ligne (« # empreinte: … »)
  frontend/src/lib/services/FicheService.svelte   0.10.0 : fiche d'un service (contrat 3)
  frontend/src/lib/services/Services.svelte       0.10.0 : écran « Connexion » commun
  frontend/src/lib/services/AllerALaTuile.svelte  0.12.0 : ouvre « À traiter » sur la tuile « ?tuile=<id> » (contrat 4)
  (les .svelte portent « <!-- empreinte: … --> » en dernière ligne)
  frontend/src/lib/components/FriseEtapes.svelte  0.19.0 : parcours en frise (option --composants)
  frontend/src/lib/frise.ts                       0.19.0 : ses types et ses mots (« // empreinte: … » en dernière ligne)

  python tools/diffuser_maison.py                         # signe seulement
  python tools/diffuser_maison.py ../carnet ../millesime  # signe puis copie dans chaque appli (mêmes chemins)
  python tools/diffuser_maison.py --sans-interface ../verif-dates-photos   # maison.py seul (appli sans Svelte commun)
  python tools/diffuser_maison.py --paperless ../gazette ../dime   # 0.12.0 : ajoute app/paperless.py (signé) et
                                                                   # tests/faux_paperless.py aux applis reliées à Paperless
  python tools/diffuser_maison.py --journal ../carnet              # 0.17.0 : ajoute app/journal.py (signé, journal commun)
  python tools/diffuser_maison.py --composants ../dime ../bastide  # 0.19.0 : ajoute FriseEtapes.svelte et frise.ts (signés).
      # Ils emploient lib/dates.ts, le bouton du socle et les couleurs d'app.css (--app, --relancer, --destructive,
      # --valide) : l'appli les a déjà depuis le socle 0.17.0.

0.17.0 : la ligne « VERSION_SOCLE = "…" » de maison.py, paperless.py et journal.py est réécrite avec la version du
socle (app/__init__.py) AVANT la signature : la signature couvre cette ligne, et la version publiée dans /health
(version_socle) est toujours celle du socle d'où vient la copie.
"""
from __future__ import annotations

import hashlib
import re
import shutil
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
SOURCE = RACINE / "app" / "maison.py"
MARQUE = "\n# empreinte: "
INTERFACE = [RACINE / "frontend" / "src" / "lib" / "services" / n for n in ("FicheService.svelte", "Services.svelte", "AllerALaTuile.svelte")]
MARQUE_INTERFACE = "\n<!-- empreinte: "
MARQUE_TS = "\n// empreinte: "                                  # 0.19.0 : un .ts ne lit pas un commentaire HTML
_FRONT = RACINE / "frontend" / "src" / "lib"
COMPOSANTS = [_FRONT / "components" / "FriseEtapes.svelte", _FRONT / "frise.ts"]   # 0.19.0 : --composants
PAPERLESS = RACINE / "app" / "paperless.py"                     # 0.12.0 : client Paperless commun (même marque que maison.py)
FAUX_PAPERLESS = RACINE / "tests" / "faux_paperless.py"
JOURNAL = RACINE / "app" / "journal.py"                         # 0.17.0 : journal commun (même marque que maison.py)
INIT = RACINE / "app" / "__init__.py"
_LIGNE_VERSION = re.compile(r'^VERSION_SOCLE = "[^"]*"', re.M)


def version_socle(init: Path = INIT) -> str:
    """La version du socle, lue dans app/__init__.py (__version__ = "…")."""
    m = re.search(r'^__version__ = "([^"]+)"', init.read_text(encoding="utf-8"), re.M)
    if not m:
        raise SystemExit(f"__version__ introuvable dans {init}")
    return m.group(1)


def ecrire_version(source: Path, version: str | None = None) -> bool:
    """Écrit la version du socle dans la ligne « VERSION_SOCLE = "…" » du fichier (le commentaire de fin de ligne
    reste). Rend vrai si le fichier a cette ligne. Sans effet sur un fichier qui n'en a pas."""
    texte = source.read_text(encoding="utf-8")
    if not _LIGNE_VERSION.search(texte):
        return False
    neuf = _LIGNE_VERSION.sub(lambda _: f'VERSION_SOCLE = "{version or version_socle()}"', texte, count=1)
    if neuf != texte:
        source.write_text(neuf, encoding="utf-8")
    return True


def _empreinte(corps: str) -> str:
    return hashlib.sha256(corps.encode("utf-8")).hexdigest()[:16]


def signer(source: Path = SOURCE, version: str | None = None) -> str:
    ecrire_version(source, version)
    texte = source.read_text(encoding="utf-8")
    corps = texte.rsplit(MARQUE, 1)[0].rstrip("\n")
    empreinte = _empreinte(corps)
    source.write_text(corps + MARQUE + empreinte + "\n", encoding="utf-8")
    return empreinte


def signer_interface(chemin: Path) -> str:
    """Signe un fichier d'interface ; la forme de la marque suit l'extension (.svelte ou .ts)."""
    marque, fin = (MARQUE_TS, "") if chemin.suffix == ".ts" else (MARQUE_INTERFACE, " -->")
    texte = chemin.read_text(encoding="utf-8")
    corps = texte.rsplit(marque, 1)[0].rstrip("\n")
    empreinte = _empreinte(corps)
    chemin.write_text(corps + marque + empreinte + fin + "\n", encoding="utf-8")
    return empreinte


if __name__ == "__main__":
    args = sys.argv[1:]
    avec_interface = "--sans-interface" not in args
    avec_paperless = "--paperless" in args
    avec_journal = "--journal" in args
    avec_composants = "--composants" in args
    dossiers = [a for a in args if a not in ("--sans-interface", "--paperless", "--journal", "--composants")]
    print("maison.py", signer())
    print("paperless.py", signer(PAPERLESS))
    print("journal.py", signer(JOURNAL))
    for f in INTERFACE + COMPOSANTS:
        print(f.name, signer_interface(f))
    for dossier in dossiers:
        cible = Path(dossier) / "app" / "maison.py"
        shutil.copyfile(SOURCE, cible)
        print("copié dans", cible)
        if avec_interface:
            rep = Path(dossier) / "frontend" / "src" / "lib" / "services"
            rep.mkdir(parents=True, exist_ok=True)
            for f in INTERFACE:
                shutil.copyfile(f, rep / f.name)
                print("copié dans", rep / f.name)
        if avec_composants:
            for f in COMPOSANTS:
                destination = Path(dossier) / f.relative_to(RACINE)
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(f, destination)
                print("copié dans", destination)
        if avec_journal:
            shutil.copyfile(JOURNAL, Path(dossier) / "app" / "journal.py")
            print("copié dans", Path(dossier) / "app" / "journal.py")
        if avec_paperless:
            shutil.copyfile(PAPERLESS, Path(dossier) / "app" / "paperless.py")
            (Path(dossier) / "tests").mkdir(exist_ok=True)
            shutil.copyfile(FAUX_PAPERLESS, Path(dossier) / "tests" / "faux_paperless.py")
            print("copié dans", Path(dossier) / "app" / "paperless.py", "et tests/faux_paperless.py")
