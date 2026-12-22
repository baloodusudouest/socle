# Journal des versions

## 0.19.0 — 22 décembre 2026 (parcours en frise)
- **Nouveau composant commun** `FriseEtapes.svelte`, avec `frise.ts` : des étapes déjà calculées (six statuts dits en mots, la confiance d'une date en petit texte neutre, « date non publiée », confirmation à la main ou retirée), la frise à gauche et le panneau de l'étape ouverte à droite, et une forme de consultation pour iPhone (étape en cours et suivante, sans aucun geste).
- `tools/diffuser_maison.py --composants` : signe et copie les deux fichiers (nouvelle marque `// empreinte:` pour le `.ts`).
- Démonstration dans « Composants » ; `docs/format.md` § 14 (et ligne « Signature » : la frise n'est plus propre à Bastide) ; `docs/lecons.md` § 32.
- À recopier dans Dîme et Bastide : `--composants`. Jamais essayé sur la vraie installation (ni vrai iPhone ou Safari, ni lecteur d'écran réel).

## 0.18.1 — 22 décembre 2026 (copies de nuit de deux bases de même nom)
- **Copie de nuit** : `copier_bases` nommait la copie d'après le nom de la base sans son extension ; `journal.db` (Journal du socle) et une base propre `journal.sqlite` (Racines) donnaient la même copie et la nuit était refusée. Une base d'extension autre que `.db` qui partage son nom avec une autre garde désormais l'extension dans le nom de sa copie (`journal-sqlite-derniere.db`) ; les noms des copies déjà en place ne changent pas. Vu par DUM-E dans Racines 0.12.0. À recopier : `maison.py`. Jamais essayé sur la vraie installation.

## 0.18.0 — 22 décembre 2026 (fiche « En attente », annuler qui efface, heures de copie réservées)
- **Fiches Connexion** : nouvel état `attente` (voyant gris, « En attente », jamais rouge, une phrase dit quoi) pour une fiche que l'autre appli vient lire ou qui attend une donnée d'une autre. `Services.ajouter(…, attente=phrase ou fonction)`. Contrat 3 inchangé : un Anneau pas à jour le montre « Relié », en gris, avec la phrase.
- **Journal** : `ecrire(…, maintenir=True)` quand annuler la ligne efface une donnée ; « Annuler » (et « Annuler les N lignes » d'un geste qui en contient une) devient alors un appui maintenu. La colonne est ajoutée aux bases existantes au démarrage.
- **BoutonMaintenu** : un appui maintenu commencé juste après un clic court ne repasse plus en « Valider » une fois confirmé (le geste pouvait être confirmé deux fois).
- **Copie de nuit** : `HEURES_COPIE` réserve une heure à chaque appli, de 00:50 à 02:55 (grille dans `docs/format.md` § 8) ; les heures existantes ne bougent pas. `maison.heure_copie` calcule un repli pour une appli inconnue (avant : erreur au démarrage).
- À recopier dans les applis : `maison.py`, `services/`, `journal.py`, `Journal.svelte`, `BoutonMaintenu.svelte`. Jamais essayé sur la vraie installation.

## 0.17.9 — 21 décembre 2026 (règle commune des boutons à bascule)
- **Remarque du propriétaire** (21/12/2026, pour toutes les applis) : un bouton qu'on active et désactive doit se lire d'un coup d'œil. **Choisi** (`aria-pressed="true"`) : fond plein de la couleur de l'appli (`--app`), texte et icône sombres (`--app-contraste`), pourtour de la même couleur. **Pas choisi** (`aria-pressed="false"`) : fond sombre (transparent), pourtour `--app`, texte et icône `--app-texte` (4,5:1 sur la carte). Survol et focus visibles dans les deux états ; un bouton sans `aria-pressed` ne change pas.
- `Button` (`lib/components/ui/button/button.svelte`) porte la règle. Sortie explicite pour une appli qui garde son propre style de sélection : `data-selection="propre"` sur le bouton (les classes du socle ne s'appliquent alors pas ; les règles de l'appli, même en `@layer components`, restent seules). Sans cette sortie, la règle du socle l'emporte sur les utilitaires `aria-pressed:` écrits dans l'appli (sélecteur plus précis) : les retirer.
- `docs/format.md` § 12 : ligne « Boutons à bascule ». Planche des composants : tuile « Boutons à bascule » (choisi, pas choisi, style propre).
- Test d'écran PC et iPhone : couleurs calculées des deux états, contraste ≥ 4,5:1, inversion au clic, survol et focus, `data-selection="propre"` gardé, bouton sans `aria-pressed` inchangé.
- À recopier dans les applis : `button.svelte`. Jamais essayé sur la vraie installation (rendu sur un vrai iPhone ou Safari, applis réelles).

## 0.17.8 — 21 décembre 2026 (annulation du Journal hors de la boucle)
- **Journal** (`app/journal.py`) : `POST /api/journal/{id}/annuler` était en `async def` et appelait `annuler()` (donc l'annuleur de l'appli : verrous, écritures chez des services distants) directement dans la boucle ; pendant une annulation, toute l'appli se figeait (`/health`, `/ha/…`, l'écran). L'annulation tourne maintenant dans un fil (`run_in_threadpool`) ; lecture du corps facultatif `{le, phrase}`, 404, 409 et compatibilité sans corps inchangés. Les autres routes de `journal.py` (`GET /api/journal`, `POST /api/journal/geste/{geste}/annuler`) sont en `def` (déjà dans un fil) ; dans `maison.py`, aucune route `async` n'appelle de code bloquant de l'appli (`verifier_async` utilise `to_thread`, `ATraiter.lire` passe par `run_in_threadpool`, `Services.liste` ne lit que la mémoire).
- Test : un annuleur qui dort 2 s n'empêche pas `/health` de répondre pendant ce temps (httpx `AsyncClient` + `ASGITransport`). `journal.py` re-signé (version 0.17.8), à rediffuser : `python tools/diffuser_maison.py --journal <appli>`. Jamais essayé sur la vraie installation.

## 0.17.7 — 21 décembre 2026 (bouton en attente qui dit pourquoi)
- **Bouton en attente qui dit pourquoi** : `Button` reçoit `pourquoi` ; en `attente`, un clic affiche la phrase sous le bouton (role="status") au lieu d'être avalé en silence ; elle s'efface quand le bouton est prêt (repris de l'Anneau 0.26.0). Jamais essayé sur la vraie installation.

## 0.17.6 — 21 décembre 2026 (annulation de la ligne vue, geste coupé en lecture seule, empreinte préfixée)
- **Journal** (`app/journal.py`, `Journal.svelte`) : `POST /api/journal/{id}/annuler` accepte un corps facultatif `{"le", "phrase"}` (la date et la phrase de la ligne telles que l'écran les montrait) ; si la ligne de ce numéro n'est plus celle-là (`journal.db` restauré en arrière, onglet resté ouvert), refus 409 « Cette ligne a changé, recharge le Journal. », rien n'est touché. Sans corps, l'appel reste accepté (applis pas encore rediffusées). L'écran envoie les deux champs.
- **Fiche Connexion** (`FicheService.svelte`) : en lecture seule, plus de bouton plein grisé (interdit par la charte) : une phrase « Lecture seule : ce geste est coupé. ». Le blocage pendant un envoi reste.
- **Paperless** (`chercher_octets`) : si Paperless garde l'empreinte préfixée (`sha256:…`), la recherche nue ne trouvait rien et un doublon partait. `empreinte_originale` retient maintenant aussi la présence du préfixe ; `chercher_octets` cherche avec le même préfixe, ou, sans rien vu, nu puis préfixé. `tests/faux_paperless.py` filtrait déjà sur la valeur gardée telle quelle : inchangé.
- Tests : 3 pour le journal, 8 pour les quatre formes d'empreinte, 1 pour la fiche, 1 attente ajoutée à l'écran du Journal. `journal.py` et `paperless.py` re-signés (version 0.17.6). Jamais essayé sur la vraie installation (ni une base de journal restaurée, ni un Paperless 3.x préfixé réel).

## 0.17.5 — 21 décembre 2026 (empreinte Paperless MD5 ou SHA-256, rail à 9 entrées sur iPhone)
- **Empreinte Paperless** (`app/paperless.py`) : sur Paperless 3.x l'empreinte de l'original peut être un SHA-256 (64 caractères), éventuellement préfixée `md5:` / `sha256:`. Nouveaux `meme_empreinte(octets, valeur_paperless)` (algorithme lu sur la longueur après retrait du préfixe ; jamais égal sur une forme inconnue, un préfixe qui contredit la longueur ou des caractères non hexadécimaux), `empreinte_comme(octets, valeur)`, `forme_empreinte`, `sha256`. `Paperless.chercher_octets` cherche par la forme que Paperless garde (celle déjà vue d'abord, puis l'autre) ; `FileEnvois` enregistre `md5` (compatibilité des anciens enregistrements) et `sha256`, et `_deja_la` cherche par les deux. `empreinte_originale` rend la valeur telle que Paperless la garde : comparer avec `meme_empreinte`, jamais avec `==`. Faux Paperless : `FauxPaperless(empreinte="md5" | "sha256" | "md5:" | "sha256:")`. Non géré : un Paperless qui garde l'empreinte préfixée ne trouve pas un fichier par le filtre `checksum__iexact` sur l'empreinte nue (un doublon peut alors partir).
- **Rail** (`Rail.svelte`) : sur iPhone les entrées se partagent la largeur (`min-w-0 justify-center px-0 max-md:flex-1`), pour que 9 entrées tiennent sur 360 px (resserrement repris de Bastide) ; `md:justify-start` : PC inchangé. Test d'écran à 9 entrées (iPhone et 360 px).
- Commentaire de `app/main.py` sans prénom. `paperless.py`, `maison.py` et `journal.py` re-signés (version 0.17.5). Jamais essayé sur la vraie installation (ni un Paperless 3.x réel en SHA-256, ni un vrai iPhone).

## 0.17.4 — 21 décembre 2026 (fichiers communs sans prénom)
- `app/journal.py` et `Repliable.svelte` : plus de prénom dans les commentaires (ils sont recopiés dans des dépôts publics). Aucun changement de comportement.

## 0.17.3 — 20 décembre 2026 (un lien n'a pas de pourtour)
- `Button variant="link"` : `border-transparent`. Le pourtour couleur de l'appli de tous les boutons (§ 12) entourait aussi les liens, au ras du texte qui en débordait (« Toutes les soirées » de Douze points, vu par Julien le 20/12/2026). Un lien reste un lien ; un retour bien visible prend un bouton à contour (`variant="outline"`, hauteur commune) avec une flèche.
- Jamais essayé sur la vraie installation.

## 0.17.2 — 20 décembre 2026 (leçons des lots Douze points et Registre)
- **Contrôle des boutons** (`tools/controle_boutons.py`) : seul `lib/components/ui/button/` est permis (plus tout `ui/`, où un `<button>` nu passait inaperçu, trouvé par Ultron dans Douze points) ; une exception propre à une appli (vue plein écran d'invités, télé…) se déclare dans `tools/boutons_nus_permis.txt`, une ligne « chemin  # raison », une ligne sans raison est refusée.
- **Copie de nuit** (`maison.planifier_copie`) : le Journal commun `journal.db`, à côté de la base de l'appli, part aussi dans la copie, sans que l'appli l'ajoute (trouvé par Ultron dans Registre : depuis le Journal commun, l'historique n'était plus copié la nuit) ; une appli sans Journal n'est pas touchée.
- 2 tests. Jamais essayé sur la vraie installation.

## 0.17.1 — 20 décembre 2026 (contrat 3 complété : source importée, réglages du lien)
- **Source importée** (`format.md` § 9) : `Services.ajouter(..., genre="source", contenu=…, importe_le=…)` ; état « importe » ou « vide », jamais d'essai (un `essai` est refusé, « Vérifier » ne lance rien) ; `contenu` nettoyé comme un détail. Fiche commune : voyant plein si importé, lignes « Contenu » et « Importé », pas de bouton « Vérifier ».
- **Réglages du lien** : `Services.ajouter(..., reglages_lien=[(clé, nom affiché)])` ; la fiche publie `reglages: [{cle, nom}]`, **jamais les valeurs**. L'écran qui les modifie viendra avec chaque appli (pilote : Projectionniste).
- Contrat 3 inchangé (champs ajoutés `contenu`, `importe_le`, `reglages`) : un Anneau d'avant la 0.25.0 les ignore ; l'Anneau 0.25.0 lit l'ancienne et la nouvelle forme. 2 tests ajoutés. Jamais essayé sur la vraie installation.

## 0.17.0 — 20 décembre 2026 (charte commune 0.17.0, lot 0 : secrets, journal commun, /health juste, changelog, dossier de données, boutons, rail, dates)
- **Charte commune 0.17.0** (`docs/format.md` réécrit après la revue des écrans de toutes les applis du 20/12/2026, l'épreuve d'Ultron et le Conseil ; décision dans le coffre « 2026-12-20 — Charte commune 0-17-0 »). Lot 0 : ce socle, avant toute appli ; pilote : Projectionniste.
- **Interface** : `lib/dates.ts` (`dateCourte` « 20 déc. 2026 », `dateHeure`, `ilYA` < 24 h, `nuits`, construites à la main, date impossible refusée) ; bouton du socle à familles `valider` (vert, coche, plein), `relancer` (orange), `supprimer` (rouge), pourtour `--app`, état `attente` (pourtour seul, jamais plein grisé), hauteur commune ; `BoutonMaintenu` (PC : appui 1,5 s, sortie du bouton = annulé, clavier maintenu sans répétition ; tactile, lecteur d'écran, animations réduites : « Supprimer » puis « Valider » 5 s, qui ignore toute activation 600 ms) ; `BoutonLong` (pilule qui se remplit, vraie progression ou barre qui défile, « Fait », échec avec « Relancer ») ; `IconesLigne` (3 icônes + ⋯, corbeille dernière, dépliement après 400 ms de survol ou au focus, sans déplacer les voisines, une icône + ⋯ sous 400 px) ; `Repliable` (titre, nombre, actions toujours ; flèche au-delà de 5 au montage, prop `pret`) ; `Rail` (icône, nom, contexte, liens de bas de rail, version → `Changelog` modal au Markdown rendu sans `{@html}`), bascule à 900 px ; ouverture sur `ECRAN_PRINCIPAL` (`lib/config.js`) pour une adresse vide seulement, adresse inconnue réécrite ; page À traiter ; `Journal` (pages, filtre d'origine, Annuler, Annuler le geste, Détail replié) ; Réglages par blocs, secret « Réglé (…abcd) » + « Remplacer » masqué, « Voir les sauvegardes », lignes d'état (`/api/etat`) ; écran Connexion commun (`Services`, `FicheService`) passé aux boutons et tailles du socle, re-signé ; `--app-texte` et `--app-contraste` ; plus aucun surtitre ; `tools/controle_boutons.py` (aucun `<button>` ni bouton déguisé hors des composants communs, aucune taille au jugé) dans la CI.
- **S1, secrets jamais renvoyés (§ 3.9)** : `maison.Reglages(..., secrets=(…))` ; `GET /api/reglages` rend `{"regle", "fin"}` pour un secret (jamais la valeur ; aucune fin en dessous de 8 caractères) ; `PUT` : vide ou absent = aucun changement, `null` = effacer, un masque (« •••• », « …abcd ») = 400 `{"detail", "champ"}` ; toute valeur refusée donne aussi son `champ`. Masques refusés : « •••• », « …abcd », « ...abcd », « ●●●● » (même après un espace de largeur nulle), la fin actuelle précédée d'un de ces signes, booléens et nombres. `Reglages.publics()`, `changer_avec_avant()` et `changer_si()` (vérification et écriture sous le même verrou) ; sauvegarde et restauration n'utilisent plus que `publics()`. Réglage de démonstration `webhook_demo`. Hors sauvegarde, hors journal, hors lectures de l'Anneau.
- **S2, journal commun `app/journal.py` (§ 11)** : SQLite `journal.db`, `Journal.ecrire`, `geste()`, `lister()` (pages de 50, filtre d'origine), `annuler()` et `annuler_geste()` (« seulement si inchangé », `PlusAnnulable`), `conserver()` (400 jours, purge de nuit sous la tâche « purge-du-journal »), `migrer()`. Routes `GET /api/journal`, `POST /api/journal/{id}/annuler`, `POST /api/journal/geste/{geste}/annuler`. Branché sur Réglages et Restaurer. Revue d'Ultron : une erreur d'annuleur donne 502 (`AnnulationEchouee`), dans un geste elle est rangée dans `refusees` avec les lignes non annulables et ce qui a été défait est toujours marqué ; la lecture seule n'est plus refusée d'office (chaque annuleur décide) ; `migrer` exige une clé, ne recopie aucun champ secret et ses lignes ne sont jamais purgées ; page et numéro bornés (400/404) ; `monter` refuse une route fourre-tout déjà montée ; base illisible : l'appli démarre sans journal (routes 503). Diffusé et signé (`tools/diffuser_maison.py --journal`).
- **S3, /health juste (§ 4)** : `VERSION_SOCLE` écrite par `tools/diffuser_maison.py` dans `maison.py`, `paperless.py` et `journal.py` avant la signature ; la tâche « copie-des-bases » part de la dernière réussite écrite dans `copie.json` (`Taches.amorcer`) et ne dit plus « jamais » après un redémarrage (une réussite future est ignorée). `/health` gagne `fichiers_communs` : version du socle et `retouche` (empreinte non conforme) de maison.py, journal.py et paperless.py.
- **S4, changelog** : `GET /api/changelog` (`maison.lire_changelog`, 10 versions, Markdown brut) ; le Dockerfile copie `CHANGELOG.md` dans `/app`.
- **S5, dossier de données** : la route `POST /api/essai-ecriture` (fichier témoin) est retirée ; essai d'écriture au démarrage puis toutes les heures (tâche « ecriture-du-dossier »), état dans `GET /api/etat`, refus = tuile « À traiter » `donnees` et tour de la tâche en erreur (le démarrage continue) ; un fichier d'essai qui ne s'efface pas n'est pas un refus. Date de restauration validée (`2026-13-45` : 400). Masquage des secrets dans les textes : `'cle': 'valeur'`, `webhook`, `/webhook/<…>`.
- `maison.py` : en-tête et `VERSION_SOCLE` à jour (`CONTRAT` inchangé : 3). tests ajoutés côté serveur (voir pytest : 345 hors test d'écran). **Jamais essayé sur la vraie installation** (ni le journal sur une vraie base d'appli, ni la purge de nuit, ni un dossier de données réellement refusé, ni l'image Docker avec `CHANGELOG.md`).

## 0.16.1 — 20 décembre 2026 (Repliable : retours de l'audit des listes)
- `Repliable.svelte` : état de départ lu par `untrack` (plus les 4 avertissements `state_referenced_locally` vus dans toutes les applis) ; `w-full max-w-full` : un titre long ne fait plus déborder une page en grille sur iPhone (constaté dans Comptoir, contourné là par `min-w-0`).
- À recopier dans les applis à leur prochaine version (même rendu). **Jamais essayé sur la vraie installation.**

## 0.16.0 — 19 décembre 2026 (client Paperless : premier lot du chantier « papiers dans Paperless seulement »)
- **Constaté le 19/12/2026 sur la vraie installation** : le compte `dime` n'avait pas « Documents : Modifier » ; les compléments d'étiquettes échouaient et l'appli n'affichait que « 3 en erreur » (le message de Paperless était perdu). Revue d'Ultron et Conseil du même soir (dossier et conseil `papiers-dans-paperless-*.md` du projet Claude).
- **`app/paperless.py` (signé, `VERSION` 0.16.0)** :
  - `message_erreur` : tout le JSON d'erreur aplati (200 caractères), plus seulement `detail` ; `ErreurPaperless.message`.
  - Envoi : délai de 120 s (`DELAI_ENVOI_S`) ; nom de fichier ASCII (`nom_ascii`) ; type réel (`type_mime`) au lieu de `application/pdf` figé.
  - Empreinte MD5 de la source gardée sur l'élément (`md5`) ; avant l'envoi et dans toute recherche, `chercher_empreinte` (`checksum__iexact`) : un fichier déjà dans Paperless est relié, jamais renvoyé.
  - Délai dépassé ou coupure pendant l'envoi : l'élément passe « parti » (issue inconnue) et n'est plus que recherché ; seule une connexion refusée ou un nom introuvable est réessayé.
  - Refus définitif : un fichier qui n'est ni PDF ni image (`accepte_par_paperless`) n'est pas envoyé, et un 4xx de Paperless (hors 401, 403, 408, 429) passe « abandon » avec `refuse` et le message ; plus de boucle toutes les 10 min.
  - « À vérifier » encore cherché (titre puis empreinte) une fois par heure (`RECHERCHE_A_VERIFIER_S`), jamais renvoyé.
  - `empreinte_originale(n°)` (`/metadata/`), `droits()` et `droits_manquants(attendus)` (`/api/ui_settings/`).
- `tests/faux_paperless.py` : refus des types non pris en charge (400 `{"document": […]}`), `checksum__iexact`, `/metadata/`, `/api/ui_settings/`, délai dépassé simulé. 7 tests nouveaux dans `tests/test_paperless.py`.
- À recopier par `tools/diffuser_maison.py --paperless` dans Dîme (1.24.0), Bastide et Gazette. **Jamais essayé sur la vraie installation** (en particulier `checksum__iexact`, `/metadata/` et `/api/ui_settings/` avec les comptes `dime` et `bastide`).

## 0.15.0 — 19 décembre 2026 (listes repliables)
- **Demande de Julien du 19/12/2026** : « à chaque fois qu'il y a une liste, la mettre dans un menu qu'on peut réduire pour éviter d'avoir trop à scroller » (constat : Dîme › Documents › « Depuis Paperless », 46 lignes). Choix : repliée au-delà de 5 éléments, aucune mémoire de l'état, toutes les applis maison.
- **`lib/components/Repliable.svelte`** : `<details>`/`<summary>` ; en-tête de 44 px au moins (titre, `sousTitre`, nombre, flèche) ; `seuil` (5), `ouvert` (forcer) ; `actions` (boutons d'en-tête qui ne replient pas). État de départ calculé une fois, pas de `localStorage`.
- Démonstration dans Composants ; `format.md` § 1, ligne « Listes ». Test d'écran `test_composants_repliable` (PC et iPhone).
- À recopier dans chaque appli à l'audit des listes du même jour. **Jamais essayé sur la vraie installation.**

## 0.14.1 — 19 décembre 2026 (client Paperless : titres bornés pour toutes les applis)
- **Constaté le 29/11/2026** (panne de l'export de la nuit, `Errno 36 File name too long`) et resté ouvert dans le coffre : seule Gazette bornait ses titres (0.31.7). Dîme pouvait envoyer un titre trop long (catégorie d'une pièce jusqu'à 100 caractères, libellés du catalogue jusqu'à 101 octets).
- **`app/paperless.py` (signé)** : `borner_titre(titre, max_octets=TITRE_MAX_OCTETS)` (100 octets UTF-8, repris de Gazette) garde la fin après le dernier « — » (ce qui rend le titre unique) et raccourcit le début avec « … » ; sans « — » utilisable, coupe la fin ; jamais un caractère coupé en deux ; un titre court est rendu tel quel. **`FileEnvois.ajouter` borne tout titre** avant le contrôle d'unicité : toute appli reliée en profite sans changement. `VERSION` du fichier : 0.14.1.
- Tests : `test_borner_titre_court_inchange`, `test_borner_titre_garde_le_suffixe_unique`, `test_borner_titre_sans_tiret_et_accents`, `test_file_borne_le_titre_envoye`.
- Recopié le même jour dans Dîme 1.14.2 (`app/paperless.py`, `tests/faux_paperless.py`). Gazette garde son propre bornage (même règle ; la recopie se fera à sa prochaine version). **Jamais essayé sur la vraie installation.**

## 0.14.0 — 13 décembre 2026 (contrat 4 : « À traiter » lu par l'Anneau ; maison.py 0.12.0)
- **`maison.monter_a_traiter(app, calcul, session_ok, lien)`** : `GET /api/maison/a-traiter` (session ou `ANNEAU_CLE`) rend les tuiles « À traiter » de l'appli (id, nom, nombre, lien `#/a-traiter?tuile=<id>`), calcul gardé 60 s, réponse en 8 s au plus ; `ATraiter.oublier()` après un geste ; `tuiles_a_traiter` relit et nettoie. `CONTRAT` reste 3 (fiches) ; `CONTRAT_A_TRAITER = 1`.
- **`lib/services/AllerALaTuile.svelte`** (commun, signé, diffusé par `tools/diffuser_maison.py`) : ouvre l'écran sur la tuile `?tuile=<id>`.
- `format.md` § 10. `tests/test_a_traiter.py`.

## 0.13.0 — 12 décembre 2026 (Champ, Attente, Vide ; échelle de tailles et d'espaces ; tableau des couleurs complet)
- **Audit « 20 signes » du 12/12/2026**, chantiers 6 à 8.
- **`lib/components/Champ.svelte`** (repris de Bastide 1.11, sans l'aide liée à `aides.yaml`) : libellé, aide, **erreur sous le champ** (`erreur`), `aria-invalid` et `aria-describedby` posés sur le contrôle.
- **`lib/components/Attente.svelte`** : forme de l'écran pendant la lecture (`forme="tuiles"` ou `"liste"`, `nombre`), `role="status"`, blocs cachés aux lecteurs d'écran ; classe `.attente` dans `app.css` (immobile si l'appareil réduit les animations).
- **`lib/components/Vide.svelte`** : une phrase, une précision facultative, **au plus une action sur place** ; `ton="calme"` pour « Rien à traiter ».
- **`lib/api.js`** : `ErreurApi.champ`, repris de `{"detail", "champ"}` quand le serveur nomme le champ fautif.
- **Échelle** dans `app.css` : `--text-mini` à `--text-affiche` (huit tailles nommées, classes `text-petit`…), corps, `.titre` et `.etiquette` dessus (l'étiquette passe de 0,72 à 0,75 rem) ; espaces en multiples de 4 px.
- **Page Composants** : démonstration des trois composants ; test d'écran `test_composants_champ_vide_attente` (erreur reliée au champ, action du vide, attente lue, tailles calculées).
- **`docs/format.md`** : lignes Échelle, Formulaires, Attente, Vide au § 1 ; tableau des couleurs complété (Dîme, Douze points, Bastide en bleu ardoise `#71add0`, Chambre noire, Projectionniste, Registre, Bac à sable en rose craie `#df92d8`) et règle pour choisir une couleur. **`docs/lecons.md` § 29** (le § 28 du coffre, « Lire des papiers et travailler à plusieurs sessions », n'est pas encore recopié ici).
- Appliqué le même jour : carnet (erreurs au champ, échelle), Bastide (erreurs au champ, couleur), Registre (état vide). **Jamais essayé sur la vraie installation.**

## 0.12.5 — 12 décembre 2026 (adresses de programme inconnues : 404 ; tests d'écran plus exigeants)
- **Constaté à l'audit du 12/12/2026** (« 20 signes ») : la route d'interface `/{chemin:path}` attrapait aussi `/api/…`, `/ha/…` et `/externe/…`. Une adresse inconnue (ancienne version en cache, faute de frappe, appel de Home Assistant retiré) recevait `index.html` en 200 ; `api.js` rendait `null` et l'écran restait sur « Lecture… ».
- **`app/main.py`** : `PREFIXES_MACHINE = ("api", "ha", "externe")` ; une telle adresse inconnue répond 404 en JSON « Adresse inconnue. » (401 sans session, comme avant). Toute autre adresse rend toujours la page. Motif repris de Registre.
- **`tests/test_ecran.py`** : `ouvrir` écoute aussi la console (erreurs et avertissements), `tolere=` pour une panne voulue ; troisième taille « petit » (360 × 740).
- Tests : `test_adresse_de_programme_inconnue_repond_404`, `test_adresse_inconnue_sans_session_reste_fermee`.
- `docs/lecons.md` § 8 corrigé (la phrase « 404 avec session » était fausse jusqu'ici).
- Recopié le même jour dans Millésime, Bac à sable, carnet, Chambre noire, Comptoir, Dîme, Douze points, Gazette, Projectionniste, Scriptorium, Sillage et Éphéméride. **Jamais essayé sur la vraie installation.**

## 0.12.4 — 29 novembre 2026 (client Paperless : les documents disparus se voient et repartent sur demande)
- **Constaté le 29/11/2026** : après une corbeille vidée dans Paperless, Gazette et Dîme disaient encore « rangé » ; « Envoyer les anciens » de Dîme sautait tout ce qui était déjà rangé — impossible de renvoyer ses papiers.
- **`app/paperless.py` (signé)**, `FileEnvois` : `verifier_ranges()` (un `GET /api/documents/<n>/?fields=id` par envoi rangé ; 404 → `disparu: True` ; panne → rien marqué, journalisée), `disparus()`, `remettre(cle)` (un disparu repart en `attente`, même clé, même titre : le tour cherche d'abord le titre, donc un document restauré entre-temps est retrouvé sans double), `derniere_verification` ; `resume()` gagne `disparus` et `derniere_verification`. **Jamais de renvoi automatique** : un document supprimé exprès ne revient pas seul (choix de Julien du 29/11/2026, bouton manuel). `VERSION` du fichier à jour (restée « 0.12.0 » depuis la 0.12.0).
- Tests : `test_disparus_verifies_puis_remis`, `test_disparu_restaure_pas_de_double`, `test_verification_en_panne_ne_marque_rien`.
- Recopié signé dans Gazette et Dîme le même jour (`python tools/diffuser_maison.py --paperless ../gazette ../dime`), avec les boutons « Vérifier dans Paperless » et « Renvoyer les disparus » dans leurs Réglages. **Jamais essayé sur la vraie installation.**

## 0.12.3 — 28 novembre 2026 (client Paperless : apport de Dîme, plus d'erreur avalée)
- **`app/paperless.py` (signé)** reprend l'apport de Dîme 1.6.0, resté dans sa seule copie : `Paperless.modifier(doc_id, type_id, etiquettes)` (type et étiquettes d'un document déjà rangé, sans retirer les étiquettes posées) et le rappel `completer` de `FileEnvois` (type et étiquettes du moment, juste avant l'envoi). Valeurs par défaut inchangées : rien ne change pour Gazette.
- **Plus d'erreur avalée en silence** (revue du 28/11/2026) : un rappel `apres_range` ou `completer` qui échoue écrit une ligne de journal (`maison.paperless`) ; la file continue comme avant.
- `tests/faux_paperless.py` : `PATCH` d'un document (repris de Dîme). Tests `test_completer_avant_envoi_et_modifier`, `test_rappels_en_echec_journalises`.
- Recopié signé dans Gazette et Dîme le même jour (`python tools/diffuser_maison.py --paperless ../gazette ../dime`). Leçon § 25. **Jamais essayé sur la vraie installation.**

## 0.12.2 — 23 novembre 2026 (listes déroulantes lisibles en sombre)
- **Listes déroulantes illisibles sur PC** (constaté par Julien dans Dîme, 23/11/2026) : la liste ouverte d'un `<select>` gardait un fond blanc (dessinée par le navigateur, Windows) tout en reprenant le texte crème de l'appli. `app.css` (couche `base`) donne aux `option` et `optgroup` le fond et le texte des menus (`--popover`, `--popover-foreground`), les titres de groupe en gras, les choix désactivés en gris. Leçon dans `docs/lecons.md` § 24.
- Recopié dans les applis le même jour (sauf Transhumance, en cours de travail) : le bloc est repérable par « Listes déroulantes (socle 0.12.2) ».
- **Jamais essayé sur la vraie installation** (essai d'écran dans Chromium seulement).

## 0.12.1 — 22 novembre 2026 (barre d'onglets collée en bas)
- **iPhone : la barre d'onglets est collée au bord bas**, sur toute la largeur (choix de Julien, 22/11/2026, pour toutes les applis maison), au lieu de la pilule flottante. Le rail des PC ne change pas. `App.svelte`, `docs/format.md` (Navigation), leçon dans `docs/lecons.md`.
- Recopié à la main dans chaque appli (le gabarit de navigation n'est pas un fichier commun signé).

## 0.12.0 — 21 novembre 2026 (client Paperless commun)
- Nouveau fichier commun **`app/paperless.py`** (bibliothèque standard, signé comme `maison.py`), pour les applis qui rangent ou lisent des papiers dans Paperless-ngx (Gazette, Dîme ; carnet plus tard). Dossier « Paperless – Gazette et Dîme » v0.3 et sa sonde (coffre, 21/11/2026).
  - `Paperless(url, jeton, lecture_seule=, transport=)` : `regle`, `essai`, `etiquette`/`type_document` (retrouvés par le nom exact, créés avec l'appariement désactivé), `chercher_titre`, `envoyer_brut`, `documents(etiquette)` (toutes les pages), `texte` (champ `content`, jamais de nouvel OCR), `telecharger` (original). En-tête `Accept: application/json; version=10`. Aucune suppression.
  - `FileEnvois` : file locale (fichier JSON, ou `charger`/`sauver` fournis par l'appli), **un envoi à la fois**, titre unique exigé, recherche du titre avant d'envoyer, document **retrouvé par son titre** après l'envoi (les tâches de Paperless 3 sont introuvables par leur `task_id`), **jamais de renvoi** d'un envoi parti (Paperless 3 accepte les doublons) : « à vérifier » après 30 min, `reprendre` relance seulement la recherche ; panne réseau : nouvel essai 10 min plus tard ; la file ne garde jamais de PDF (l'appli fournit `lire_source`).
  - `declarer_service(services, client, file, lit=, ecrit=, reglage=)` : fiche « Connexion » `paperless` (contrat 3), détail avec les envois en attente et à vérifier.
- `tests/faux_paperless.py` : faux Paperless d'après les formes relevées par la sonde (propriétaire, droits, doublons acceptés, délai de traitement), copié dans les applis avec le client ; `tests/test_paperless.py` (18 tests).
- `tools/diffuser_maison.py --paperless <applis>` signe et copie `app/paperless.py` et `tests/faux_paperless.py`.
- `maison.py` inchangé (`VERSION_SOCLE` reste 0.11.1, contrat 3) : rien à rediffuser aux applis qui n'utilisent pas Paperless.
- **Jamais essayé sur la vraie installation** : seulement contre le faux Paperless (la sonde, elle, a tourné sur la vraie).

## 0.11.1 — 20 novembre 2026 (« Pour le relier » quand ce n'est pas la stack)
- `FicheService.svelte` : quand le champ `reglage` parle de Réglages (un réglage de l'appli : recherche Wikidata de Comptoir, Larousse de Gazette, adresse de la liseuse du kit, tags de Sillage), le titre devient « Pour le relier » au lieu de « Pour le relier, dans la stack ». Relevé par les applis passées au contrat 3 le même jour.

## 0.11.0 — 20 novembre 2026 (guide d'une fiche « Connexion »)
- Une fiche peut porter un **guide** (facultatif, `SERVICES.ajouter(..., guide=…)`) pour un service qu'on allume et répare soi-même (PC de calcul, IA du PC), au format de la fiche « IA du PC » de Gazette : réglages lus (adresse appelée, modèle…), « Allumer normalement », « En cas de problème » (signes dépliables, quoi faire, commandes avec « Copier »), « Installation (une seule fois) », une note. Relu et borné par `maison.nettoyer_guide` (secrets masqués) ; un guide illisible n'empêche pas la fiche.
- `FicheService.svelte` l'affiche sous les boutons ; l'Anneau le montre aussi dans sa fiche « État ».
- `VERSION_SOCLE = "0.11.0"` ; le contrat reste 3 (champ ajouté, facultatif).

## 0.10.0 — 20 novembre 2026 (fiches « Connexion » communes, contrat 3)
- **Contrat 3** dans `maison.py` (`CONTRAT = 3`, `VERSION_SOCLE = "0.10.0"`) : registre `Services` (`ajouter`, `liste`, `verifier`, `verifier_async`, `noter`), `monter_services(app, registre, session_ok)` qui branche `GET /api/maison/services` et `POST /api/maison/services/{id}/verifier` avant la garde de l'appli ; `cle_anneau`, `cle_anneau_valide`, `nettoyer_detail`, `adresse_anneau`, `essai_http`, `empreinte_interface`.
- Le GET ne lance aucun essai : il rend le dernier résultat et son âge. « Vérifier » : un essai léger, au plus un toutes les 30 s par service, arrêté au bout de 8 s, sans écriture (permis en lecture seule). Détail nettoyé (secrets, adresses, hôtes ; 160 caractères).
- **`ANNEAU_CLE`** (nouvelle variable) : clé de lecture de l'Anneau, n'ouvre que ces deux routes ; se change seule. `MAISON_JETON` n'ouvre pas les fiches.
- **Interface commune** `frontend/src/lib/services/` : `FicheService.svelte` (point, état en mots, Ce qui est lu, Ce qui est écrit, Pour le relier, âge de l'essai, Vérifier en contour, un geste plein) et `Services.svelte` (1 à 3 services : fiches dépliées ; 4 et plus : tuiles à voyant, fiche dessous, focus, Échap, `aria-expanded`, résultat annoncé). Signées et copiées par `tools/diffuser_maison.py` comme `maison.py`.
- Le socle : son écran « Connexion » passe à l'écran commun (un service : l'Anneau) ; la tuile « Dossier de données » va dans Réglages. `pages/Services.svelte` est retiré.
- Tests : `tests/test_services.py` (contrat, accès, limite, détail nettoyé, essais asynchrones, empreintes), `tests/test_ecran.py` (seuil de 3, tuiles, Échap, Vérifier, PC et iPhone).
- **Jamais essayé sur la vraie installation.**

## 0.9.1 — 18 novembre 2026 (copie d'une base chiffrée)
- `copier_bases` et `planifier_copie` acceptent `ouvrir(chemin, lecture_seule)` : une appli à base chiffrée (carnet, SQLCipher) passe sa propre ouverture ; la copie reste chiffrée avec la même clé. Par défaut, SQLite en clair comme en 0.9.0.

## 0.9.0 — 18 novembre 2026 (santé des tâches et copie des bases)
- **Santé des tâches de fond** (chantier E2) : module commun `maison.py` (socle 0.9.0, `VERSION_SOCLE`) : registre `maison.TACHES` (classe `Taches`, en mémoire, protégé par un verrou) ; `declarer(nom, periode_s, type="reguliere"|"demande")`, `tour(nom)` et `tour_async(nom)` marquent le début, la réussite ou l'erreur ; `etat(avec_messages)` donne chaque tâche au format du contrat (`ok`, `en_retard`, `bloquee`, `jamais`, et `erreur` pour une tâche à la demande). Les messages d'erreur gardent le type et la première ligne, 160 caractères au plus, et passent par un filtre qui masque tout ce qui ressemble à un secret (adresse avec identifiants, `token=…`, `Bearer …`).
- **`/health` gagne `version_socle`, `taches` et `copie_base`** (`maison.sante(request, jeton_commun, session_ok)`) ; rien d'existant ne change. Les messages n'y sont que si la requête porte le jeton commun (comparé en temps constant) ou une session valide. Le `/health` du socle les montre (pas de tâche ni de base : `taches` vide, `copie_base` null).
- **Copie cohérente des bases SQLite** (chantier E3) : `maison.copier_bases(chemins, dossier)` (API de sauvegarde de SQLite, `integrity_check` sur la copie, `<base>-derniere.db` écrasée chaque nuit, toutes les bases d'une appli ensemble, copie abîmée effacée) ; dernier résultat gardé en mémoire et dans `<dossier>/copie.json` (`maison.copie_base_etat()`). `maison.planifier_copie(appli, chemins, dossier)` : copie de nuit à l'heure de Paris de l'appli (`HEURES_COPIE`, 01:00 à 02:20), dans un fil à part, suivie par la tâche régulière `copie-des-bases`.
- Le module suppose **un seul worker uvicorn** (écrit dans son en-tête) : c'est le cas du socle et de ses applis.
- Tests : `tests/test_sante.py` (états avec une horloge injectable, filtre des secrets, copie pendant une écriture, intégrité ratée, heure de Paris avec `TZ=UTC`, messages absents sans jeton). `docs/lecons.md` § 22.
- **Jamais essayé sur la vraie installation** : ni la copie de nuit sur le NAS, ni une restauration depuis une copie.

## 0.8.2 — 18 novembre 2026 (constats moyens de l'audit)
- **Réglages secrets reconnus par mots** (audit M3) : `maison.est_secret` découpe le nom (`camelCase`, `_`, `-`, `.`) et reconnaît les mots qui trahissent un secret (password, pass, mdp, token, jeton, cle, key, code, login, email, webhook, session…), même collés (« motdepasse », « apikey ») ; quelques paires inoffensives restent publiques (code postal, mot-clé, clé de tri). Une valeur qui est une adresse avec identifiant (`https://nom:mot@…`) est écartée quel que soit son nom.
- La sauvegarde des réglages (`/externe/sauvegarde`) dit maintenant **ce qu'elle a écarté** : champ `ecartes` (noms seulement, jamais les valeurs), pour que l'Anneau montre qu'un réglage n'est pas sauvegardé.

## 0.8.1 — 18 novembre 2026 (cookies Secure)
- **Cookies `Secure` en https** (audit du 17/11/2026, même correctif dans toutes les applis maison) : ouverte en https (directement, derrière Tailscale Serve qui le dit par `X-Forwarded-Proto`, ou d'après l'origine de la page), l'appli pose ses cookies de session avec l'attribut `Secure` : ils ne partent jamais en clair. En http (adresse locale), rien ne change.
- `entrypoint.sh` refuse de lancer l'appli en root quand `/data` appartient à root (dossier créé par Docker) et dit le remède ; dépannage seulement : `MAISON_ROOT_ACCEPTE=oui`.

## 0.8.0 — 18 novembre 2026 (révocation du cookie commun)
- **« Se déconnecter » dans l'Anneau ferme vraiment la connexion commune** (audit du 17/11/2026, même correctif dans toutes les applis maison) : le cookie commun `maison_session` porte maintenant la génération tenue par l'Anneau (« génération.expiration.signature ») ; « Se déconnecter » l'augmente, et chaque appli la lit dans l'annuaire de l'Anneau (`/externe/services`, au plus une minute de retard) : un cookie commun d'avant la déconnexion ne vaut plus nulle part. Si l'Anneau ne répond pas, le cookie reste accepté comme avant (rien ne se bloque). **Toutes les applis doivent être à jour ensemble** ; une seule reconnexion est demandée après la mise à jour.
- Module commun `maison.py` (socle 0.8.0) : `generation_commune()`, `definir_generation_commune()` ; l'annuaire lit aussi `generation_commune` (une ancienne réponse de l'Anneau, liste seule, reste lue).

## 0.7.0 — 17 novembre 2026 (connexion plus sûre)
- **Connexion plus sûre** (audit du 17/11/2026, même correctif dans toutes les applis maison) :
  - un cookie portant un caractère non ASCII donnait une erreur 500 sur toute l'API ; il est maintenant simplement refusé ;
  - les clés qui signent les cookies (celui de l'appli et le cookie commun `maison_session` posé par l'Anneau) sont tirées du mot de passe par PBKDF2 : un cookie capté sur le réseau local ne permet plus de chercher le mot de passe à grande vitesse. **Toutes les applis doivent être à jour ensemble** ; une seule reconnexion est demandée après la mise à jour ;
  - des essais de mot de passe lancés en parallèle ne contournent plus le délai : au-delà de 30 essais en 5 minutes, tout est refusé sans comparer.
- Module commun `maison.py` (socle 0.7.0) : l'annuaire de l'Anneau est relu 30 s après un échec (avant : 10 min sans adresses après un redémarrage de la stack) ; un réglage `nan` ou infini est refusé ; un `reglages.json` abîmé est mis de côté (`.corrompu`) au lieu d'être écrasé.

## 0.6.0 — 16 novembre 2026
- **Module commun `app/maison.py`, contrat 2** : réglages d'usage (`Reglages` : fichier JSON dans le dossier de données, reprise de l'ancienne variable une seule fois au premier démarrage, écriture atomique), `est_secret`, `reglages_publics`, `sauvegarde`, `differences`, `lire_sauvegarde`, contrat de sauvegarde 1. Déjà copié dans les applis maison.
- **Réglages dans l'appli** (modèle pour toutes les applis) : deux réglages de démonstration, « Message d'accueil » (texte, repris une fois de `APP_MESSAGE_ACCUEIL`) et « Graphique des appels » (oui/non) ; ils changent la Synthèse. `GET`/`PUT /api/reglages` ; un mauvais type répond 400 avec un message clair.
- **Sauvegarde pour l'Anneau** : `GET /externe/sauvegarde`, ouverte seulement par le jeton commun (`MAISON_JETON`), fermée s'il est vide ; réglages et version seulement, jamais de secret.
- **Restaurer les réglages** : nouvelle tuile dans Réglages ; on choisit une date gardée par l'Anneau, on voit les différences (avant → sauvegardé), on confirme. Anneau injoignable : un message clair. Permis même en lecture seule (ce sont les réglages de l'appli).
- **Anciens noms retirés** : `APP_PASSWORD` n'est plus lu, seulement `MAISON_PASSWORD`. `APP_LECTURE_SEULE` reste (forçage pour le socle seul), à côté de `MAISON_LECTURE_SEULE`. L'écran dit d'où vient la lecture seule.
- `docs/format.md` § 8 (motif Réglages et Restaurer, routes, contrat de sauvegarde 1, déploiement en deux temps) ; `docs/lecons.md` § 21.
- Tests : 109, dont les tests d'écran sur PC et iPhone (Playwright), désormais lancés aussi par GitHub Actions.

## 0.5.0 — 16 novembre 2026
- **Module commun `app/maison.py` (contrat 1)**, copié tel quel dans chaque appli par `tools/diffuser_maison.py` (empreinte en dernière ligne, vérifiée par le test de chaque appli). Bibliothèque standard seulement.
  - `mot_de_passe(*anciens)` : `MAISON_PASSWORD`, sinon l'ancienne variable de l'appli.
  - `lecture_seule(propre)` : `MAISON_LECTURE_SEULE` pour toute la maison ; la variable de l'appli, si elle dit oui ou non, l'emporte (essai d'une seule appli). `origine_lecture_seule` pour l'écran Réglages.
  - `jetons(*anciens)`, `jeton_valide`, `jeton_propose`, `jeton_a_envoyer` (l'ancien jeton de la paire passe d'abord tant qu'il est dans la stack) : jeton commun `MAISON_JETON` entre applis maison, `MAISON_JETON_ANCIEN` pendant un changement, anciens jetons par paire acceptés pendant la transition ; comparaison en temps constant ; vide = porte fermée. Home Assistant et le PC de calcul gardent leurs propres jetons.
  - `Annuaire` : adresses des autres services lues dans l'Anneau (`GET /externe/services`, jeton commun, `MAISON_ANNEAU_URL`), gardées dix minutes, adresse privée (Tailscale) quand la page vient de là (`est_prive`), repli sinon.
- Le socle lui-même lit `MAISON_PASSWORD` et `MAISON_LECTURE_SEULE` (repli sur `APP_PASSWORD`, `APP_LECTURE_SEULE`).
- `docs/lecons.md` § 20 : variables communes. Tests : 15 (dont 6 pour le module).

## 0.4.4 — 15 novembre 2026
- `docs/format.md` § 7 : écart de Transhumance sur la navigation retiré (Transhumance 0.5.0 a la pilule en bas et sa page Réglages). Pas de changement de code.

## 0.4.3 — 14 novembre 2026
- `docs/lecons.md` § 19 : envoi d'un gros fichier par morceaux avec reprise, tâche de fond qui reprend après un redémarrage, chiffres lus par Tesseract (liste blanche trompeuse, lecture libre de confirmation), service de lecture en ligne (une seule fonction, sortie douteuse, lecture seule), EPUB (liste des pages, repère de page, fichiers qui commencent à un titre, contrat avec l'appli lectrice), faux service remis en place après les tests ; § 15 : la première vraie donnée bat les données inventées (appris en construisant Scriptorium). Pas de changement de code.

## 0.4.2 — 14 novembre 2026
- `docs/format.md` : couleurs de Scriptorium, Comptoir et Gazette ajoutées au tableau.
- `docs/lecons.md` § 16 à 18 : un document imprimé (aperçu et PDF par le même HTML, polices embarquées, débordements mesurés), une source publique limitée (User-Agent, pauses, cache, textes non libres, SPARQL en POST), port publié et port du conteneur (appris en construisant Gazette). Pas de changement de code.

## 0.4.1 — 14 novembre 2026
- `docs/lecons.md` : écran allumé seulement en HTTPS, carte du monde embarquée, page source écrasée par sa version compilée, icône du squelette à remplacer (appris en construisant Comptoir). Pas de changement de code.

## 0.4.0 — 14 novembre 2026
- **Page « Documents »** : le format commun, les leçons apprises, la reprise et ce journal, lisibles dans l'appli (onglets, sommaire sur PC). Ils sont lus dans le dépôt au moment de compiler l'interface : rien n'est cherché sur le réseau, et l'appli dit toujours ce que dit le dépôt de la version installée.
- Nouvelle dépendance : `marked` (mise en forme du Markdown). Le Dockerfile copie `docs/`, `REPRISE.md` et `CHANGELOG.md` dans l'étape qui compile l'interface.

## 0.3.2 — 14 novembre 2026
- **[`docs/lecons.md`](docs/lecons.md) complété** (§ 11 à 14) : comparer avec ce qu'un service a gardé (normalisation CardDAV), dater d'après un nom de dossier (lots écartés, fourchettes), regrouper un chemin de vie, relire sans tout relire, ce qu'une API de photos a appris ; un choix fait à la main contre les règles automatiques, réponses dans le désordre, gestes qui ne valent qu'une fois, page à jeton pour un écran mural, cartes de tableau de bord qui avalent les clics ; applis qui s'enchaînent sans jamais enchaîner une suppression ; tests sur un serveur de démonstration partagé.
- **[`docs/format.md`](docs/format.md) mis à jour** : toujours sombre, couleurs des sept applis, règle des adresses à jeton (§ 3.1), et un relevé des écarts de chaque appli en service (§ 7).
- Commentaire de `app.css` remis d'accord avec le thème toujours sombre. Aucun changement de code.

## 0.3.1 — 13 novembre 2026
- **Toujours sombre.** Le thème clair est retiré : l'appli est sombre partout, ouverte seule comme dans l'Anneau, quel que soit le réglage du téléphone.

## 0.3.0 — 13 novembre 2026
- **Connexion commune.** Le socle accepte le cookie « maison_session » posé par le portail de la maison : connecté au portail, on n'a plus à se connecter ici, quand l'appli est servie par la même adresse que lui et qu'elle a le même mot de passe. `Sessions.connecte(cookies)` remplace `Sessions.valide(cookie)` dans la garde ; `Sessions.creer_commun()` sert à l'appli qui pose le cookie. « Se déconnecter » retire aussi le cookie commun.
- **[`docs/lecons.md`](docs/lecons.md)** : ce que les applis construites depuis le socle ont appris — partir du socle, connexion, affichage dans un cadre, téléphone, services extérieurs, surveillance, tests, publication, erreurs de fabrication. Générique et anonymisé.
- Tests : 9.

## 0.2.1 — 12 novembre 2026
- Icône de l'appli (onglet du navigateur, écran d'accueil du téléphone) et manifeste.

## 0.2.0 — 11 novembre 2026
- Le format commun des applis, écrit dans [`docs/format.md`](docs/format.md).
- Écrans « Connexion » (une tuile par service extérieur) et « Réglages » (version, déconnexion).
- Mode lecture seule (`APP_LECTURE_SEULE`) et garde `exiger_ecriture()` à placer devant toute écriture extérieure.
- Neutres chauds, sombre par défaut ; une seule couleur à changer par appli (`--app`).

## 0.1.0 — 11 novembre 2026
- Squelette de test : FastAPI, Svelte 5, Vite 6, Tailwind 4, shadcn-svelte. Mot de passe unique (douze caractères au moins), session par cookie signé, `/health` public, image publiée à chaque envoi.
