"""0.17.0 (charte § 1 « Bas du rail », § 8 Routes) : GET /api/changelog — les 10 dernières versions de CHANGELOG.md,
Markdown brut ; le Dockerfile met CHANGELOG.md dans l'image. Données inventées pour l'analyse, vrai fichier pour la route."""
import dataclasses
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import __version__, main, maison
from app.config import Config

RACINE = Path(__file__).resolve().parent.parent
MOT_DE_PASSE = "mot-de-passe-de-test"


@pytest.fixture()
def client(tmp_path):
    main.ETAT.clear()
    main.ETAT["cfg"] = Config(password=MOT_DE_PASSE, data=tmp_path, static=tmp_path / "static", attente_connexion=False)
    with TestClient(main.app) as c:
        assert c.post("/api/connexion", json={"mot_de_passe": MOT_DE_PASSE}).status_code == 200
        yield c
    main.ETAT.clear()


def test_route_fermee_sans_session(tmp_path):
    main.ETAT.clear()
    main.ETAT["cfg"] = Config(password=MOT_DE_PASSE, data=tmp_path, static=tmp_path / "static", attente_connexion=False)
    with TestClient(main.app) as c:
        assert c.get("/api/changelog").status_code == 401
    main.ETAT.clear()


def test_au_plus_dix_versions_la_premiere_est_la_version_du_socle(client):
    r = client.get("/api/changelog")
    assert r.status_code == 200 and r.headers["cache-control"] == "no-store"
    corps = r.json()
    assert corps["version"] == __version__
    assert 1 <= len(corps["versions"]) <= 10
    assert len(corps["versions"]) == 10                                  # le vrai fichier en a plus de dix
    premiere = corps["versions"][0]
    assert premiere["version"] == __version__
    assert set(premiere) == {"version", "date", "titre", "texte"}
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", premiere["date"])
    assert premiere["texte"].strip() and not premiere["texte"].lstrip().startswith("##")
    versions = [v["version"] for v in corps["versions"]]
    assert len(set(versions)) == 10


def test_le_changelog_du_depot_est_le_vrai_fichier(client):
    texte = (RACINE / "CHANGELOG.md").read_text(encoding="utf-8")
    assert re.search(rf"^## {re.escape(__version__)} — ", texte, re.M)
    premiere = client.get("/api/changelog").json()["versions"][0]
    assert premiere["texte"] in texte


def test_markdown_brut_jamais_de_html_produit(tmp_path):
    fichier = tmp_path / "CHANGELOG.md"
    fichier.write_text("# Journal\n\n## 1.2.0 — 3 janvier 2027 (Titre <b>gras</b>)\n- **fait** `code` <script>x()</script>\n\n"
                       "## 1.1.0 — 02/12/2026\nTexte\n\n## 1.0.0 — 2026-11-11\nPremière\n\n## pas une version\nignoré\n",
                       encoding="utf-8")
    v = maison.lire_changelog(fichier)
    assert [x["version"] for x in v] == ["1.2.0", "1.1.0", "1.0.0"]
    assert [x["date"] for x in v] == ["2027-01-03", "2026-12-02", "2026-11-11"]
    assert v[0]["titre"] == "Titre <b>gras</b>"
    assert v[0]["texte"] == "- **fait** `code` <script>x()</script>"       # tel quel : c'est l'interface qui échappe
    assert v[1]["texte"] == "Texte" and v[2]["texte"] == "Première\n\n## pas une version\nignoré"   # un « ## » qui n'est pas une version reste dans le texte


def test_section_pas_une_version_ne_coupe_pas_la_precedente(tmp_path):
    fichier = tmp_path / "CHANGELOG.md"
    fichier.write_text("## 1.0.0 — 1 janvier 2027\nA\n### Détail\nB\n", encoding="utf-8")
    assert maison.lire_changelog(fichier)[0]["texte"] == "A\n### Détail\nB"


def test_fichier_absent_ou_vide(tmp_path):
    assert maison.lire_changelog(tmp_path / "rien.md") == []
    (tmp_path / "vide.md").write_text("", encoding="utf-8")
    assert maison.lire_changelog(tmp_path / "vide.md") == []
    assert maison.lire_changelog(tmp_path / "vide.md", n=0) == []


def test_n_limite_et_cache_suit_le_fichier(tmp_path):
    f = tmp_path / "CHANGELOG.md"
    f.write_text("".join(f"## 1.{i}.0 — {i + 1} janvier 2027\nligne {i}\n\n" for i in range(15, 0, -1)), encoding="utf-8")
    assert len(maison.lire_changelog(f)) == 10 and len(maison.lire_changelog(f, 3)) == 3
    f.write_text("## 9.0.0 — 1 février 2027\nneuf\n", encoding="utf-8")
    assert [v["version"] for v in maison.lire_changelog(f)] == ["9.0.0"]


def test_la_route_lit_le_fichier_de_la_config(tmp_path):
    f = tmp_path / "AUTRE.md"
    f.write_text("## 3.0.0 — 5 mars 2027 (Autre)\nContenu\n", encoding="utf-8")
    main.ETAT.clear()
    main.ETAT["cfg"] = Config(password=MOT_DE_PASSE, data=tmp_path / "d", static=tmp_path / "static",
                              attente_connexion=False, changelog=f)
    with TestClient(main.app) as c:
        c.post("/api/connexion", json={"mot_de_passe": MOT_DE_PASSE})
        assert c.get("/api/changelog").json()["versions"] == [
            {"version": "3.0.0", "date": "2027-03-05", "titre": "Autre", "texte": "Contenu"}]
    main.ETAT.clear()


def test_le_dockerfile_copie_changelog_dans_l_image_finale():
    docker = (RACINE / "Dockerfile").read_text(encoding="utf-8")
    finale = docker.rsplit("\nFROM ", 1)[1]                           # la dernière étape : l'image d'exécution
    assert re.search(r"^COPY CHANGELOG\.md \./CHANGELOG\.md\s*$", finale, re.M)
    assert "WORKDIR /app" in finale
    # l'appli le cherche à côté du dossier app/ : /app/CHANGELOG.md dans l'image
    assert main.CHANGELOG == RACINE / "CHANGELOG.md"
    assert "CHANGELOG" not in (RACINE / ".dockerignore").read_text(encoding="utf-8")
