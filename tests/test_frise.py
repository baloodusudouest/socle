"""Socle 0.19.0 : parcours en frise. Les aides de frontend/src/lib/frise.ts (lues par Node, sans compilation) et la
diffusion signée de FriseEtapes.svelte et frise.ts. Les tests d'écran sont dans test_ecran.py. Données inventées."""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]
LIB = RACINE / "frontend" / "src" / "lib"
COMPOSANTS = {"components/FriseEtapes.svelte": "\n<!-- empreinte: ", "frise.ts": "\n// empreinte: "}


def empreinte_juste(chemin: Path, marque: str) -> bool:
    """Le calcul qu'une appli refait dans son test : SHA-256 (16 caractères) de tout ce qui précède la marque."""
    corps, _, fin = chemin.read_text(encoding="utf-8").rpartition(marque)
    return fin.split()[0] == hashlib.sha256(corps.rstrip("\n").encode("utf-8")).hexdigest()[:16]


@pytest.mark.parametrize("nom", COMPOSANTS)
def test_les_composants_sont_signes(nom):
    assert empreinte_juste(LIB / nom, COMPOSANTS[nom])


@pytest.mark.parametrize("options", [["--composants"], []])
def test_diffusion_des_composants_seulement_sur_demande(tmp_path, options):
    socle, appli = tmp_path / "socle", tmp_path / "appli"
    for dossier in ("app", "tools", "tests", "frontend/src/lib"):
        shutil.copytree(RACINE / dossier, socle / dossier, ignore=shutil.ignore_patterns("__pycache__", "static"))
    (appli / "app").mkdir(parents=True)
    with (socle / "frontend/src/lib/frise.ts").open("a", encoding="utf-8") as f:     # corps changé : signature refaite
        f.write("// retouche\n")
    subprocess.run([sys.executable, str(socle / "tools" / "diffuser_maison.py"), *options, str(appli)],
                   check=True, capture_output=True)
    for nom, marque in COMPOSANTS.items():
        copie = appli / "frontend" / "src" / "lib" / nom
        assert copie.exists() == bool(options), nom
        if options:
            assert copie.read_bytes() == (socle / "frontend" / "src" / "lib" / nom).read_bytes()
            assert empreinte_juste(copie, marque)


@pytest.mark.skipif(not shutil.which("node"), reason="Node absent")
def test_aides_de_la_frise():
    etapes = [{"id": i, "nom": i, "statut": s} for i, s in
              (("a", "date_passee"), ("b", "fait"), ("c", "manque"), ("d", "en_cours"), ("e", "sans_objet"), ("f", "a_venir"))]
    script = f"""
    import * as f from {json.dumps((LIB / "frise.ts").as_uri())}
    const e = {json.dumps(etapes)}
    const id = (x) => x?.id ?? null
    const seules = (...statuts) => e.filter((x) => statuts.includes(x.statut))
    console.log(JSON.stringify({{
      courante: [id(f.etapeCourante(e)), id(f.etapeCourante(e, 'f')), id(f.etapeCourante(e, null)),
                 id(f.etapeCourante(e, 'inconnue')), id(f.etapeCourante(seules('date_passee', 'manque'))),
                 id(f.etapeCourante(seules('date_passee', 'fait'))), id(f.etapeCourante(seules('fait', 'sans_objet')))],
      suivante: [id(f.etapeSuivante(e, e[2])), id(f.etapeSuivante(e, e[3])), id(f.etapeSuivante(e, e[5])), id(f.etapeSuivante(e, null))],
      dates: [{{}}, {{date: null}}, {{date: ''}}, {{date: '2027-02-31'}}, {{date: '2027-05-27'}}].map(f.libelleDate),
      mentions: [{{}}, {{date: null, confiance: 'rouge'}}, {{date: '2027-05-27'}}, {{date: '2027-05-27', confiance: 'vert'}},
                 {{date: '2027-05-27', confiance: 'orange'}}, {{date: '2027-05-27', confiance: 'rouge'}}].map(f.mentionDate),
      phrases: [f.phraseForce({{force: '2027-01-04'}}), f.phraseRetiree({{retiree: '2027-04-12'}}), f.phraseForce({{force: null}}), f.phraseRetiree({{}})],
      mots: Object.keys(f.MOTS_STATUT),
    }}))
    """
    r = subprocess.run(["node", "--experimental-strip-types", "--no-warnings", "--input-type=module", "-e", script],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    lu = json.loads(r.stdout)
    assert lu["courante"] == ["d", "f", None, "d", "c", "a", None]
    assert lu["suivante"] == ["d", "f", None, None]
    assert lu["dates"] == ["", "date non publiée", "date non publiée", "date non publiée", "27 mai 2027"]
    assert lu["mentions"] == ["", "", "", "", "date provisoire", "date non vérifiée"]
    assert lu["phrases"] == ["confirmé à la main le 4 janv. 2027",
                             "confirmation retirée le 12 avr. 2027 : les données ont changé", "", ""]
    assert lu["mots"] == ["fait", "en_cours", "manque", "a_venir", "sans_objet", "date_passee"]
