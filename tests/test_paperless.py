"""Client Paperless commun (socle 0.12.0) contre le faux Paperless de la sonde. Données inventées."""
from __future__ import annotations

import pytest

from app import maison, paperless
from tests.faux_paperless import FauxPaperless

URL = "http://paperless:8000"


class Horloge:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t

    def dormir(self, s):
        self.t += s


@pytest.fixture
def faux():
    f = FauxPaperless(delai_traitement=1)
    f.compte("jeton-julien", 2).compte("jeton-gazette", 3).compte("jeton-dime", 4)
    return f


def client(faux, jeton="jeton-gazette", **k):
    return paperless.Paperless(URL, jeton, transport=faux.transport, **k)


def file_(tmp_path, c, sources=None, h=None, **k):
    h = h or Horloge()
    sources = sources if sources is not None else {"s1": b"%PDF-1.4 numero 1", "s2": b"%PDF-1.4 numero 2"}
    return paperless.FileEnvois(c, chemin=tmp_path / "envois.json", lire_source=sources.get, horloge=h,
                                dormir=h.dormir, **k)


def test_pas_relie_sans_jeton(faux, tmp_path):
    c = paperless.Paperless(URL, "", transport=faux.transport)
    assert not c.regle
    f = file_(tmp_path, c)
    f.ajouter(cle="a", source="s1", titre="Gazette — A — 01/01/2027")
    assert f.tour() == {"ranges": 0, "erreurs": 0}
    assert faux.envois == 0


def test_essai_lit_la_version(faux):
    ok, detail = client(faux).essai()
    assert ok and "3.5.1" in detail and "API 10" in detail


def test_jeton_refuse(faux):
    with pytest.raises(paperless.ErreurPaperless) as e:
        paperless.Paperless(URL, "faux", transport=faux.transport).essai()
    assert e.value.code == 401


def test_etiquette_creee_sans_appariement_et_reprise(faux):
    c = client(faux)
    i = c.etiquette("Prénom NOM")
    assert faux.tags[i]["matching_algorithm"] == 0
    assert c.etiquette("prénom nom") == i                     # cache et nom exact, sans doublon
    assert len(faux.tags) == 1
    t = c.type_document("Journal maison")
    assert faux.types[t]["matching_algorithm"] == 0


def test_etiquette_pas_creee_en_lecture_seule(faux):
    c = client(faux, lecture_seule=True)
    assert c.etiquette("Nouvelle") is None
    assert not faux.tags


def test_envoi_retrouve_par_le_titre(faux, tmp_path):
    c = client(faux)
    vus = []
    f = file_(tmp_path, c, apres_range=vus.append)
    f.ajouter(cle="g1", source="s1", titre="Gazette — Prénom NOM — 12/12/2026", type_nom="Journal maison",
              etiquettes=["Prénom NOM"], date="2026-12-12")
    assert f.tour() == {"ranges": 1, "erreurs": 0}
    e = f.element("g1")
    assert e["etat"] == "range" and e["document_id"]
    d = faux.documents[e["document_id"]]
    assert d["owner"] == 3 and d["created"] == "2026-12-12"
    assert vus and vus[0]["cle"] == "g1"
    assert faux.envois == 1


def test_jamais_deux_fois(faux, tmp_path):
    c = client(faux)
    f = file_(tmp_path, c)
    f.ajouter(cle="g1", source="s1", titre="T1")
    f.tour()
    f.tour()
    assert f.ajouter(cle="g1", source="s1", titre="T1")["etat"] == "range"   # même clé : rien de nouveau
    f.tour()
    assert faux.envois == 1


def test_titre_deja_present_pas_d_envoi(faux, tmp_path):
    faux.ajouter_document("Gazette — X — 01/01/2027", proprietaire=3)
    f = file_(tmp_path, client(faux))
    f.ajouter(cle="x", source="s1", titre="Gazette — X — 01/01/2027")
    f.tour()
    assert f.element("x")["etat"] == "range" and faux.envois == 0


def test_titres_uniques_exiges(faux, tmp_path):
    f = file_(tmp_path, client(faux))
    f.ajouter(cle="a", source="s1", titre="Même titre")
    with pytest.raises(ValueError):
        f.ajouter(cle="b", source="s2", titre="Même titre")


