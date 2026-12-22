# Le format commun des applis

Écrit le 11/11/2026, après l'avoir appliqué trois fois le même jour : carnet (2.9 et 2.10), Millésime (2.0) et la vérification des dates (2.0). Ce document dit ce qui a marché, ce que les conseils ont corrigé, et ce qu'une nouvelle appli doit reprendre.

Il remplace le « document du socle » annoncé dans `REPRISE.md`. Mis à jour le 14/11/2026 : toujours sombre, couleurs de toutes les applis, adresses à jeton, écarts relevés (§ 7). Mis à jour le 16/11/2026 : réglages dans l'appli, sauvegarde et restauration (§ 8). **Mis à jour le 20/12/2026 (socle 0.17.0)** : revue des écrans de toutes les applis avec Julien ; navigation, Réglages et Connexion revus (§ 1, 8, 9), usages communs (§ 11), boutons (§ 12), écarts relevés (§ 13).

## 1. Ce qu'on retrouve dans chaque appli

| Élément | Règle |
|---|---|
| **Navigation** | Rail à gauche sur PC (900 px et plus), avec les noms. Barre d'icônes **collée au bord bas** sur iPhone, sur toute la largeur, sans noms : le nom de la section est le titre de l'écran (choix de Julien, 22/11/2026 ; avant : pilule flottante) |
| **Haut du rail** (0.17.0) | L'**icône de l'appli** (le même `/icone.svg` que sa tuile dans l'Anneau) puis son nom ; dessous, le **sélecteur de contexte** quand l'appli en a un (le bien dans Bastide, l'année de revenus dans Dîme, la soirée dans Douze points). Sur iPhone, le sélecteur va en haut de l'écran |
| **Bas du rail** (0.17.0) | La **version** (« carnet 3.26.0 »), tout en bas ; un clic ouvre le **changelog dans l'appli** (`CHANGELOG.md` embarqué dans l'image, lu par `GET /api/changelog`). Sur iPhone, la version reste en bas de Réglages, avec le même lien |
| **Entrées** | Peu d'entrées, sans limite chiffrée (choix du 20/12/2026). Toujours **Connexion** et **Réglages** ; presque toujours **À traiter**. Ce qui sert rarement (Encyclopédie, Mode d'emploi) va en **lien de bas de rail**, au-dessus de la version |
| **Ordre des entrées** (0.17.0) | **À traiter en premier**, puis les écrans de l'appli **dans l'ordre du travail** (préparer, faire, consulter), à commencer par l'écran principal, puis **Connexion** et **Réglages** en dernier. Aucun autre écran entre Connexion et Réglages, ni après. L'appli s'ouvre sur son **écran principal** (§ 2) |
| **Compteur** | Le nom, puis le nombre en pastille à droite (« À traiter 6 »). Il ne compte que ce qui attend une décision |
| **À traiter** | Une grille de tuiles, une par type de chose à faire, avec son nombre. Une tuile ouvre sa liste. **Une tuile à 0 ne s'affiche pas** ; tout à 0 : « Rien à traiter », sans bouton (`Vide`, `ton="calme"`). Ce qui est fini quitte À traiter et se retrouve dans l'écran de travail (liste « Passées », « Faits ») |
| **Connexion** | Écran commun (§ 9). **Tout ce qui relie l'appli à un autre service ou une autre appli** y est, sur la fiche de ce service : état, ce qui est lu et écrit, gestes, et les réglages propres à ce lien |
| **Réglages** | **Seulement ce qui est propre à l'appli**, regroupé **par fonction de l'appli ou par moment d'usage** ; puis le commun, toujours dans cet ordre, en fin d'écran : Restaurer les réglages, Journal, lignes d'état (Données, Écriture), version, déconnexion (§ 8) |
| **Titres** | Un titre d'écran, **sans surtitre de navigation** (ni nom de l'appli, ni fil « Dater › Pellicule » au-dessus). Un **surtitre de contenu** reste permis quand il fait partie de ce qu'on montre (« La Récidive · n° 3 » au-dessus du nom d'un livret). Un titre de liste ne répète pas le titre de l'écran |
| **Habillage** | Fonds neutres chauds, filets fins, **toujours sombre** (depuis le 13/11/2026 : le thème clair est retiré, quel que soit le réglage de l'appareil, pour que toutes les applis se ressemblent ouvertes seules ou dans l'Anneau). Inter. Titres d'écran grands et fins. Le contenu commence au bord du rail, jamais centré avec une marge vide à gauche |
| **Couleur** | Une par appli (`--app`), avec deux variantes calculées dans `app.css` : `--app-texte` (texte, compteur, anneau de focus : au moins 4,5:1 sur la carte) et `--app-contraste` (texte posé sur `--app`). Elle porte l'onglet actif, la sélection, les compteurs et le **pourtour des boutons** (§ 12). **L'orange et le rouge sont réservés** aux alertes et aux gestes Relancer et Supprimer : jamais un liseré, une pastille ou une sélection décorative en orange ou en rouge, et **aucune appli n'a une couleur rouge ou orange** (Projectionniste, Kit d'urgence et Comptoir recolorés le 20/12/2026) |
| **Signature** | Chaque appli garde ce qui la distingue (l'anneau de progression de carnet, le graphique « L'argent de l'année » de Bastide, l'aperçu de la publication de Gazette). La frise d'étapes, elle, est **commune** (§ 14) : à l'écran, le mot « frise » ne désigne que le parcours |
| **Ton** (0.17.0) | **Tutoiement** partout. Des mots du quotidien, jamais un nom technique à l'écran (§ 11, avec ses deux exceptions) |
| **Échelle** (0.13.0) | Huit tailles nommées dans `app.css` (`--text-mini` 10 px, `--text-petit` 12, `--text-secondaire` 14, `--text-courant` 15, `--text-intertitre` 18, `--text-grand` 24, `--text-titre` 32, `--text-affiche` 40), en classe (`text-petit`) ou en CSS (`var(--text-petit)`) ; trois ou quatre par écran au plus. Espaces : multiples de 4 px (`p-3`, ou `calc(var(--spacing) * 3)` dans le CSS écrit à la main). Aucune taille au jugé (`0.82rem`, `0.35rem`, `text-[0.95rem]`), dans le socle compris (0.17.0 corrige `.etiquette` à 11,52 px, `FicheService` à 15,2 px et la barre d'onglets iPhone à 10,4 px) |
| **Formulaires** (0.13.0) | Chaque champ dans `Champ` (`lib/components/Champ.svelte`) : libellé, aide, et **l'erreur sous le champ en cause** (prop `erreur`, `aria-invalid`). Une erreur du serveur qui porte sur un champ renvoie `{"detail": …, "champ": "nom_du_champ"}` ; `api.js` la remet dans `ErreurApi.champ`. Un réglage qui ne s'explique pas de lui-même porte l'aide « ? » (`Aide`, repris de Dîme en 0.17.0) |
| **Attente** (0.13.0) | `Attente` dessine la forme de l'écran (tuiles ou liste) pendant la lecture, au lieu d'une ligne « Lecture… » ou « Chargement » suivie d'un saut. Obligatoire dans toutes les applis |
| **Listes** (0.15.0, revu en 0.17.0) | Toute liste (papiers, envois, personnes, journaux, résultats…) vit dans `Repliable` (`lib/components/Repliable.svelte`). Le **titre**, le **nombre** et les boutons d'en-tête (`actions`) sont **toujours** affichés ; **la flèche et le repli n'apparaissent qu'au-delà de 5 éléments**, et la liste est alors **repliée au départ**. Le seuil se calcule **une fois, à l'ouverture de l'écran** (dès que `pret` est vrai : une liste encore vide n'est pas « 0 ») : un ajout, une suppression ou un filtre ne fait ni apparaître ni disparaître la flèche, et ne replie jamais une liste ouverte. L'appli ne se souvient pas de ce qui a été ouvert. Les boutons de l'en-tête (`actions`) n'ouvrent ni ne ferment. Une liste qui attend une décision (erreurs, pannes) reste ouverte (`ouvert`). Une liste ne défile jamais à l'intérieur d'une page qui défile. Exceptions : la liste principale d'un écran de travail, une grille de tuiles |
| **Lignes de liste** (0.17.0) | Au plus **3 icônes** de geste à droite, et un menu ⋯ pour le reste (§ 12). Sous 400 px de large : **une icône au plus**, puis ⋯. Toute ligne s'ouvre sur sa fiche d'un toucher |
| **Vide** (0.13.0) | `Vide` : une phrase qui dit pourquoi la liste est vide et **au plus une action sur place** (jamais « clique sur le bouton plus haut ») ; « Rien à traiter » est une bonne nouvelle, sans action (`ton="calme"`). Obligatoire dans toutes les applis |
| **Retour** (0.17.0) | Un écran ouvert depuis un autre porte en haut à gauche « ← <écran d'où l'on vient> », toujours le même dessin |
| **Filtres** (0.17.0) | La recherche en premier ; puis des pastilles quand il y a 5 choix ou moins, une liste déroulante au-delà |

