"""0.17.0 : tools/diffuser_maison.py écrit la version du socle dans VERSION_SOCLE de chaque fichier diffusé, avant de
signer ; /health ne dit plus « jamais » quand une copie réussie récente est écrite sur disque. Données inventées."""
import importlib.util
import json
import re
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from app import __version__, journal as historique, maison, paperless

RACINE = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("diffuser_maison", RACINE / "tools" / "diffuser_maison.py")
diffuser = importlib.util.module_from_spec(spec)
spec.loader.exec_module(diffuser)


def test_les_trois_fichiers_diffuses_portent_la_version_du_socle():
    assert maison.VERSION_SOCLE == paperless.VERSION_SOCLE == historique.VERSION_SOCLE == __version__
    assert diffuser.version_socle() == __version__


@pytest.mark.parametrize("nom", ["maison.py", "paperless.py", "journal.py"])
def test_signature_valide_et_couvre_la_version(nom):
    chemin = RACINE / "app" / nom
    assert maison.empreinte_calculee(chemin) == maison.empreinte_ecrite(chemin)
    assert f'VERSION_SOCLE = "{__version__}"' in chemin.read_text(encoding="utf-8")


def test_signer_ecrit_la_version_avant_de_signer(tmp_path):
    source = tmp_path / "fichier.py"
    source.write_text('"""x"""\nVERSION_SOCLE = "0.1.0"      # un commentaire gardé\nAUTRE = "0.1.0"\n', encoding="utf-8")
    e1 = diffuser.signer(source, version="9.8.7")
    texte = source.read_text(encoding="utf-8")
    assert 'VERSION_SOCLE = "9.8.7"      # un commentaire gardé' in texte and 'AUTRE = "0.1.0"' in texte
    assert maison.empreinte_calculee(source) == maison.empreinte_ecrite(source) == e1
    assert diffuser.signer(source, version="9.8.8") != e1                  # la version change la signature
    assert 'VERSION_SOCLE = "9.8.8"' in source.read_text(encoding="utf-8")
    assert diffuser.signer(source, version="9.8.8") == maison.empreinte_ecrite(source)    # stable à l'identique


def test_un_fichier_sans_ligne_de_version_est_seulement_signe(tmp_path):
    source = tmp_path / "autre.py"
    source.write_text('"""x"""\nA = 1\n', encoding="utf-8")
    assert diffuser.ecrire_version(source, "1.2.3") is False
    diffuser.signer(source, version="1.2.3")
    assert "VERSION_SOCLE" not in source.read_text(encoding="utf-8")