def test_traitement_lent_pas_de_renvoi(faux, tmp_path):
    faux.delai_traitement = 10**6                            # Paperless n'a jamais fini
    h = Horloge()
    f = file_(tmp_path, client(faux), h=h)
    f.ajouter(cle="lent", source="s1", titre="Lent")
    f.tour()
    assert f.element("lent")["etat"] == "parti"
    for _ in range(40):                                      # 40 tours, des heures plus tard
        h.t += 120
        f.tour()
    assert faux.envois == 1                                  # jamais renvoyé
    assert f.element("lent")["etat"] == "a_verifier"
    faux.delai_traitement = 0
    faux.en_traitement[0]["_attente"] = 0
    f.reprendre("lent")
    f.tour()
    assert f.element("lent")["etat"] == "range" and faux.envois == 1


def test_panne_reseau_reessai_plus_tard(faux, tmp_path):
    h = Horloge()
    f = file_(tmp_path, client(faux), h=h)
    f.ajouter(cle="p", source="s1", titre="Panne")
    faux.panne = True
    assert f.tour()["erreurs"] == 1
    faux.panne = False
    assert f.tour() == {"ranges": 0, "erreurs": 0}           # trop tôt : 10 min d'attente
    h.t += paperless.REESSAI_S + 1
    assert f.tour()["ranges"] == 1


def test_source_absente_pas_d_envoi(faux, tmp_path):
    f = file_(tmp_path, client(faux), sources={})
    f.ajouter(cle="s", source="introuvable", titre="Sans source")
    assert f.tour()["erreurs"] == 1 and faux.envois == 0


def test_un_envoi_a_la_fois_dans_l_ordre(faux, tmp_path):
    f = file_(tmp_path, client(faux))
    f.ajouter(cle="1", source="s1", titre="Premier")
    f.ajouter(cle="2", source="s2", titre="Second")
    assert f.tour()["ranges"] == 2
    ids = [f.element(k)["document_id"] for k in ("1", "2")]
    assert ids[0] < ids[1]


def test_lecture_seule_rien_n_est_envoye(faux, tmp_path):
    f = file_(tmp_path, client(faux, lecture_seule=lambda: True))
    f.ajouter(cle="l", source="s1", titre="Lecture seule")
    assert f.tour() == {"ranges": 0, "erreurs": 0} and faux.envois == 0


def test_dime_lit_les_papiers_impots(faux):
    impots = faux.ajouter_tag("Impôts", proprietaire=2, voir=(4,))
    a = faux.ajouter_document("avis fictif", proprietaire=2, tags=(impots,), contenu="Avis d'impôt fictif")
    faux.ouvrir(a, 4)
    faux.ajouter_document("santé fictive", proprietaire=2)
    d = client(faux, "jeton-dime")
    i = d.etiquette("Impôts", creer=False)
    assert i == impots
    docs = d.documents(i)
    assert [x["id"] for x in docs] == [a]
    assert d.texte(a) == "Avis d'impôt fictif"
    assert d.telecharger(a).startswith(b"%PDF")
    g = client(faux, "jeton-gazette")
    assert g.etiquette("Impôts", creer=False) is None          # gazette ne voit pas l'étiquette
    with pytest.raises(paperless.ErreurPaperless):
        g.document(a)


def test_stockage_par_fonctions(faux):
    memoire = []
    f = paperless.FileEnvois(client(faux), charger=lambda: memoire, sauver=lambda l: (memoire.clear(), memoire.extend(l)),
                             lire_source={"s": b"%PDF-1.4 x"}.get, dormir=lambda s: None)
    f.ajouter(cle="k", source="s", titre="Coffre")
    f.tour()
    assert memoire[0]["etat"] == "range"


def test_resume_et_fiche(faux, tmp_path):
    c = client(faux)
    f = file_(tmp_path, c)
    f.ajouter(cle="r", source="s1", titre="Résumé")
    services = maison.Services("essai")
    paperless.declarer_service(services, c, f, lit="Rien.", ecrit="Les numéros approuvés.", reglage="APP_PAPERLESS_JETON")
    fiche = services.verifier("paperless")
    assert fiche["etat"] == "repond" and "1 envoi(s) en attente" in fiche["detail"]
    f.tour()
    assert f.resume()["compte"]["range"] == 1