### Couleurs attribuées

| Appli | Couleur | Valeur |
|---|---|---|
| carnet | argent (l'ocre jusqu'au 14/11/2026) | `#b7c0cc` |
| Millésime (retirée le 18/12/2026, dans Chambre noire) | lie-de-vin | `#b8405f` |
| vérification des dates (retirée le 17/12/2026, dans Chambre noire) | bleu ardoise | `#7f9cc4` |
| kit d'urgence | olive kaki (rouge brique `#c8553d` jusqu'au 20/12/2026 : le rouge est réservé) | `#7a9052` |
| Sillage | lavande crépuscule (le miel doré jusqu'au 14/11/2026) | `#a98fd8` |
| Transhumance (retirée le 17/12/2026, dans Chambre noire) | vert de pré | `#8fae6b` |
| l'Anneau | or pâle — seule appli en or | `#e2c98a` |
| Scriptorium | parchemin | `#c4a07a` |
| Comptoir | prune (ambre `#e0884a` jusqu'au 20/12/2026 : l'orange est réservé) | `#974e89` (`#924b84` décidé le 20/12/2026, éclairci le même jour : 2,9:1 sur la carte, sous les 3:1 des pourtours) |
| Gazette | vert anis (signature : l'aperçu de la publication, papier crème `#F7F3EA`) | `#b5c94f` |
| Dîme | émeraude (les économies) | `oklch(0.74 0.12 168)` |
| Douze points | rose de scène | `#e5559f` |
| Bastide | bleu ardoise de Lauragais (bleu pastel `#7086e0` jusqu'au 12/12/2026 : à 5° de l'indigo de Tailwind) | `#71add0` |
| Chambre noire | cyan révélateur (seule appli cyan depuis le 12/12/2026) | `#4fc1c9` |
| Projectionniste | violet cinéma (rouge velours `#a11734` jusqu'au 20/12/2026 : le rouge est réservé) | `#705dc8` |
| Registre | vert sauge | `#9dc3a7` |
| Bac à sable | rose craie (cyan lagon `#5cc6d6` jusqu'au 12/12/2026 : trop près de Chambre noire) | `#df92d8` |
| Racines | châtaigne, terne (teinte voisine de l'orange réservé, mais clarté et saturation bien plus basses : elle ne se lit pas comme une alerte) | `#a77a5f` |
| socle (modèle) | bleu-vert, à remplacer dès la copie : une appli ne garde jamais la couleur du modèle | `--app` dans `app.css` |

L'or est réservé à l'Anneau, la porte qui montre toutes les autres (décision du 14/11/2026 : carnet, Sillage et l'Anneau avaient trois ors voisins).

**Une appli nouvelle s'inscrit ici le jour où elle reçoit sa couleur** (audit du 12/12/2026 : sept applis manquaient au tableau, d'où deux doublons). Avant de choisir, comparer la teinte OKLCH avec celles du tableau (au moins 20° d'écart, ou une clarté nettement différente), et éviter l'ambre, l'orange et le rouge, qui sont des états (retard, attention, effacement), et les couleurs par défaut de Tailwind (`blue-500`, `indigo-400`…).

Neutres communs : fond `#151311`, surface `#1f1c19`, filet `#312c27`, texte `#f2ece2`, texte secondaire `#a89e91`. Un premier essai en neutres froids a été jugé trop froid. Les valeurs claires (`#faf7f2`, `#1e1a16`…) ne servent plus.

## 2. L'écran d'ouverture

**Une appli s'ouvre sur son écran principal** (choix de Julien du 20/12/2026), celui de son travail : Contacts pour carnet, Soirées pour Douze points, Dater pour Chambre noire, Salle pour Projectionniste. Chaque appli écrit son écran principal dans `docs/dossier.md`. **À traiter reste la première entrée du menu**, avec son compteur, à un toucher. Ainsi la règle du conseil Millésime 2.0 tient toujours : le geste répété ne passe jamais derrière une tuile.

Une adresse précise (`#/reglages`, `#/a-traiter?tuile=…`, un lien de l'Anneau) ouvre toujours l'écran demandé : seule une adresse vide mène à l'écran principal.

Sur iPhone, dans un écran où l'on valide à la chaîne, la barre d'onglets s'efface pour ne rien laisser entre le pouce et le bouton ; un lien « ← <écran d'où l'on vient> » en haut ramène à la navigation.

Dîme et Bastide ne sont pas utilisées sur iPhone : elles y montrent un **seul écran de consultation** (le bilan), sans saisie.

## 3. Sécurité : ce que toute appli qui écrit doit avoir

1. **Mot de passe commun**, obligatoire : sans la variable, le conteneur ne démarre pas. Une seule adresse répond sans session, celle qui reçoit le mot de passe (attention à la méthode : une lecture sur le même chemin doit rester fermée), plus `/health`. Le cookie commun `maison_session` posé par l'Anneau vaut session dans toutes les applis (voir `lecons.md` § 3).
   **Adresses à jeton** : une autre appli ou Home Assistant peut avoir sa porte, sous un préfixe à part (`/externe/…`, `/ha/…`, `/invite/<jeton>`), avec **son** jeton, réglé dans la stack ; jeton vide, porte fermée. Elle ne fait que ce qui est écrit pour elle, ne donne jamais accès au reste de l'API, et chaque jeton se compare en temps constant.
2. **Mode lecture seule** par une variable de la stack. Le refus se fait deux fois : à l'adresse appelée, avant toute trace dans un journal, et au plus près de l'écriture (client du service, fonction qui touche au fichier). Modèle : `exiger_ecriture` dans `app/main.py`.
3. **Un test qui fige ce qui est écrit** chez le service extérieur pour le geste principal. Une refonte d'interface ne doit pas pouvoir le faire échouer.
4. **Chaque écriture est journalisée**, avec la valeur d'avant, et peut s'annuler quand c'est possible (Journal, § 11).
5. **Remplir, jamais écraser** : une écriture automatique ne remplace pas une valeur existante ; deux valeurs différentes deviennent une question dans À traiter.
6. **Watchtower désactivé** pour toute appli qui écrit ; l'image de chaque version reste publiée pour le retour arrière.
7. **Revenir à une ancienne image ne défait pas ce qui a été écrit.** Avant une version qui change les écritures : sauvegarde du service touché.
8. **Rien de personnel dans un dépôt public** : ni noms de proches, ni dates de naissance, ni adresse du réseau, ni chemin d'un dossier personnel, ni nom d'album ou de tag réel. Les valeurs réelles passent par les variables de la stack, sans valeur par défaut dans le code ; les personnes des tests sont inventées. Contrôler aussi l'historique et les images déjà publiées.
9. **Aucun secret ne quitte le serveur** (0.17.0) : une adresse de webhook, un jeton ou une clé ne sont **jamais renvoyés au navigateur**, pas seulement masqués à l'écran. Le serveur rend `{"regle": true, "fin": "abcd"}` ; l'écran montre « Réglé (…abcd) » et un champ vide « Remplacer » ; un champ laissé vide ne change rien. Aucun réglage n'entre dans le JSON lu par l'Anneau (`/api/maison/services`, `/api/maison/a-traiter`). Un test le fige : la réponse de `GET /api/reglages` ne contient aucune valeur secrète. Constat du 20/12/2026 : le webhook de Home Assistant s'affichait en entier dans Douze points.

## 4. Méthode

- **Nouvelle appli** : questions (grill), dossier en six sections, conseil, puis code.
- **Appli en service** : dossier « tel que construit », liste des écarts avec ce document, un passage au conseil sur les écarts, puis go.
- **Service extérieur** : une sonde courte en lecture seule avant le conseil.
- **Chaque dépôt** : `REPRISE.md` (à lire en premier, mis à jour dans le même commit que le code), `CHANGELOG.md`, `docs/dossier.md`, copie dans le projet.
- **Livraisons séparées** : ce qui protège (données personnelles, lecture seule, tests) avant ce qui se voit.
- **Tests d'écran** sur PC et sur iPhone ; ne pas en écrire beaucoup sur une interface qu'on va refaire. Viser une grille par son nom, pas par sa classe : plusieurs écrans ont des tuiles.
- **Vérifier les deux contrôles du bon commit** sur GitHub avant d'annoncer que c'est vert.
- **Avant de toucher une appli en service** (Conseil du 20/12/2026) : son **test qui fige ce qui est écrit** chez le service (§ 3.3) existe et passe ; le **service touché est sauvegardé** ; et une même version ne change **jamais à la fois l'écran et un chemin qui écrit**.
- **Pendant une migration commune**, les lecteurs des données (l'Anneau, Home Assistant, Gazette) sont testés sur l'ancienne et la nouvelle forme : l'Anneau lit les deux versions du contrat 3 tant qu'une appli n'est pas passée.
- **Une appli pilote d'abord** : une charte nouvelle se tient deux semaines en service sur une appli (Projectionniste pour 0.17.0) avant d'aller dans les autres ; ce qu'elle apprend corrige ce document.
- **Contrôles automatiques** (0.17.0) : les tests d'écran vérifient l'ordre du menu, qu'aucune date au format machine ni aucun UUID n'apparaît, un seul bouton plein par bloc ; la CI refuse tout `<button>` écrit hors de `lib/components/ui/`.
- **`/health` dit vrai** (0.17.0) : `fichiers_communs` donne la version de chaque fichier commun (maison, journal, paperless) et s'il a été retouché ; `version_socle` est lu dans le socle recopié, jamais écrit à la main ; une tâche dont la copie de nuit a réussi n'est pas marquée « jamais » (constat du 20/12/2026 : socle annoncé 0.12.0 dans six applis passées en 0.15.0).

## 5. Ce que les conseils ont appris

- Trois onglets partout n'était pas la bonne cible : Millésime en a quatre, carnet six.
- Réécrire le serveur d'un outil qui modifie des fichiers originaux, pour la seule cohérence, ne vaut pas le risque : on peut donner l'habillage et la navigation sans toucher aux adresses qui écrivent (vérification des dates 2.0).
- Les tests gardent les règles ; ils ne gardent pas le chemin entre un clic et l'écriture. Ce chemin se teste à part.
- Une tuile vide (« à venir ») ne se livre pas.

## 6. Partir du socle pour une nouvelle appli

1. Copier ce dépôt, changer `APPLI` (`app/config.py`), le nom affiché, l'icône (`frontend/public/icone.svg`) et la couleur `--app` (`frontend/src/app.css`).
2. Remplacer « Synthèse » par l'écran de travail ou par « À traiter » ; garder « Connexion » (`$lib/services/Services.svelte`, commun) et « Réglages ». Retirer « Composants » et « Documents ». Respecter l'ordre des entrées (§ 1).
3. Déclarer chaque service extérieur dans `SERVICES` (`maison.Services`, voir `app/main.py`) avec un essai léger, puis `maison.monter_services(...)` après la garde ; chaque route qui écrit commence par `exiger_ecriture(...)`.
4. Remplacer les deux réglages de démonstration (`REGLAGES_DEFAUTS`, `REGLAGES_VARIABLES`, `EXCLUS_SAUVEGARDE` dans `app/main.py`, table `NOMS` dans `pages/Reglages.svelte`) par ceux de l'appli ; garder les routes de sauvegarde et de restauration telles quelles (§ 8).
5. N'écrire aucun bouton à la main : seulement le bouton du socle et ses familles (§ 12).
6. Écrire `docs/dossier.md`, `REPRISE.md`, `CHANGELOG.md` (ce dernier est embarqué dans l'image et lu par le bas du rail).

Note : carnet, Millésime et la vérification des dates n'utilisent pas shadcn-svelte (classes écrites à la main, mêmes valeurs). Le socle le garde pour les applis neuves ; les deux façons donnent le même rendu. Depuis 0.17.0, les boutons, eux, viennent tous du socle (constat du 20/12/2026 : carnet n'utilisait jamais le bouton du socle, 204 boutons écrits à la main).

## 7. Écarts relevés le 14/11/2026

Comparaison des applis en service avec ce document. Rien n'est corrigé d'office : chaque écart se tranche à la réouverture de l'appli (un passage au conseil sur les écarts, § 4).

| Appli | Écart | Gravité |
|---|---|---|
| toutes | Le document disait « clair quand l'appareil le demande » ; toutes sont toujours sombres. **Corrigé ici.** | — |
| toutes | Plusieurs ont des adresses à jeton que le § 3.1 ne prévoyait pas. **Règle ajoutée ici.** | — |
| carnet, Sillage, l'Anneau | Trois ors voisins. **Tranché le 14/11/2026** : l'Anneau garde l'or, carnet passe en argent (2.18.2), Sillage en lavande (0.10.1). | — |
| Transhumance | Les demandes de Millésime arrivent dans Migrer, pas dans une tuile « À traiter ». | faible, même raison |
| Sillage | Pas d'« À traiter » ; ce qui attend une décision est la tuile « À vérifier » dans Sillages. Pas de journal des écritures : Sillage n'écrit que dans sa propre base (corrections, récits, hôtes). | conforme à l'esprit (§ 2) |
| l'Anneau | Pas de rail : l'écran d'ouverture est l'anneau lui-même. Pas d'écran « Connexion » à lui ; depuis le 20/11/2026, sa fiche « État » d'une appli montre les fiches de cette appli (contrat 3, avec Vérifier). Pas de mode lecture seule : il n'écrit chez aucun service. | voulu, écrit dans son dossier |
| Millésime | Le refus en lecture seule passe par une exception (`LectureSeule`) au lieu de `exiger_ecriture` : même effet, autre nom. | aucun |
| carnet, Millésime | Noms de variables de couleur propres (`--color-onglet`, `--color-lie`) au lieu de `--app` : même rendu. | aucun ; à harmoniser seulement si l'habillage est refait |
| vérification des dates | Page servie par Flask, sans Svelte : choix du conseil 2.0 (ne pas réécrire un serveur qui modifie des originaux). | voulu |

Ce qui est partout conforme : mot de passe commun et cookie commun (les sept applis), `/health`, Watchtower désactivé pour celles qui écrivent, `REPRISE.md`, `CHANGELOG.md`, `docs/dossier.md`, icône et manifeste, Inter, tests d'écran sur deux tailles.

## 8. Réglages et Restaurer (16/11/2026, contrat de sauvegarde 1 ; écran revu en 0.17.0)

Choix du 16/11/2026 : les **réglages d'usage** (ce qu'on change en se servant de l'appli : un seuil, une heure, une liste d'exclusions) quittent la stack pour l'écran Réglages. La stack ne garde que l'installation : mot de passe, jetons, dossiers, adresses, lecture seule. L'Anneau garde chaque nuit une copie des réglages de chaque appli ; chaque appli sait relire une copie et l'appliquer. Modèle complet dans le socle (0.6.0) : `app/main.py`, `pages/Reglages.svelte`, `tests/test_reglages.py`, `tests/test_ecran.py`.

Choix du 20/12/2026 : un réglage qui concerne **un autre service ou une autre appli** (nom d'album ou de tag dans Immich, webhook de Home Assistant, envoi vers carnet, interrupteur de nuit d'un service, source importée) **va sur la fiche de ce service dans Connexion** (§ 9), même s'il reste un réglage d'usage sauvegardé par l'Anneau. Réglages ne garde que ce qui est propre à l'appli.

### Où vivent les réglages

- Dans l'appli : `maison.Reglages(<données>/reglages.json, defauts, variables)`. Le **type de la valeur par défaut** fixe le type du réglage (oui/non, entier, décimal, liste, texte). Une appli qui a déjà sa table de réglages la garde et l'expose en dictionnaire.
- `variables` donne, pour chaque clé, l'**ancienne variable de la stack** : elle est lue une seule fois, au premier démarrage où la clé manque dans le fichier (reprise), puis plus jamais. Chaque reprise laisse une ligne au journal (le nom de la clé et de la variable, pas la valeur).
- Chaque réglage dit où il s'affiche : dans Réglages (groupe de fonction) ou sur la fiche d'un service de Connexion (`service="immich"`). Un même réglage ne s'affiche **qu'à un seul endroit** (constat du 20/12/2026 : le libellé des scans se saisissait deux fois dans Chambre noire).
- **Une clé de réglage ne se renomme jamais** quand on déplace un réglage (de Réglages vers une fiche, d'un groupe à l'autre) : seul son affichage change. Une clé qu'il faut vraiment renommer garde un alias lu à la restauration, sinon les anciennes sauvegardes deviennent inutiles sans aucun message.
- Changer un réglage ou en restaurer un est **permis en lecture seule** : la lecture seule protège les services extérieurs, pas les réglages de l'appli.

### Écran

Les réglages propres à l'appli sont **regroupés par fonction** (Numériser, Dater, Migrer pour Chambre noire) ou **par moment d'usage** (La nuit, Pendant la soirée…), un bloc par groupe, avec **un seul « Enregistrer » par bloc**. Une même chose ne se règle qu'à un endroit : l'heure de la nuit, son interrupteur général **et les interrupteurs de nuit de chaque service** sont dans un seul bloc « La nuit » de Réglages ; la fiche d'un service dans Connexion n'en montre que l'état (« Passe la nuit : oui »). Viennent ensuite, toujours dans cet ordre :

| Bloc | Contenu |
|---|---|
| **Restaurer les réglages** | Un bouton « Voir les sauvegardes » ; puis la liste des dates gardées par l'Anneau (la plus récente choisie), la liste des différences « valeur actuelle → valeur sauvegardée » avec le nom affiché du réglage, puis « Restaurer ». Anneau injoignable ou rien de sauvegardé : une phrase claire et « Vérifier », jamais une erreur de page. Le geste est journalisé et s'annule depuis le Journal |
| **Journal** | Le journal unique de l'appli (§ 11) |
| **Lignes d'état** | « Données : écriture possible » ou « refusée » (le dossier de données) ; « Écriture : permise » ou « lecture seule » (sans nom de variable). Plus de bloc « Dossier de données » ni de bouton « Écrire le fichier témoin » (0.17.0) : l'appli essaie d'écrire dans son dossier au démarrage puis toutes les heures ; un refus devient une alerte dans À traiter, qu'on ne peut pas accepter |
| **Version et déconnexion** | La version, cliquable vers le changelog (sur iPhone ; sur PC elle est aussi en bas du rail), puis « Se déconnecter » |

### Routes

| Route | Porte | Réponse |
|---|---|---|
| `GET /api/reglages` | session | `{"reglages": {…}}` |
| `PUT /api/reglages` | session | `{clé: valeur}` ; clés inconnues ignorées ; mauvais type → **400** avec un message clair, rien n'est changé |
| `GET /externe/sauvegarde` | **jeton commun** (`MAISON_JETON`, ou `MAISON_JETON_ANCIEN` pendant un changement) ; `MAISON_JETON` vide → **404** (porte fermée) ; mauvais jeton → 401. La session ne suffit pas | `maison.sauvegarde("<nom du dépôt>", __version__, reglages, exclus=…)` |
| `GET /api/restaurer` | session | `{"dates": ["AAAA-MM-JJ", …]}` |
| `GET /api/restaurer?le=AAAA-MM-JJ` | session | `{"le", "version", "differences": [{"cle", "actuel", "sauve"}]}` |
| `POST /api/restaurer` `{"le": …}` | session | applique les différences, une ligne au journal ; `{"le", "appliques", "ignores", "reglages"}` |
| `GET /api/changelog` (0.17.0) | session | `{"version", "versions": [{"version", "date", "texte"}]}` : les **10 dernières versions** du `CHANGELOG.md` embarqué dans l'image (`COPY CHANGELOG.md` dans le Dockerfile, vérifié par un test). Le texte est rendu par un composant du socle qui nettoie le Markdown, jamais par `{@html}` brut |

Le middleware de session ne garde que `/api/…` : `/externe/…` vérifie son jeton dans la route. Les erreurs de l'Anneau deviennent 404 (aucune sauvegarde ce jour-là) ou 503 (« L'Anneau ne répond pas »). Une valeur sauvegardée qui n'a plus le bon type (réglage changé de type entre deux versions) est ignorée et nommée, les autres s'appliquent.

### Contrat de sauvegarde 1

```
{"contrat": 1, "appli": "<nom du dépôt>", "version": "X.Y.Z", "le": "<date ISO avec fuseau>",
 "reglages": {<réglages d'usage publics>}}
```

- **Jamais de secret** : `maison.est_secret()` écarte tout nom qui contient un mot de secret (password, jeton, token, cle, key, code, webhook, user, email…) ; elle se trompe exprès dans le sens prudent (`boucle`, `max_articles` sont aussi écartés : choisir un autre nom de clé).
- **Exclusions explicites** : `EXCLUS_SAUVEGARDE`, une liste écrite même vide, pour un réglage qui contient un chemin personnel, un nom de proche, une adresse.
- Ni variable de la stack, ni chemin de dossier, ni valeur dérivée : seulement ce que l'utilisateur règle.
- L'Anneau lit `GET /externe/sauvegarde` chaque nuit et rend `GET /externe/sauvegardes/<appli>[?le=…]` ; l'appli le lit par `maison.lire_sauvegarde(appli, le)`. Pas de notification Home Assistant : un échec de collecte se voit dans la tuile « À traiter » de l'Anneau.
- L'Anneau garde **les 7 derniers jours** (seulement les applis dont les réglages diffèrent de leur dernière copie gardée), **plus une copie complète du mois, du trimestre et de l'année** (10 au plus ; choix du 20/12/2026). La copie complète est faite au **premier passage réussi** de la période (pas un jour fixe), et une seule copie sert quand mois, trimestre et année commencent le même jour. « Restaurer » prend la sauvegarde la plus récente qui contient l'appli ; la liste des dates d'une appli ne montre que celles qui la contiennent.

### Déploiement en deux temps

1. Nouvelle image **avec la stack actuelle** : au premier démarrage, chaque réglage est repris de son ancienne variable. Vérifier l'écran Réglages.
2. Nouvelle stack **sans les anciennes lignes** de réglage. Retirer une ligne avant le premier démarrage ferait perdre sa valeur (le réglage prendrait sa valeur par défaut).

### Heures de la copie de nuit (0.18.0)

`maison.planifier_copie` copie les bases de chaque appli à **son** heure de Paris (`maison.HEURES_COPIE`), pour qu'elles ne copient pas toutes en même temps. Une nouvelle appli y inscrit la sienne (multiple de 5 minutes, libre) et n'écrit aucune heure chez elle. Absente de la grille, elle reçoit une heure calculée sur son nom (`maison.heure_copie`), entre 01:01 et 02:59, jamais un multiple de 5.

| Heure | Ce qui tourne |
|---|---|
| 00:30 | export de Paperless (tâche DSM) |
| 00:50 | Racines |
| 01:00 à 02:20, toutes les 10 min | carnet, Gazette, Douze points, Sillage, Millésime, Transhumance, Chambre noire, Comptoir, Scriptorium |
| 02:25 | Dîme |
| 02:30 | l'Anneau (et l'export de l'arbre par Racines) |
| 02:35 | Projectionniste |
| 02:40 | Kit d'urgence |
| 02:45 | Registre |
| 02:50 | Bastide |
| 02:55 | Bac à sable |
| 03:00 | nuit de carnet, calcul de Bobine |
| 03:10 | purge des Journaux |
| 03:30 | collecte des sauvegardes par l'Anneau |
| 05:00 | Watchtower |

L'heure d'Hyper Backup n'est écrite nulle part : à relever ; une copie faite après son passage ne part que la nuit suivante.

## 9. Fiches « Connexion » (20/11/2026, contrat 3 ; revu en 0.17.0)

Choix du 20/11/2026 (dossier et conseil « fiches Connexion ») : le même écran dans toutes les applis, au format de Douze points 1.8.0.

- **Forme** : une fiche par service extérieur : point et état en mots (Répond, Ne répond pas, Relié, Pas relié, En attente), **Ce qui est lu**, **Ce qui est écrit**, « Pour le relier, dans la stack » s'il n'est pas relié, âge du dernier essai. **De 1 à 3 services : fiches dépliées ; à partir de 4 : tuiles à voyant, la fiche s'ouvre dessous au toucher.** Gestes : **Vérifier** (ne teste que ce service, essai léger sans écriture ni coût) et au plus un geste qui écrit (Synchroniser, Envoyer…).
- **En attente** (0.18.0, état `attente`) : rien n'est en panne, l'appli attend l'autre (c'est elle qui vient lire, ou elle n'a pas encore publié une donnée : Bastide attend les taux de Dîme). Voyant **gris**, mot **« En attente »**, **jamais rouge**, et **une phrase dit quoi** (dans `detail`). Côté serveur : `ajouter(…, attente=phrase ou fonction rendant une phrase ou None)`. Elle l'emporte sur le résultat de l'essai : rendre None dès qu'il n'y a plus rien à attendre, ou quand une panne doit se voir. Sans effet sur un service pas relié. Contrat 3 inchangé ; un Anneau qui ne connaît pas l'état le montre « Relié », en gris, avec la phrase.
- **Un service = une fiche** (0.17.0) : jamais deux fiches pour le même service (constats du 20/12/2026 : quatre fiches Immich dans Chambre noire, Connexion et Outils en double dans carnet). Les différentes clés ou parties d'un service (visages, clé de Migrer, reconnaissance) sont des sections de sa fiche.
- **Réglages du lien** (0.17.0) : la fiche porte les réglages propres à ce lien (§ 8) : noms d'albums et de tags, webhook (jamais renvoyé, § 3.9), envois et renvois, avec un « Enregistrer » sur la fiche ; l'interrupteur de nuit du service reste dans le bloc « La nuit » de Réglages. Côté serveur, paramètre `reglages_lien=` (le mot `reglage` désigne déjà la variable de la stack).
- **Source importée** (0.17.0) : un fichier importé n'est pas un service qui répond (Banque d'inspiration et Top 5 culturel de Gazette, Sources officielles de Dîme, Import et réseaux de carnet). Sa fiche montre le **contenu** (nombre d'éléments, années couvertes), la **date** de l'import, les gestes **Importer** ou **Mettre à jour**, **Exporter**, et **Supprimer** maintenu (§ 12) ; jamais « Vérifier ».
- **Le dossier de données n'est pas un service** : c'est une ligne d'état de Réglages (§ 8).
- **Serveur** : `SERVICES = maison.Services(APPLI)` puis `SERVICES.ajouter(id, nom, lit=…, ecrit=…, regle=…, reglage=…, essai=…, genre=…, cible=…, geste=…, derniere_ecriture=…)` ; `maison.monter_services(app, SERVICES, session_ok)` **après** la garde. `id` vient de la liste fermée du coffre (immich, carnet, home-assistant, icloud…). `genre="source"` pour une source importée, avec `contenu=` (phrase : nombre d'éléments, années) et `importe_le=` (date ISO, ou None : « rien d'importé ») ; état `importe` ou `vide`, jamais d'essai (0.17.1). `reglages_lien=[(clé, nom affiché)]` : la fiche publie `reglages: [{cle, nom}]`, jamais les valeurs (0.17.1). Ces champs s'ajoutent au contrat 3 sans le changer : l'Anneau ≥ 0.25.0 les lit, un plus ancien les ignore.
- **Essai léger, par règle** : une lecture courte (version, état) ; jamais d'écriture, d'appel payant ni de réveil (un PC en veille donne « ne répond pas »). Au plus un essai toutes les 30 s par service ; arrêté au bout de 8 s. `maison.essai_http(adresse)` sert pour les services HTTP.
- **Le GET ne lance aucun essai** : il rend le dernier résultat et son âge (`verifie_le`). Un geste de l'appli qui vient de joindre le service le note (`SERVICES.noter(id, ok, phrase)`).
- **Détail nettoyé** : secrets, adresses et hôtes retirés, une ligne, 160 caractères.
- **Accès** : la session de l'appli, ou `ANNEAU_CLE` (clé de lecture de l'Anneau, n'ouvre que ces deux routes). `MAISON_JETON` n'ouvre pas les fiches.
- **Interface** : `$lib/services/Services.svelte` (écran) et `FicheService.svelte` (fiche), recopiés et signés par `tools/diffuser_maison.py` ; le test de chaque appli recalcule l'empreinte (`maison.empreinte_interface`). L'appli passe `ongeste(service, geste)` pour son geste qui écrit. Classes Tailwind sur les jetons communs (`card`, `border`, `muted-foreground`, `primary`, `destructive`, `input`) et `.titre`, `.etiquette`.
- **Bac à sable** : `maison.Services(APPLI, simule=True)` : bandeau « Simulé » sur ses fiches.
- **Guide** (0.11.0) : un service qu'on allume et répare soi-même (PC de calcul, IA du PC) porte `guide={reglages, allumer, pannes, une_fois, terminal, note}`, au format de la fiche « IA du PC » de Gazette. Rien de secret : le guide s'affiche aussi dans l'Anneau.

## 10. « À traiter » lu par l'Anneau (13/12/2026, contrat 4, socle 0.12.0)

Choix de Julien : une icône « À traiter » au centre de l'anneau ouvre un écran de l'Anneau qui reprend **chaque tuile** de chaque appli qui a quelque chose à traiter (groupées par appli, celles de l'Anneau en premier) ; un toucher ouvre l'appli **dans un nouvel onglet, sur cette tuile**.

- **Serveur** : `A_TRAITER = maison.monter_a_traiter(app, calcul, session_ok, lien="#/a-traiter")`, appelé après la garde comme `monter_services`. `calcul()` rend `[{"id", "nom", "nombre"}]` : le **même** calcul que l'écran (pas un second), des nombres et des libellés génériques (« Doublons », jamais un nom de personne). Une tuile à 0 peut être rendue : l'Anneau ne la montre pas. Après un geste qui change l'« À traiter », `A_TRAITER.oublier()` (sinon l'Anneau voit l'ancien nombre jusqu'à une minute).
- **Route** : `GET /api/maison/a-traiter` (session ou `ANNEAU_CLE`, jamais le jeton commun) → `{contrat: 1, lien, tuiles: [{id, nom, nombre, lien}], total, le}` ; calcul gardé 60 s, réponse au plus en 8 s (sinon l'ancien résultat, ou `erreur`).
- **Écran** : chaque tuile porte `id="<id>"` (le même que dans le calcul) ; l'écran « À traiter » contient `<AllerALaTuile pret={donnees != null} />` (`$lib/services/AllerALaTuile.svelte`, commun et signé) : `#/a-traiter?tuile=<id>` défile jusqu'à la tuile et la met en avant. Le routeur de l'appli doit ignorer ce qui suit « ? » dans l'adresse.
- `lien` : la route de l'écran « À traiter » de l'appli si ce n'est pas `#/a-traiter` (par exemple `#/traiter`).
- **Avertissement accepté** (0.17.0) : une tuile d'avertissement porte « J'accepte » ; l'avertissement sort d'À traiter (et donc de l'Anneau) tant que sa cause ne change pas, et l'acceptation est écrite au Journal. L'appli garde une **empreinte HMAC** de la cause (clé secrète de l'appli), jamais la valeur ni un hachage simple, qu'on pourrait retrouver pour un mot de passe court. Une alerte de données (§ 8) ne s'accepte pas.
- **Tuile passée à 0** : un lien de l'Anneau vers une tuile qui ne s'affiche plus montre « Plus rien ici » sur l'écran À traiter.

## 11. Usages communs (20/12/2026, socle 0.17.0)

Revue des écrans de toutes les applis avec Julien : une même tâche se fait de la même façon partout.

| Usage | Règle |
|---|---|
| **Journal** | Un seul historique par appli, nommé **« Journal »**, dans Réglages, servi par le module commun **`app/journal.py`** (signé, livré dans le socle avant toute recopie). Chaque ligne garde la **valeur d'avant et d'après**, son **origine** (geste à l'écran, tâche automatique, autre appli ou Home Assistant par jeton) et, pour un lot de nuit, le **geste qui la regroupe**. **« Annuler »** sur chaque ligne ou chaque geste qui peut s'annuler, **seulement si la valeur n'a pas changé depuis** (sinon refus expliqué). **Quand annuler efface une donnée** (la valeur n'existait pas avant : carnet, une date ajoutée dans iCloud), l'appli le dit à l'écriture (`journal.ecrire(…, maintenir=True)`) et « Annuler » devient un **appui maintenu** (`BoutonMaintenu`, § 12), y compris « Annuler les N lignes » d'un geste qui en contient une (0.18.0). En lecture seule, l'annulation d'un réglage reste permise (§ 8) ; celle d'une écriture chez un service est refusée par son annuleur. Filtre par origine ; pas de « Fait par toi » (le mot de passe est commun à plusieurs personnes de la maison). Pages de 50 lignes, durée de conservation réglée par l'appli. Y vont : les écritures chez les services, les écritures faites seules la nuit, les exports, les acceptations d'avertissement, les restaurations, les suppressions. Le détail technique d'une ligne est dans un « Détail » replié. **Migration sans perte** : chaque appli reprend son ancien historique (carnet « Écritures », Racines « Gestes », Registre, Projectionniste…) et marque « non annulable » ce qui ne peut plus l'être. Aucun autre écran ne s'appelle « Journal » : Gazette appelle ce qu'elle fabrique une **« publication »** |
| **Dates** | **« 20 déc. 2026 »**, avec l'heure **« 20 déc. 2026, 11:06 »**, par deux fonctions communes et testées du socle (`dateCourte`, `dateHeure`), jamais par `Intl` appelé à la main. Le relatif (« il y a 15 s ») sert seulement à l'état d'un service ou d'une vérification de moins d'un jour. Jamais de date au format machine (`2026-12-05`) ni courte (`30/11/26`) à l'écran. Une durée de séjour se compte **en nuits** à l'écran ; ce que lisent Home Assistant et Gazette ne change pas sans avoir vérifié qui le lit |
| **Noms des gestes** | **Vérifier** (tester un service), **Annuler** (défaire une écriture), **Enregistrer** (garder un réglage), **Ignorer** (écarter une question pour de bon), **Passer** (la remettre à plus tard), **Voir les sauvegardes** (restaurer). « Ouvrir dans <service> » pour aller dans une autre appli ou un service, avec l'icône de lien sortant, dans un nouvel onglet |
| **Noms techniques** | **Jamais à l'écran** : ni nom de variable de la stack, ni identifiant (UUID, `calendar.…`, identifiant IMDb, empreinte, `emploi_domicile__jardinage`), ni message brut d'un outil. Une phrase en mots du quotidien à la place ; le détail technique va dans le « Détail » replié de la ligne du Journal. **Deux exceptions** : la fiche Connexion d'un service non relié dit quelle variable mettre dans la stack (« Pour le relier, dans la stack »), et le changelog peut nommer une variable |
| **Lecture seule** | Une ligne d'état dans Réglages (§ 8), sans nom de variable. Un geste refusé en lecture seule le dit d'une phrase sous le bouton |
| **Un nom = une chose** | Un même mot ne désigne pas deux choses dans la maison (« Chambres » de Sillage et de Registre ; « journal » de Gazette, devenu « publication ») |
| **Photos d'Immich** | Une photo qui vient d'Immich s'ouvre **dans Immich**, sur cette photo, dans un nouvel onglet. L'adresse d'Immich se lit dans la stack, jamais écrite dans le code |
| **Ouvrir un élément** | Toute ligne d'une liste s'ouvre sur sa fiche dans l'appli ; la fiche porte un lien « Ouvrir dans <service> » vers son origine |
| **Retour après un geste** | Le bouton lui-même montre le résultat (§ 12) ; une erreur reste affichée sous lui jusqu'au geste suivant |
| **Relancer un échec** | Sur la ligne de l'échec, avec le geste qui convient à sa cause (Relancer, Relancer avec plus de temps, Retélécharger…), jamais seulement « tout relancer » |

## 12. Boutons (20/12/2026, socle 0.17.0)

Un seul composant de bouton, celui du socle (`lib/components/ui/button`), et un seul composant d'appui maintenu (`BoutonMaintenu`), tous deux **signés** comme `Services.svelte`. Plus de bouton écrit à la main, plus de variante inventée (`plein`, `statut`, `nb`…), plus de `confirm()` du navigateur.

| Règle | Détail |
|---|---|
| **Familles** | La couleur dit le **type de geste** : **Valider** en vert, **Relancer** en orange, **Supprimer** en rouge, les autres neutres. Le **pourtour** du bouton prend la couleur de l'appli. Valider se reconnaît aussi à son **icône coche et à son fond plein**, pour ne pas se confondre avec une appli verte (Gazette, Registre, Dîme). Un seul bouton plein par bloc |
| **Pas de bouton plein grisé** | Un bouton qui attend une modification (« Enregistrer ») est en **pourtour seul** tant que rien n'a changé, et devient plein dès qu'il y a quelque chose à enregistrer |
| **Supprimer** | Vaut pour **tout geste qui efface** (Supprimer, Vider, Tout vider, Retirer, Remettre à zéro). **Sur PC** : icône corbeille (ou bouton rouge) à **maintenir 1,5 s**, un anneau rouge se remplit ; relâché trop tôt, rien n'est supprimé ; au clavier, Espace ou Entrée maintenus (répétition ignorée). **Sur iPhone** (écran tactile) : un bouton **« Supprimer »**, puis un bouton **« Valider »** qui apparaît à sa place 5 s et **ignore toute activation pendant ses 600 premières millisecondes** (double toucher, double clic, touche maintenue). Le lecteur d'écran prend toujours la forme en deux temps. La corbeille n'affiche jamais son nom par appui long. La suppression est journalisée et s'annule quand c'est possible |
| **Geste long** | La nuit, une analyse, un envoi : bouton en pilule dont le fond se **remplit de gauche à droite**, l'icône devient une roue puis une **coche « Fait »**, et le bouton revient à son état de repos après quelques secondes. La barre montre la **vraie progression quand le serveur la connaît** (pourcentage, étape, temps restant) ; **sinon elle défile, sans chiffre**. Jamais de faux pourcentage. Échec : le bouton passe en rouge avec la raison dessous et propose « Relancer » |
| **Ligne de liste** | Au plus **3 icônes** de geste, puis un menu ⋯. Chaque icône a une zone de toucher de 44 px (icône dessinée en 32 px). Le nom de l'icône est son `aria-label` et son info-bulle |
| **Dépliement** | **À la souris et au clavier seulement** (`@media (hover: hover)` et `:focus-visible`) : l'icône survolée **depuis 400 ms** (au clavier : dès le focus) se déplie en bouton avec son nom, **vers l'extérieur de la rangée**, et passe par-dessus sans déplacer ses voisines ; la souris ne tombe donc jamais sur une autre icône. Le geste qui efface est toujours le dernier de la rangée et ne se déplie que vers le bord. Au toucher, rien ne se déplie |
| **Boutons à bascule** (0.17.9) | Un bouton qu'on active et désactive (`aria-pressed`) : **choisi** = fond plein de la couleur de l'appli, texte et icône sombres ; **pas choisi** = fond sombre, pourtour, texte et icône de la couleur de l'appli ; survol et focus visibles. Un bouton à bascule choisi ne compte pas parmi les boutons pleins du bloc (c'est un état, pas un geste). Une liste déroulante n'est pas une bascule. Une appli qui garde son propre style le dit par `data-selection="propre"` sur le bouton (la règle du socle l'emporte sinon sur les utilitaires `aria-pressed:` de l'appli) |
| **Taille** | Une hauteur de bouton pour toute l'appli (40 px sur PC, 44 px sur iPhone) |

## 13. Écarts relevés le 20/12/2026

Revue des écrans de toutes les applis avec Julien, puis par Claude sur les serveurs de démonstration et en direct. Le détail (remarques par appli, incohérences, chantiers à part) est dans le bilan « Revue des écrans — bilan du 20 décembre 2026 » et dans le coffre. Comme au § 7, rien n'est corrigé d'office : chaque appli reçoit le socle 0.17.0 par un lot à elle, avec ses remarques propres.

Ce qui manque partout ou presque : la version dans le rail, l'icône de l'appli, l'ordre des entrées (seules carnet, Kit d'urgence et Chambre noire mettent À traiter en premier), `Attente`, `Champ` et `Vide` hors de Racines, le Journal unique, le bouton du socle.

**Ordre de mise en œuvre** (Conseil du 20/12/2026) : la charte est adoptée entière, et livrée composant par composant.

1. **Lot 0, socle et Anneau** : secrets jamais renvoyés (§ 3.9), `maison.Journal`, `/health` juste, `BoutonMaintenu` et bouton signés, dates communes, `Repliable` revu, contrôles de CI ; l'Anneau lit l'ancien et le nouveau contrat 3, et garde ses sauvegardes selon le § 8.
2. **Pilote : Projectionniste**, en entier, deux semaines en service ; ce document est corrigé de ce qu'il apprend.
3. **Une appli par lot**, chaque lot dans cet ordre : secrets, puis Journal et sa migration, puis composants, puis boutons et mise en page en dernier ; carnet et Racines en dernier.
4. Bac à sable mis à jour à la fin.

## 14. Parcours en frise (22/12/2026, socle 0.19.0)

Pour un travail qui suit des étapes dans l'année (Dîme : une année de revenus ; Bastide : l'année d'un bien loué), un seul composant : `FriseEtapes` (`lib/components/FriseEtapes.svelte`, types et mots dans `lib/frise.ts`), signé et diffusé par `tools/diffuser_maison.py --composants`. Chaque appli recalcule les deux empreintes dans un test (SHA-256, 16 caractères, de tout ce qui précède la marque, fins de ligne finales retirées).

**Il dessine, il ne calcule pas.** L'appli donne des étapes prêtes : `{id, nom, statut, date, confiance, detail, force, retiree}`, l'étape ouverte (`ouverte`, à garder dans l'adresse), l'étape en cours (`courante`, car elle dépend des dates d'ouverture ; sans elle, la première « en cours », puis « il manque », « à venir », « date passée » ; `null` : aucune), `onchoisir(id)`, `titre` et le contenu du panneau (`panneau(etape)`).

| Statut | Mot à l'écran | Dessin |
|---|---|---|
| `fait` | Fait | coche, couleur de l'appli |
| `en_cours` | En cours | anneau, couleur de l'appli |
| `manque` | Il manque quelque chose | point orange |
| `a_venir` | À venir | cercle neutre |
| `sans_objet` | Sans objet | tiret gris, nom grisé |
| `date_passee` | Date passée | point rouge |

- **Une couleur = un sens** : couleur de l'appli, fait ou en cours ; **orange**, à toi d'agir ou de vérifier ; **rouge**, trop tard ou bloquant ; vert, vérifié sur papier ou sur règle ; gris, rappel ou sans objet. Le statut est **toujours dit en mots**.
- **La confiance d'une date** (`confiance`, une par date) **ne prend pas de couleur** : orange et rouge restent réservés aux statuts. Elle s'écrit en petit texte neutre à côté de la date : « date provisoire » (`orange`), « date non vérifiée » (`rouge`) ; une date vérifiée (`vert`) n'ajoute rien. `date: null` : « date non publiée », en texte neutre ; `date` absente : l'étape n'a pas de date. Une date non publiée ne passe jamais en « date passée » (à l'appli de le tenir). On n'invente jamais une date.
- **Confirmation à la main** : « confirmé à la main le … » (`force`) ; tombée : « confirmation retirée le … : les données ont changé » (`retiree`).
- **Étape en cours** : une étape en « date passée » ne masque jamais la suite.
- **PC (900 px et plus)** : frise à gauche, panneau à droite ; plus étroit, le panneau dessous. Liste ordonnée, `aria-current="step"` sur l'étape en cours ; l'étape ouverte porte un liseré à la couleur de l'appli ; flèches, Début, Fin, Entrée.
- **Années** : toujours en clair (« Revenus 2026, à déclarer en 2027 »), jamais « N », « N+1 » ni « année fiscale » seuls.
- **iPhone, consultation sans écriture** (`lectureSeule`) : l'étape en cours et la suivante (ni faite ni sans objet), aucun bouton, aucun panneau. L'écran iPhone d'une appli à parcours n'a ni saisie ni `POST` en arrière-plan ; l'appli le prouve par un test réseau (le composant seul ne peut pas le garantir).