def test_la_version_est_lue_dans_init(tmp_path):
    init = tmp_path / "__init__.py"
    init.write_text('__version__ = "4.5.6"\n', encoding="utf-8")
    assert diffuser.version_socle(init) == "4.5.6"
    init.write_text("rien\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        diffuser.version_socle(init)


def test_diffusion_dans_une_appli_copie_les_trois_fichiers_a_la_version_du_socle(tmp_path, monkeypatch):
    """Copie réelle de la chaîne (signer puis copier) vers un dossier d'appli inventé, sans toucher au socle."""
    socle = tmp_path / "socle"
    for rel in ("app/maison.py", "app/paperless.py", "app/journal.py", "app/__init__.py", "tests/faux_paperless.py"):
        (socle / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(RACINE / rel, socle / rel)
    (socle / "app/__init__.py").write_text('__version__ = "7.7.7"\n', encoding="utf-8")
    appli = tmp_path / "appli"
    (appli / "app").mkdir(parents=True)
    for nom, attendu in (("maison", "7.7.7"), ("paperless", "7.7.7"), ("journal", "7.7.7")):
        source = socle / "app" / f"{nom}.py"
        diffuser.signer(source, diffuser.version_socle(socle / "app" / "__init__.py"))
        shutil.copyfile(source, appli / "app" / f"{nom}.py")
        copie = appli / "app" / f"{nom}.py"
        assert f'VERSION_SOCLE = "{attendu}"' in copie.read_text(encoding="utf-8")
        assert maison.empreinte_calculee(copie) == maison.empreinte_ecrite(copie)


# ---------------------------------------------------------------- « copie-des-bases » n'est plus « jamais »

@pytest.fixture(autouse=True)
def copie_neuve():
    maison._COPIE.update(dossier=None, dernier=None)
    yield
    maison._COPIE.update(dossier=None, dernier=None)


def ecrire_copie(dossier, il_y_a: timedelta, ok=True):
    dossier.mkdir(parents=True, exist_ok=True)
    le = (datetime.now().astimezone() - il_y_a).isoformat(timespec="seconds")
    (dossier / "copie.json").write_text(json.dumps({"le": le, "ok": ok, "bases": ["a.db"], "taille": 10}))


def etat_tache(reg):
    return next(t for t in reg.etat() if t["nom"] == maison.TACHE_COPIE)


def demarrer(monkeypatch, tmp_path):
    """Démarre planifier_copie sans rien copier : le premier tour est sauté (la boucle s'arrête avant)."""
    import asyncio
    reg = maison.Taches()
    monkeypatch.setattr(maison, "TACHES", reg)
    asyncio.run(maison.planifier_copie("carnet", [tmp_path / "a.db"], tmp_path / "copies", tours=0))
    return reg


def test_copie_reussie_recente_sur_disque_donne_ok_au_demarrage(tmp_path, monkeypatch):
    ecrire_copie(tmp_path / "copies", timedelta(hours=7))
    e = etat_tache(demarrer(monkeypatch, tmp_path))
    assert e["etat"] == "ok" and e["derniere_reussite"]
    assert maison.copie_base_etat()["ok"] is True


def test_copie_trop_vieille_reste_en_retard_et_pas_jamais(tmp_path, monkeypatch):
    ecrire_copie(tmp_path / "copies", timedelta(days=3))
    reg = demarrer(monkeypatch, tmp_path)
    assert etat_tache(reg)["etat"] == "en_retard"


def test_copie_ratee_ou_absente_ne_change_rien(tmp_path, monkeypatch):
    ecrire_copie(tmp_path / "copies", timedelta(hours=1), ok=False)
    assert etat_tache(demarrer(monkeypatch, tmp_path))["etat"] == "jamais"
    shutil.rmtree(tmp_path / "copies")
    assert etat_tache(demarrer(monkeypatch, tmp_path))["etat"] == "jamais"
    (tmp_path / "copies").mkdir()
    (tmp_path / "copies" / "copie.json").write_text("pas du json")
    assert etat_tache(demarrer(monkeypatch, tmp_path))["etat"] == "jamais"


def test_amorcer_ne_recule_pas_et_ignore_les_taches_a_la_demande():
    h = [1_800_000_000.0]
    reg = maison.Taches(horloge=lambda: h[0])
    reg.declarer("boucle", 3600)
    reg.amorcer("boucle", h[0] - 100)
    reg.amorcer("boucle", h[0] - 5000)                         # plus ancien : sans effet
    assert reg.etat()[0]["derniere_reussite"] == datetime.fromtimestamp(h[0] - 100).astimezone().isoformat(timespec="seconds")
    reg.amorcer("boucle", None)
    reg.amorcer("inconnue", h[0])
    reg.declarer("import", type="demande")
    reg.amorcer("import", h[0])
    assert [t["etat"] for t in reg.etat()] == ["ok", "jamais"]


def test_la_vraie_copie_du_soir_prend_le_relais(tmp_path, monkeypatch):
    """Après une copie faite par la boucle, l'état vient du tour (pas de régression de l'état « ok »)."""
    import asyncio
    import sqlite3
    base = tmp_path / "a.db"
    with sqlite3.connect(base) as c:
        c.execute("CREATE TABLE t (x)")
    reg = maison.Taches()
    monkeypatch.setattr(maison, "TACHES", reg)
    monkeypatch.setattr(maison, "prochaine_copie", lambda heure: datetime.now(timezone.utc))

    async def dormir(s):
        raise AssertionError("ne doit pas attendre")

    asyncio.run(maison.planifier_copie("carnet", [base], tmp_path / "copies", dormir=dormir, tours=1))
    assert etat_tache(reg)["etat"] == "ok" and maison.copie_base_etat()["ok"] is True


def test_copie_de_nuit_emporte_le_journal_commun_s_il_existe(tmp_path, monkeypatch):
    """0.17.2 (Ultron sur Registre) : journal.db, à côté de la base de l'appli, part dans la copie de nuit ;
    une appli sans Journal n'a pas ce fichier et sa copie marche comme avant."""
    import asyncio
    import sqlite3
    for nom in ("a.db", "journal.db"):
        with sqlite3.connect(tmp_path / nom) as c:
            c.execute("CREATE TABLE t (x)")
    monkeypatch.setattr(maison, "TACHES", maison.Taches())
    monkeypatch.setattr(maison, "prochaine_copie", lambda heure: datetime.now(timezone.utc))

    async def dormir(s):
        raise AssertionError("ne doit pas attendre")

    asyncio.run(maison.planifier_copie("carnet", [tmp_path / "a.db"], tmp_path / "copies", dormir=dormir, tours=1))
    noms = sorted(p.name for p in (tmp_path / "copies").iterdir())
    assert any(n.startswith("journal") for n in noms) and any(n.startswith("a") for n in noms), noms
    (tmp_path / "journal.db").unlink()
    asyncio.run(maison.planifier_copie("carnet", [tmp_path / "a.db"], tmp_path / "copies2", dormir=dormir, tours=1))
    assert maison.copie_base_etat()["ok"] is True