def test_fiche_pas_reliee(faux):
    services = maison.Services("essai")
    paperless.declarer_service(services, paperless.Paperless("", ""), None, lit="Rien.", ecrit="Rien.",
                               reglage="APP_PAPERLESS_JETON")
    assert services.liste()["services"][0]["etat"] == "pas_relie"


# ---------------------------------------------------------------- 0.12.3 (repris de Dîme 1.6.0, revue du 28/11/2026)

def test_completer_avant_envoi_et_modifier(faux, tmp_path):
    """`completer` donne le type et les étiquettes du moment ; `modifier` pose type et étiquettes d'un document rangé
    sans retirer celles qui y sont déjà."""
    c = client(faux)
    f = file_(tmp_path, c, completer=lambda e: {"type_nom": "Facture", "etiquettes": ["Impôts"]})
    f.ajouter(cle="d1", source="s1", titre="Facture — essai — 01/12/2026", type_nom="", etiquettes=[], date="2026-12-01")
    assert f.tour() == {"ranges": 1, "erreurs": 0}
    d = faux.documents[f.element("d1")["document_id"]]
    assert d["document_type"] and d["tags"]
    garde = list(d["tags"])
    autre = c.etiquette("Revenus 2026")
    c.modifier(d["id"], None, [autre])
    assert set(faux.documents[d["id"]]["tags"]) == set(garde) | {autre}


def test_rappels_en_echec_journalises(faux, tmp_path, caplog):
    """Un rappel de l'appli (`apres_range`, `completer`) qui échoue ne bloque pas la file et laisse une ligne de journal."""
    def casse(_):
        raise RuntimeError("rappel cassé")
    c = client(faux)
    f = file_(tmp_path, c, apres_range=casse, completer=casse)
    f.ajouter(cle="d2", source="s2", titre="Gazette — essai — 02/12/2026", type_nom="Journal maison", etiquettes=[],
              date="2026-12-02")
    with caplog.at_level("WARNING", logger="maison.paperless"):
        assert f.tour() == {"ranges": 1, "erreurs": 0}
    textes = " ".join(r.getMessage() for r in caplog.records)
    assert "complément avant envoi en échec" in textes and "rappel après rangement en échec" in textes


def test_disparus_verifies_puis_remis(faux, tmp_path):
    """0.12.4 : un document rangé puis supprimé dans Paperless (corbeille vidée) est vu « disparu » sur demande, et
    repart seulement si on le remet ; jamais de renvoi automatique."""
    c = client(faux)
    f = file_(tmp_path, c)
    f.ajouter(cle="a", source="s1", titre="Numéro A")
    f.ajouter(cle="b", source="s2", titre="Numéro B")
    f.tour()
    ida = f.element("a")["document_id"]
    assert f.verifier_ranges() == {"verifies": 2, "disparus": 0, "erreurs": 0}
    del faux.documents[ida]                                   # supprimé dans Paperless
    assert f.verifier_ranges() == {"verifies": 2, "disparus": 1, "erreurs": 0}
    assert [e["cle"] for e in f.disparus()] == ["a"] and f.resume()["disparus"] == 1
    assert f.derniere_verification
    envois = faux.envois
    f.tour()                                                  # rien ne repart tout seul
    assert faux.envois == envois
    assert f.remettre("b") is None                            # pas disparu : refusé
    assert f.remettre("a")["etat"] == "attente"
    f.tour()
    assert faux.envois == envois + 1
    e = f.element("a")
    assert e["etat"] == "range" and e["document_id"] != ida and not e["disparu"]
    assert f.verifier_ranges()["disparus"] == 0


def test_disparu_restaure_pas_de_double(faux, tmp_path):
    """Remis alors que le document est revenu (restauré de la corbeille) : retrouvé par son titre, rien envoyé."""
    c = client(faux)
    f = file_(tmp_path, c)
    f.ajouter(cle="a", source="s1", titre="Numéro A")
    f.tour()
    ida = f.element("a")["document_id"]
    gardé = faux.documents.pop(ida)
    f.verifier_ranges()
    faux.documents[ida] = gardé
    f.remettre("a")
    envois = faux.envois
    f.tour()
    assert faux.envois == envois and f.element("a")["document_id"] == ida


def test_verification_en_panne_ne_marque_rien(faux, tmp_path):
    c = client(faux)
    f = file_(tmp_path, c)
    f.ajouter(cle="a", source="s1", titre="Numéro A")
    f.tour()
    vrai = faux.transport

    def panne(methode, url, *a, **k):
        if methode == "GET" and "/api/documents/" in url and "fields=id" in url and "title" not in url:
            raise OSError("réseau coupé")
        return vrai(methode, url, *a, **k)
    c.transport = panne
    assert f.verifier_ranges() == {"verifies": 0, "disparus": 0, "erreurs": 1}
    assert not f.disparus()


# ---------------------------------------------------------------- socle 0.14.1 : titres bornés
def test_borner_titre_court_inchange():
    t = "Gazette — Prénom NOM — 12/12/2026"
    assert paperless.borner_titre(t) == t
    assert paperless.borner_titre("  deux  espaces  ") == "  deux  espaces  "    # court : jamais retouché


def test_borner_titre_garde_le_suffixe_unique():
    t = "Facture " + "ouvrant droit à un crédit d'impôt " * 6 + "2026 — Dîme ab12cd"
    b = paperless.borner_titre(t)
    assert len(b.encode("utf-8")) <= paperless.TITRE_MAX_OCTETS
    assert b.endswith("… — Dîme ab12cd") and b.startswith("Facture ouvrant")
    assert paperless.borner_titre(b) == b                                      # deux fois : rien ne change


def test_borner_titre_sans_tiret_et_accents():
    b = paperless.borner_titre("é" * 200)
    assert len(b.encode("utf-8")) <= paperless.TITRE_MAX_OCTETS and b.endswith("…")
    b.encode("utf-8").decode("utf-8")                                          # aucun caractère coupé
    b2 = paperless.borner_titre("x — " + "y" * 300)                           # suffixe trop long pour être gardé
    assert len(b2.encode("utf-8")) <= paperless.TITRE_MAX_OCTETS


def test_file_borne_le_titre_envoye(faux, tmp_path):
    long = "Honoraires de l'agence (gestion, relocation, état des lieux, " * 3 + "2026 — Dîme ab12cd"
    f = file_(tmp_path, client(faux))
    e = f.ajouter(cle="p1", source="s1", titre=long)
    assert len(e["titre"].encode("utf-8")) <= paperless.TITRE_MAX_OCTETS and e["titre"].endswith("— Dîme ab12cd")
    assert f.tour() == {"ranges": 1, "erreurs": 0}
    d = faux.documents[f.element("p1")["document_id"]]
    assert d["title"] == e["titre"]                                            # Paperless reçoit le titre borné
    assert f.ajouter(cle="p1", source="s1", titre=long)["etat"] == "range"     # même clé : rien de nouveau


# ---------------------------------------------------------------- socle 0.16.0 (revue d'Ultron du 19/12/2026)

def test_message_erreur_aplatit_tout_le_json():
    assert paperless.message_erreur(b'{"document": ["Type de fichier non pris en charge."]}') == \
        "document : Type de fichier non pris en charge."
    assert paperless.message_erreur(b'{"detail": "Interdit."}') == "Interdit."
    assert paperless.message_erreur(b'{"tags": {"0": ["Invalid pk \\"32\\" - object does not exist."]}}').startswith("0 : Invalid pk")
    assert paperless.message_erreur(b"pas du json") == "pas du json"


def test_nom_ascii_et_type_reel():
    assert paperless.nom_ascii('Facture "plomberie"\nété 2026.PDF') == "Facture-plomberie-ete-2026.pdf"
    assert paperless.nom_ascii("") == "document.pdf"
    assert paperless.type_mime(b"%PDF-1.7") == "application/pdf"
    assert paperless.type_mime(b"\x89PNG\r\n\x1a\n") == "image/png"
    assert paperless.type_mime(b"PK\x03\x04 zip") == "application/octet-stream"
    assert not paperless.accepte_par_paperless(b"PK\x03\x04 un docx")


def test_fichier_refuse_par_paperless_abandonne_sans_boucle(faux, tmp_path):
    c = client(faux)
    f = file_(tmp_path, c, sources={"z": b"PK\x03\x04 un zip"})
    f.ajouter(cle="z", source="z", titre="Dossier — Bien — 01/01/2027", nom_fichier="dossier.zip")
    f.tour()
    e = f.element("z")
    assert e["etat"] == "abandon" and e["refuse"] and "PDF" in e["erreur"]
    assert faux.envois == 0
    f.tour()
    assert faux.envois == 0                                         # jamais réessayé


def test_delai_depasse_apres_envoi_ne_renvoie_pas(faux, tmp_path):
    c = client(faux)
    h = Horloge()
    f = file_(tmp_path, c, h=h)
    f.ajouter(cle="a", source="s1", titre="Gazette — A — 01/01/2027")
    faux.delai_depasse = True
    f.tour()
    e = f.element("a")
    assert e["etat"] == "parti" and "inconnue" in e["erreur"] and faux.envois == 1
    h.t += 61
    f.tour()                                                        # cherché, retrouvé, jamais renvoyé
    assert f.element("a")["etat"] == "range" and faux.envois == 1


def test_meme_fichier_deja_dans_paperless_relie_par_empreinte(faux, tmp_path):
    deja = faux.ajouter_document("Un autre titre", proprietaire=3, octets=b"%PDF-1.4 numero 1")
    c = client(faux)
    f = file_(tmp_path, c)
    f.ajouter(cle="a", source="s1", titre="Gazette — A — 01/01/2027")
    f.tour()
    e = f.element("a")
    assert e["etat"] == "range" and e["document_id"] == deja and faux.envois == 0
    assert e["md5"] == paperless.md5(b"%PDF-1.4 numero 1")
    assert c.empreinte_originale(deja) == e["md5"]


def test_a_verifier_cherche_encore_chaque_heure(faux, tmp_path):
    c = client(faux)
    h = Horloge()
    f = file_(tmp_path, c, h=h)
    f.ajouter(cle="a", source="s1", titre="Gazette — A — 01/01/2027")
    f._modifier("a", etat="a_verifier", md5=paperless.md5(b"%PDF-1.4 numero 1"), prochain_essai=0)
    f.tour()
    assert f.element("a")["etat"] == "a_verifier"                   # pas encore là, rien renvoyé
    faux.ajouter_document("Titre changé par un workflow", proprietaire=3, octets=b"%PDF-1.4 numero 1")
    h.t += 1800
    f.tour()
    assert f.element("a")["etat"] == "a_verifier"                   # moins d'une heure : pas encore recherché
    h.t += 1801
    f.tour()
    assert f.element("a")["etat"] == "range" and faux.envois == 0


def test_droits_manquants(faux):
    faux.droits_comptes[4] = ["view_document", "add_document", "view_tag"]
    c = client(faux, jeton="jeton-dime")
    assert c.droits_manquants(["view_document", "change_document", "view_tag"]) == ["change_document"]
    assert client(faux).droits_manquants(["change_document"]) == []


# ---------------------------------------------------------------- 0.17.5 : empreinte MD5 ou SHA-256 (Paperless 3.x)

PDF = b"%PDF-1.4 numero 1"


def test_meme_empreinte_md5_et_sha256():
    assert paperless.meme_empreinte(PDF, paperless.md5(PDF))
    assert paperless.meme_empreinte(PDF, paperless.sha256(PDF))
    assert paperless.meme_empreinte(PDF, paperless.sha256(PDF).upper())          # casse indifférente
    assert not paperless.meme_empreinte(PDF + b"x", paperless.md5(PDF))
    assert not paperless.meme_empreinte(PDF + b"x", paperless.sha256(PDF))


def test_meme_empreinte_avec_prefixe():
    for pre in ("md5:", "MD5 : ", "md5="):
        assert paperless.meme_empreinte(PDF, pre + paperless.md5(PDF))
    for pre in ("sha256:", "sha-256: ", "SHA256="):
        assert paperless.meme_empreinte(PDF, pre + paperless.sha256(PDF))
    assert not paperless.meme_empreinte(PDF, "sha256:" + paperless.md5(PDF))     # le préfixe contredit la longueur
    assert not paperless.meme_empreinte(PDF, "md5:" + paperless.sha256(PDF))


@pytest.mark.parametrize("valeur", [None, "", "  ", "abc", paperless.md5(PDF)[:-1], paperless.sha256(PDF)[:40],
                                    paperless.sha256(PDF) + "0", "sha1:" + paperless.md5(PDF), "z" * 32, "g" * 64,
                                    "sha512:" + paperless.sha256(PDF)])
def test_meme_empreinte_jamais_egale_sur_une_forme_inconnue(valeur):
    assert not paperless.meme_empreinte(PDF, valeur)
    assert paperless.empreinte_comme(PDF, valeur) is None


def test_empreinte_comme_suit_la_forme_de_paperless():
    assert paperless.empreinte_comme(PDF, paperless.md5(b"autre")) == paperless.md5(PDF)
    assert paperless.empreinte_comme(PDF, "sha256:" + paperless.sha256(b"autre")) == paperless.sha256(PDF)


@pytest.mark.parametrize("forme", ["md5", "sha256", "md5:", "sha256:"])
def test_paperless_3_empreinte_rangee_par_toutes_les_formes(tmp_path, forme):
    faux = FauxPaperless(delai_traitement=1, empreinte=forme)
    faux.compte("jeton-gazette", 3)
    deja = faux.ajouter_document("Un autre titre", proprietaire=3, octets=PDF)
    c = client(faux)
    f = file_(tmp_path, c)
    f.ajouter(cle="a", source="s1", titre="Gazette — A — 01/01/2027")
    f.tour()
    e = f.element("a")
    nue = paperless.sha256(PDF) if forme.startswith("sha256") else paperless.md5(PDF)
    if ":" not in forme:                                    # le filtre prend ce que Paperless garde, sans préfixe ici
        assert e["etat"] == "range" and e["document_id"] == deja and faux.envois == 0
    assert e["md5"] == paperless.md5(PDF) and e["sha256"] == paperless.sha256(PDF)
    assert paperless.meme_empreinte(PDF, c.empreinte_originale(deja))
    assert paperless.empreinte_comme(PDF, c.empreinte_originale(deja)) == nue


def test_chercher_octets_essaie_la_forme_vue_en_premier(faux):
    faux.empreinte = "sha256"
    deja = faux.ajouter_document("X", proprietaire=3, octets=PDF)
    c = client(faux)
    assert c.chercher_octets(PDF) == deja                   # MD5 puis SHA-256 au premier appel
    c.empreinte_originale(deja)
    appels = []
    transport = c.chercher_empreinte
    c.chercher_empreinte = lambda v: (appels.append(len(v)), transport(v))[1]
    assert c.chercher_octets(PDF) == deja and appels == [64]  # la forme vue (64) d'abord, une seule requête
    assert c.chercher_octets(b"inconnu") is None


def test_ancien_enregistrement_avec_md5_seul_retrouve_par_empreinte(faux, tmp_path):
    deja = faux.ajouter_document("Titre changé", proprietaire=3, octets=PDF)
    f = file_(tmp_path, client(faux))
    f.ajouter(cle="a", source="s1", titre="Gazette — A — 01/01/2027")
    f._modifier("a", etat="a_verifier", md5=paperless.md5(PDF), prochain_essai=0)
    f.tour()
    assert f.element("a")["etat"] == "range" and f.element("a")["document_id"] == deja and faux.envois == 0


# ---------------------------------------------------------------- 0.17.6 : empreinte gardée avec un préfixe

@pytest.mark.parametrize("forme", ["md5", "sha256", "md5:", "sha256:"])
def test_chercher_octets_trouve_les_quatre_formes_sans_rien_vu(forme):
    faux = FauxPaperless(delai_traitement=1, empreinte=forme)
    faux.compte("jeton-gazette", 3)
    deja = faux.ajouter_document("X", proprietaire=3, octets=PDF)
    c = client(faux)
    assert c.chercher_octets(PDF) == deja                   # nue d'abord, préfixée ensuite
    assert c.chercher_octets(b"inconnu") is None


@pytest.mark.parametrize("forme", ["md5", "sha256", "md5:", "sha256:"])
def test_chercher_octets_reprend_le_prefixe_vu(forme):
    faux = FauxPaperless(delai_traitement=1, empreinte=forme)
    faux.compte("jeton-gazette", 3)
    deja = faux.ajouter_document("X", proprietaire=3, octets=PDF)
    c = client(faux)
    c.empreinte_originale(deja)
    demandes = []
    transport = c.chercher_empreinte
    c.chercher_empreinte = lambda v: (demandes.append(v), transport(v))[1]
    assert c.chercher_octets(PDF) == deja
    assert len(demandes) == 1                               # forme et préfixe vus : une seule requête
    assert (":" in demandes[0]) == forme.endswith(":")
