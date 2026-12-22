# Ce que les applis ont appris au socle

Journal de ce qui a été construit, cassé et corrigé en partant du socle (novembre 2026, complété le 14/11), écrit pour qu'une nouvelle session puisse repartir d'ici et refaire une appli sans retomber dans les mêmes trous.

Tout est générique ou anonymisé : aucune adresse, aucun nom, aucune liste réelle de services. Les exemples d'adresses sont en `192.0.2.x` (plage réservée à la documentation). Le format visuel et la méthode sont dans [`format.md`](format.md) ; ce document les complète, il ne les répète pas.

## 1. La méthode, telle qu'elle a servi

1. **Grill** : des questions à choix, par tours, jusqu'à ce qu'il n'y ait plus rien de supposé. Les faits se cherchent (sonde, lecture du code), seules les décisions se demandent.
2. **Dossier en six sections** : besoin, technique, parcours des écrans, design, schéma de données, plan. Les décisions prises après coup s'ajoutent en fin de dossier, datées, sans réécrire le reste.
3. **Conseil** : cinq avis indépendants, relecture croisée anonyme, synthèse. Deux passages pour une grosse appli. Ce qui en sort le plus souvent : un périmètre plus petit, et une première version en lecture seule.
4. **Maquette avant le code** quand l'écran est le cœur de l'appli : plusieurs variantes à comparer, sur PC et sur téléphone, avec des états inventés.
5. **Sonde en lecture seule** sur les vraies données avant de figer la conception. Une première version en lecture seule peut tenir lieu de sonde.
6. **Code par étapes livrables**, chacune testée et publiée.
7. `REPRISE.md` et `CHANGELOG.md` tenus dans le même commit que le code. `REPRISE.md` dit toujours ce qui n'a **jamais été essayé sur la vraie installation**.

Règles qui ont évité des dégâts :

- Une appli qui écrit dans de vraies données a un mode lecture seule, un journal de ses écritures, et pas de mise à jour automatique.
- Une suppression définitive se confirme, se fait par lots, et montre son avancement.
- Un outil qui ne fait que lire n'a aucune fonction qui écrit, et un test le prouve (voir § 6).
- Dans les rapports et les journaux : pas de nom de personne.

## 2. Partir du socle : ce qu'il faut changer

Copier les fichiers suivis par git, sans la documentation ni les tests du socle :

```
cd socle && git ls-files | grep -v -E '^(docs/|README.md|REPRISE.md|\.gitignore|tests/|tools/)' | tar cf - -T - | (cd ../nouvelle-appli && tar xf -)
```

Puis renommer, partout où le mot « socle » ou le préfixe `APP_` apparaît :

| Fichier | Ce qui change |
|---|---|
| `app/config.py` | nom de l'appli, préfixe des variables propres (`MONAPPLI_DATA`, `MONAPPLI_LECTURE_SEULE`…) ; le mot de passe est `MAISON_PASSWORD`, commun (`maison.mot_de_passe()`) ; les réglages d'usage vont dans `REGLAGES_DEFAUTS` (`app/main.py`), pas dans une variable |
| `app/__init__.py` | version |
| `Dockerfile` | étiquettes, variables, port exposé, port du contrôle de santé |
| `entrypoint.sh` | variables et port ; garder le refus de root (`/data` à root : arrêt avec le remède, `MAISON_ROOT_ACCEPTE=oui` en dépannage) |
| `docker-compose.yml`, `.env.example` | nom du service, image, port, variables ; aucune vraie valeur |
| `.github/workflows/docker.yml` | nom de l'image |
| `frontend/index.html`, `public/manifest.webmanifest` | titre, nom sur l'écran d'accueil |
| `frontend/public/icone.svg` et ses deux PNG | l'icône de l'appli |
| `frontend/src/app.css` | les deux valeurs de `--app` (sombre, clair) et `--app-contraste` |
| `frontend/package.json` | nom, version ; retirer les bibliothèques de graphique si l'appli n'en trace pas |
| `frontend/src/App.svelte`, `pages/Connexion.svelte`, `pages/Reglages.svelte` | nom affiché, entrées de navigation (l'écran « Connexion » est commun : `$lib/services/`, ne pas le retoucher) |

Pièges vus en le faisant :

- **Deux écrans portent presque le même nom** : `pages/Connexion.svelte` est la page du mot de passe, l'écran « Connexion » (les services extérieurs) est `$lib/services/Services.svelte` depuis le socle 0.10.0 (avant : `pages/Services.svelte`, encore dans les applis pas encore passées au contrat 3).
- **La version est écrite à plusieurs endroits** (`app/__init__.py`, `package.json`, parfois un test d'écran qui lit « Appli 0.1.0 », parfois le README). Les chercher tous avant de publier.
- **Les PNG de l'icône** se régénèrent depuis le SVG avec le navigateur des tests (capture à 180 et 512 pixels, fond transparent).
- **Les bibliothèques de graphique pèsent lourd** : les retirer divise le poids de l'interface par trois ou quatre.
- **Un choix de port** se vérifie contre la liste des ports déjà pris dans la stack.

## 3. Connexion

**Le mot de passe.** Une seule variable, douze caractères au moins ; sinon le conteneur s'arrête au démarrage avec un message clair dans ses journaux. Toutes les applis de la maison reçoivent la même valeur.

**La session.** Un cookie signé (HMAC du mot de passe), `HttpOnly`, `SameSite=Strict`, trente jours ; `Secure` quand la page est en https (directe, `X-Forwarded-Proto` d'un relais comme Tailscale Serve, ou origine de la page : `auth.en_https`, 0.8.1). Une « génération » écrite dans le dossier de données : « Se déconnecter » l'augmente et invalide tous les cookies émis avant. Changer le mot de passe déconnecte tout le monde. Délai avant réponse à chaque essai, allongé après cinq échecs.

**La garde.** Un seul filtre : toute route `/api/…` demande la session, sauf la liste courte des routes publiques. `/health` est public et ne dit que « ok » et la version. Les réponses d'API portent `Cache-Control: no-store`, **sauf les images**, à qui on laisse un cache privé (sinon chaque vignette est retéléchargée à chaque affichage).

**La connexion commune (0.3.0).** Le portail de la maison pose à sa connexion un second cookie, `maison_session`, que chaque appli accepte :

```
valeur = "<génération>.<expiration en secondes>.<HMAC-SHA256(clé, "génération.expiration")>"   (0.8.0, 18/11/2026)
clé    = PBKDF2-SHA256(mot de passe commun, sel "maison-session|", 200 000 tours)              (0.7.0, 17/11/2026)
```

- Le navigateur envoie un cookie à **tous les ports d'un même hôte** : c'est ce qui permet à un cookie posé par une appli d'être lu par les autres.
- Il porte la **génération commune**, tenue par le portail (sa génération des sessions) et publiée dans son annuaire (`/externe/services`, champ `generation_commune`). « Se déconnecter » dans le portail l'augmente ; chaque appli la relit au plus toutes les minutes (`maison.generation_commune()`, sans jamais faire attendre une requête) et refuse un cookie commun d'une autre génération. Portail injoignable (génération inconnue) : le cookie est accepté, pour ne rien bloquer. Sinon il vaut trente jours, ou jusqu'au changement du mot de passe. « Se déconnecter » dans une autre appli le retire seulement de ce navigateur.
- Une appli qui a un autre mot de passe le refuse, simplement, et demande le sien.
- Dans le socle : `Sessions.connecte(cookies)` (cookie de l'appli **ou** cookie commun), `Sessions.creer_commun()` pour l'appli qui le pose. Seul le portail le pose.
- Cela ne vaut que pour les applis maison. Un service qui a ses propres comptes ne peut être ouvert d'office que si le portail garde ses identifiants (refusé) ou par un fournisseur d'identité (chantier à part).

**Le piège du cookie dans un cadre.** Une appli affichée dans le cadre d'une autre page ne reçoit son cookie que si les deux sont « du même site », c'est-à-dire servies par le **même hôte** (le port ne compte pas). Symptôme : le mot de passe est accepté, puis la page de connexion revient, ou le service répond « non autorisé ». Cause vue : le portail ouvert par un nom ou une adresse (réseau privé), les services donnés par une autre (adresse locale). Remède : donner au navigateur les services sous l'hôte par lequel le portail est lui-même ouvert, port gardé. En HTTPS, il faut une adresse HTTPS par service.

## 4. Afficher une appli dans une autre (le cadre)

- **Qui refuse.** Un service interdit le cadre par l'en-tête `X-Frame-Options` (toute valeur) ou par `Content-Security-Policy: frame-ancestors` (sauf `*`). Le navigateur ne permet pas à la page de le savoir : c'est le **serveur** du portail qui lit les en-têtes de la page d'accueil du service, en suivant ses renvois, et décide. Relire de temps en temps, et à chaque rechargement de la configuration.
- **Trois états dans la configuration**, pas deux : forcer le cadre, l'interdire, ou laisser essayer (le défaut). Quand le cadre est refusé, l'écran dit pourquoi et propose d'ouvrir à côté.
- **Ouvrir à côté** : `window.open(adresse, 'nom-stable')` réutilise toujours la même fenêtre pour un service ; les onglets ne se multiplient pas.
- **Le bouton du milieu** ouvre un nouvel onglet : écouter `auxclick` (bouton 1), et annuler `mousedown` du même bouton, sinon le navigateur lance son défilement automatique.
- **Contenu mixte.** Une page en HTTPS ne peut pas afficher un cadre en HTTP : le prévoir, et le dire à l'écran plutôt que montrer un cadre blanc.
- **Ce que le cadre laisse passer.** Sans `allow="camera; fullscreen; clipboard-write"`, une appli qui utilise l'appareil photo s'affiche mais ne peut pas s'en servir. La caméra en direct demande en plus que **toute la chaîne** soit en HTTPS, la page qui contient le cadre comprise.
- **Un service éteint exprès** ou en panne ne s'affiche pas dans un cadre vide : montrer son état.
- **Certains services se comportent mal dans un cadre** sans l'interdire (page figée). Garder la possibilité de les sortir du cadre à la main.

## 5. Écran : ce que le téléphone a montré

- **Texte courbe et transparence.** Sur le navigateur du téléphone, un texte posé sur un chemin (`textPath`) rendu avec `opacity` est rogné à sa boîte : les grandes boucles d'une écriture cursive y perdent un morceau. Assombrir par la couleur (`fill`), pas par `opacity`. Même prudence avec `filter` sur ce genre de texte.
- **Mesurer un texte** (pour l'ajuster à un arc) se fait après `document.fonts.ready`, et se refait quand la police arrive.
- **Polices** : les embarquer (paquets de polices), ne pas compter sur un service de polices en ligne, injoignable en développement et inutile sur un réseau fermé.
- **Hauteur** : `100dvh`, et les marges de sécurité (`env(safe-area-inset-*)`) sur tout ce qui touche un bord.
- **Navigation** : rail à gauche sur PC, pilule d'icônes en bas sur téléphone, mêmes entrées dans le même ordre.
- **Deux mises en page pour un même moment** valent mieux qu'une mise en page qui se déforme : sur téléphone, ce qui est en panne passe avant le décor.
- **Animations** : toutes coupées par `prefers-reduced-motion`.
- **Une règle CSS écrite deux fois** : la seconde gagne en silence. Modifier le bloc d'origine, ne pas en ajouter un plus bas.
- **Noms** : première lettre en majuscule, jamais tout en capitales.
- **Garder l'écran allumé** (l'API Wake Lock du navigateur, pour un écran de recette ou de cuisine) ne marche qu'en **HTTPS** : ouverte en http (par Tailscale, par exemple), l'appli ne peut pas l'obtenir. Le dire à l'écran plutôt que bricoler un repli (une vidéo muette en boucle) ; pour l'appareil qui en a besoin, une adresse HTTPS (Tailscale Serve).
- **Carte du monde embarquée** (world-atlas, 110 m) : quelques pays n'ont pas d'identifiant. Une boucle Svelte indexée par l'identifiant plante (« each_key_duplicate ») : indexer par le rang.

## 6. Parler à un service extérieur

- **Une clé par appli**, limitée à ce qu'elle fait. Lister les droits nécessaires dans `.env.example`. Un refus (401, 403) devient une phrase lisible dans l'écran « Connexion », pas une erreur brute.
- **La clé ne quitte jamais le serveur** : le navigateur parle à l'appli, l'appli parle au service. Les images passent par l'appli, derrière la session.
- **Ne servir que ce qu'on a montré** : une route d'image n'accepte que les identifiants d'un résultat déjà calculé, sinon l'appli devient une porte ouverte sur tout le service.
- **Respecter ce que le service cache** : corbeille, archives, éléments verrouillés ne sont pas montrés.
- **Vérifier le sens des paramètres dans le code du service**, pas de mémoire. Une demande où deux identifiants étaient inversés (celui de l'adresse et celui du corps) a tenu des semaines dans les tests, parce que le faux service avait la même erreur que le code. Le faux service doit être écrit d'après le vrai.
- **Une lecture peut être un POST** (une recherche) : la liste des POST permis est écrite en dur, tout autre POST est refusé par le client lui-même.
- **Prouver la lecture seule** par trois tests : le relevé des demandes reçues par le faux service ne contient que des lectures ; le client refuse d'envoyer autre chose ; et l'analyse du fichier du client ne trouve aucun appel d'écriture.
- **Pagination** : lire jusqu'à la dernière page, toujours.
- **Garder en mémoire** ce qui est long à lire, quelques minutes, avec un bouton pour relire. Les lectures unitaires nombreuses se font à plusieurs de front, et leur résultat se garde.
- **Tolérer le service muet** : garder la dernière réponse connue, dire de quand elle date.

## 7. Surveiller sans crier au loup

- Une réponse HTTP en dessous de 500 compte comme vivante, une page de connexion aussi.
- Trois échecs de suite ouvrent une panne, trois réussites la closent.
- Une machine qui tombe fait **une** panne, pas une par service qu'elle porte.
- Un service qu'on éteint exprès est « éteint », jamais « en panne ».
- Ce qu'un autre outil sait déjà (place disque, mises à jour) se **reçoit** de lui, avec un secret partagé ; son silence prolongé est lui-même une panne.
- Notifier une fois à l'ouverture, une fois à la clôture.
- N'écrire que de petits fichiers : sur un disque presque plein, pas d'historique de sondes.
- La configuration des services vit dans un fichier **hors du dépôt**, avec un exemple inventé dans le dépôt ; une ligne fausse est écartée et signalée, le reste sert.

## 8. Tests

- **Serveur** : un faux service par service extérieur, des données inventées, un relevé de ce qui lui est demandé.
- **Écran** : un serveur de démonstration lancé par les tests, puis le navigateur sur trois tailles (PC, iPhone 390 px, petit téléphone 360 px depuis le socle 0.12.5). À chaque écran : aucune erreur de page, **aucune erreur ni avertissement dans la console** (0.12.5 : un `fetch` refusé ou un avertissement Svelte ne fait pas planter la page, seul l'écouteur `console` le voit ; une panne voulue se déclare dans `ouvrir(..., tolere=(…,))`), aucun débordement horizontal.
- **Attendre, ne pas constater** : `wait_for()` plutôt que `is_visible()` juste après une navigation.
- **SVG** : `text_content()`, pas `inner_text()`, sur les nœuds de texte d'un dessin.
- **L'hôte par défaut du client de test** n'est pas celui de la maison : un test qui dépend de l'hôte l'envoie explicitement.
- **Une adresse de programme qui n'existe pas** (`/api/…`, `/ha/…`, `/externe/…`) répond 401 sans session et 404 en JSON (« Adresse inconnue. ») avec : ne pas s'en servir pour vérifier une connexion. **Jusqu'au socle 0.12.4, c'était faux** : la route d'interface `/{chemin:path}` attrapait aussi ces adresses et rendait `index.html` en 200 ; `api.js` n'arrivait pas à lire le JSON, rendait `null`, et l'écran restait sur « Lecture… » (audit du 12/12/2026, 13 dépôts touchés). La garde `PREFIXES_MACHINE` du socle 0.12.5 est à garder dans toute appli, avec son test `test_adresse_de_programme_inconnue_repond_404`.
- **Les états rares** (éteint, refus, vide, disque plein) ont chacun leur test : ce sont eux qui cassent quand on change un défaut.
- Rien n'est publié si les tests échouent : le flux de publication les lance d'abord, serveur puis écran.

## 9. Publier et déployer

- Image construite à chaque envoi sur la branche principale, étiquetée `latest`, numéro de version et empreinte du commit : on revient en arrière en changeant l'étiquette dans la stack.
- **Un service n'entre dans la stack qu'une fois son image publiée** : sinon le tirage échoue et toute la stack reste en plan.
- Les applis maison suivent `latest` ; la nouvelle version arrive quand la stack est redéployée en retéléchargeant les images.
- **Avant toute modification de la stack** : relire sa dernière version enregistrée, modifier, réenregistrer, et rendre le fichier complet.
- Une variable absente de la stack donne une erreur obscure au déploiement (« section vide entre deux-points ») : lister les variables nouvelles à chaque livraison.
- Un conteneur recréé peut rester longtemps « en démarrage » : vérifier qu'il répond, ne pas le supposer.
- Le conteneur adopte le propriétaire de son dossier de données : aucun identifiant d'utilisateur à configurer.

**Dans un dépôt public, jamais** : adresse, chemin, mot de passe, nom de personne, vraie liste de services, nom réel de dossier, d'album ou de tag. Ces valeurs passent par des variables de la stack ou par un fichier posé à la main dans le dossier de données.

## 10. Erreurs de fabrication, pour ne pas les refaire

| Ce qui s'est passé | Ce qu'il faut faire |
|---|---|
| Un fichier ouvert en écriture avant d'être lu : vidé | Lire, modifier en mémoire, écrire ; ou restaurer depuis git |
| Une modification par numéro de ligne tombée sur la mauvaise ligne | Remplacer par le contenu, et vérifier que le motif n'apparaît qu'une fois |
| Des méthodes ajoutées « à la fin du fichier » tombées après une fonction, hors de la classe | Ajouter à la fin de la classe, et lancer les tests de chaque dépôt touché |
| Un défaut changé (le cadre par défaut) a cassé un état rare (service éteint) | Chercher tous les états avant de changer un défaut |
| Une cause devinée d'après une capture, corrigée avant d'être confirmée | Demander le fait qui tranche (ici : par quelle adresse l'appli est ouverte), puis corriger |
| Un écran validé sur PC, rogné sur téléphone | Regarder sur un vrai téléphone avant de dire que c'est fini |
| Une dépendance entre deux applis découverte au déploiement | Une première version autonome ; le lien avec l'autre appli vient après |
| Un service ajouté à la stack avant d'avoir une image | Coder et publier d'abord, ajouter ensuite |
| Une page source (`atlas.html` à la racine, entrée de Vite) écrasée par sa version compilée : la construction suivante échoue | Ne jamais recopier un fichier compilé sur une entrée ; vérifier les contrôles de GitHub après chaque envoi |
| L'icône du squelette gardée par une appli copiée depuis une autre | Remplacer `icone.svg` et ses deux PNG dès la copie (liste du § 2) |

## 11. Données : comparer, dater, regrouper (ajouté le 14/11/2026)

**Comparer avec ce qu'un service a gardé.** Un service qui stocke des fiches (CardDAV, par exemple) ne rend pas le texte reçu : il fusionne les paramètres répétés (`TYPE=CELL;TYPE=VOICE` devient `TYPE=CELL,VOICE`), retire le `;` final de certains champs, jette les propriétés propres à un autre logiciel (`X-…`), et une photo peut revenir comme un lien signé qui change à chaque lecture. Comparer le texte brut donne des centaines de faux écarts. Remède : une empreinte calculée après la même normalisation que le service (paramètres triés et fusionnés, champs vides finaux retirés, propriétés étrangères ignorées, un lien de photo compté comme « une photo », pas comme une valeur). L'écran ne montre que les écarts qui restent, valeurs masquées.

**Dater d'après un nom de dossier ou d'album.**
- Lire : une année à quatre chiffres, un mois écrit en toutes lettres avec son année, une fourchette `AAAA-AAAA` (écart plafonné, vingt ans ici : au-delà, ce n'est plus une date).
- **Écarter les noms de lot** : « Numérisations 2010 », « Scans 2015 » donnent la date du scan, pas celle de la photo. Une liste de mots de lot, testée.
- Une fourchette donne une date au milieu avec une marge d'une demi-fourchette, et la raison écrite (« date lue dans … »).
- Le dossier le plus proche gagne sur ses parents ; l'album ne passe qu'à défaut.
- Proposer, montrer la date qui sera posée en face de chaque dossier, la laisser modifier, puis dater d'un coup ; le lot reste annulable.

**Regrouper un chemin de vie.** Des étapes de même nom à moins de deux mois l'une de l'autre n'en font qu'une (« trois fois »). Des photos toutes datées du 1er du mois sont des dates approximatives (scans) : les regrouper par année plutôt que d'en faire autant d'étapes.

**Relire sans tout relire.** Garder, pour chaque élément, sa date de dernière modification côté service, et ne relire en détail que ceux qui ont changé. Pour ce qui n'a pas de date de modification (les visages reconnus, par exemple), relire une tranche chaque heure, choisie par une empreinte de l'identifiant : tout est relu en un cycle, sans pic. Le bouton « Synchroniser » garde la relecture complète.

**Ce qu'une API de photos a appris** (Immich, vérifié sur de vraies données) :
- une recherche avec plusieurs personnes rend l'**intersection** (les photos où elles sont toutes) ;
- les personnes d'une photo se demandent explicitement (`withPeople`), elles ne viennent pas d'office ;
- retirer un visage d'une personne : créer une personne sans nom, puis y rattacher le visage ;
- une vidéo se sert par l'appli en relayant l'en-tête `Range`, sinon le navigateur ne peut pas avancer dedans ;
- les vignettes relues souvent se gardent sur disque, avec une taille plafond réglable dans la stack (0 : pas de cache).

## 12. Gestes et écrans (ajouté le 14/11/2026)

- **Un choix fait à la main n'est jamais repassé par une règle automatique.** Une règle de groupe (« dans ce groupe, un portable est professionnel ») remettait en silence le type qu'on venait de changer : « Aucun changement », bouton grisé. Remède : marquer la valeur choisie à la main (`type_choisi`) et faire sauter les règles sur elle ; la règle ne s'applique qu'aux valeurs nouvelles.
- **Un bouton grisé dit pourquoi.** « Aucun changement » sans raison est un bug pour qui le voit : écrire, sous le bouton, ce qui a été écarté ou ce qui revient au même une fois mis en forme.
- **Une question à deux réponses par ligne** se pose avec deux boutons à icône (`aria-pressed`, 44 px au moins), la valeur actuelle déjà allumée, plutôt qu'avec des boutons radio.
- **Réponses dans le désordre.** On passe vite d'un élément au suivant : la réponse du premier arrive après celle du second et l'écrase (« photo 1 sur 0 »). Remède : un compteur de demandes ; une réponse qui n'est pas la dernière demandée est jetée.
- **Un geste qui ne vaut qu'une fois** (détacher un visage) est refusé par le serveur quand son état de départ n'est plus là, pas seulement grisé à l'écran : un double clic ou un second appareil passent sinon.
- **Une page sans mot de passe pour un écran mural** : une adresse à jeton, qui ne montre que ce qui est prévu (pas de lien vers le service, pas de photo en grand), expire seule (le lendemain du séjour, midi), redonne le même lien aux mêmes invités et invalide l'ancien quand ils changent. Elle est préparée par l'outil de la maison qui connaît le séjour, avec son propre jeton.
- **Une carte de tableau de bord peut avaler les clics et le défilement** d'un cadre qu'elle contient (Home Assistant, `button-card` : `preventDefault` sur les liens, roulette et toucher pris par l'effet d'onde). Remède : `pointer-events: none` sur la carte et `auto` sur le cadre ; un lien « ouvrir en grand » dans une carte à part (markdown), qui ouvre bien un nouvel onglet.
- **Un identifiant de pièce, de chambre ou de zone** se vérifie dans la configuration réelle : un tiret bas de plus (`chambre_d_ami` contre `chambre_ami`) et rien ne s'affiche, sans erreur.

## 13. Applis qui s'enchaînent (ajouté le 14/11/2026)

- **Une appli demande, l'autre décide.** La première signale (« ce dossier est daté »), avec un jeton à elle, sur une adresse à part (`/externe/…`) ; elle ne lance rien chez l'autre. Jeton vide dans la stack : l'adresse est fermée.
- **Le passage automatique est une case, décochée par défaut**, dans l'appli qui fait le travail. Il prend la plus ancienne demande, vérifie la place avant, marque l'erreur sur la demande et passe à la suivante.
- **Un automatisme ne s'enchaîne jamais sur une suppression.** Envoyer et contrôler peuvent être automatiques ; supprimer des originaux reste un clic, avec le nombre attendu redonné par l'écran (un écran périmé ne supprime rien).
- **Un intégrateur qui se trompe d'état.** Un tableau de bord peut afficher « erreur » pour une mise à jour de conteneur qui s'installe bel et bien (délai dépassé quand il suit des dizaines d'entités) : vérifier sur le service avant de corriger quoi que ce soit.

## 14. Tests, en plus (ajouté le 14/11/2026)

- **Le serveur de démonstration est partagé** entre les tests PC et téléphone : un test qui consomme un cas (le valide) le fait disparaître pour l'autre taille. Le second saute (`skip`) en le disant, plutôt que d'échouer.
- **Chaque cas d'écran a sa fiche de démonstration** : en ajouter une plutôt que modifier une fiche dont d'autres tests comptent les points.
- **Une image « chargée »** se vérifie par le statut de sa demande, pas par son rendu : le rendu dépend du navigateur des tests.

## 16. Fabriquer un document imprimé (appris en construisant Gazette, 14/11/2026)

- **Un seul document pour l'aperçu et l'impression.** Le livret est une page HTML dont les polices sont embarquées en `data:` (avec leur `unicode-range` latin et latin-ext) : la même page sert l'aperçu dans un cadre, sous une politique de contenu stricte (`default-src 'none'`), et le PDF rendu par Chromium. Aucun fichier à servir à part, aucune police qui manque dans le cadre.
- **Chromium dans l'image** (Playwright, environ 400 Mo) : le rendu est fidèle (flex, grid, `text-wrap`). Navigateur absent : l'aperçu marche, le PDF répond 503 avec une phrase claire, et les tests qui en ont besoin sautent au lieu d'échouer.
- **« Rien ne déborde » se mesure.** Avant d'approuver, le navigateur compare le bas de chaque bloc au bas de sa page ; un débordement refuse l'approbation en nommant la page. Un contrôle à l'œil ne tient pas quand le texte vient d'une source.
- **Imposition** : quatre pages A5 sur une A4 paysage (recto 4 | 1, verso 2 | 3), recto-verso « bord court ». Un essai à la main avant d'automatiser l'impression.

## 17. Lire une source publique limitée (Wikipédia, 14/11/2026)

- **User-Agent descriptif obligatoire** (nom de l'outil et adresse du dépôt) ; sans lui, « trop de requêtes » (429) dès les premières pages. Wikitext brut (`index.php?action=raw`) plutôt que l'API d'analyse : plus léger, et le même texte qu'un humain édite.
- **Une pause entre deux pages, de nouveaux essais espacés après un 429, et un cache sans limite de durée** : le passé ne change pas. Une seule file de travail par appli, pour ne jamais lancer dix lectures de front.
- **Plusieurs formats pour une même sorte de page** : les pages mensuelles ont changé de forme au fil des années (puces datées, puis une section par jour écrite de quatre façons). Un banc d'essai sur des dates tirées au hasard les trouve ; il devient les tests.
- **Textes libres ou non** : une source en accès libre n'est pas forcément libre de droits. La garder pour un usage privé, sur le NAS, avec sa mention, et rien dans un dépôt public (ni texte, ni page en cache, ni fichier de test copié).
- **Une requête SPARQL est une lecture envoyée en POST** (trop longue pour une adresse) : l'écrire en dur dans le client, et la preuve de lecture seule l'admet nommément.

## 18. Ports (14/11/2026)

- **Le port publié n'est pas le port du conteneur.** Un outil qui écoute sur 8099 dans son conteneur peut être publié sur un autre port du NAS, et un autre outil peut déjà publier 8099. Vérifier la colonne de gauche de `ports:` dans la stack, variables comprises (leur valeur est dans Portainer, pas dans le fichier).

## 19. Gros fichiers, lecture de pages et livres numériques (appris en construisant Scriptorium, 14/11/2026)

**Envoyer un gros fichier depuis le navigateur** (plusieurs centaines de Mo) :

- Par morceaux de quelques Mo, chacun envoyé avec sa position de départ. Le serveur écrit au fil de l'eau, sans rien garder en mémoire, et renvoie la taille reçue.
- Une position qui ne tombe pas juste reçoit un refus (409) qui donne la taille déjà reçue : le navigateur reprend de là. Un morceau renvoyé après une coupure n'est jamais ajouté deux fois, et aucun trou n'est possible.
- La taille annoncée au départ sert de plafond (413 au-delà).
- Le fichier reste « partiel » jusqu'à la fin : là, on vérifie sa taille et sa signature (`%PDF-`), puis on le renomme.
- La place libre se vérifie avant de commencer, en comptant tout ce que l'appli en tirera (ici environ trois fois la taille du fichier).

**Travail long sur le NAS** : une tâche de fond, son état et son avancement en base. L'écran lit l'avancement, et on peut le fermer. Un redémarrage reprend où l'on en était : ce qui est déjà fait n'est pas refait.

**Lire des chiffres avec Tesseract** :

- Avec une liste blanche de chiffres, Tesseract change n'importe quelle lettre en chiffre (le « Z » d'un index de marge devenait « 2 »). Un nombre n'est gardé que si une lecture libre, sans liste blanche, le confirme.
- On lit une seule ligne d'encre (la dernière d'un bas de page) ; une ligne de texte se reconnaît à ses nombreuses taches ou à un bloc large, et elle est écartée.
- Les bords noirs d'un scan ne sont pas de l'encre : une colonne surtout noire est retirée avant l'analyse.
- Même ainsi, sur un vrai livre, la lecture locale est restée moins sûre que celle d'un service de lecture en ligne. La sonde aurait dû le mesurer sur de vraies pages avant qu'on construise l'inventaire dessus.

**Service de lecture en ligne (OCR)** :

- Tout l'appel tient dans une seule fonction, pour pouvoir changer de service.
- Une sortie qui n'a pas l'air d'un texte (des données JSON à la place, presque rien) est marquée douteuse. La page entre alors en image dans le livre, et rien ne manque.
- Une clé refusée ou un crédit épuisé arrête tout de suite : inutile d'insister page après page.
- Le mode lecture seule bloque aussi l'envoi : le contenu sortirait de la maison, et chaque page est payante.
- Le service peut inventer des mots plausibles sur un texte petit ou de travers. La qualité de la prise compte plus que le choix du moteur : une page droite, seule, sans la table autour.

**Fabriquer un EPUB** (EbookLib) :

- EbookLib n'écrit pas la liste des pages du livre papier (`nav epub:type="page-list"`). On la glisse dans `nav.xhtml` en réécrivant l'archive, avec `mimetype` en premier et non compressé.
- Le repère de page est un `<span epub:type="pagebreak" title="72">` posé dans le fil du texte. KOReader s'en sert, et une appli qui lit l'EPUB aussi.
- Quand une autre appli découpe l'EPUB en unités (recettes) :
  - les pages sont regroupées en fichiers qui ne commencent qu'à un titre, pour ne jamais couper une unité en deux ;
  - les identifiants sont préfixés par page, pour qu'aucun ne se répète dans un même fichier ;
  - le contrat (titre en `h1`–`h3`, liste en `ul`, repère de page) est écrit dans le `REPRISE.md` des deux applis.
- Chaque fichier XHTML doit être du XML bien formé : un test le vérifie.

**Tests** : un serveur de démonstration qui remplace une fonction (un faux service de lecture) doit la remettre en place après usage. Sinon, les tests qui passent après lui voient le faux.

## 20. Variables communes de la maison (16/11/2026)

- **Le module `app/maison.py` se copie, il ne se modifie pas.** Référence dans le socle ; `python tools/diffuser_maison.py ../appli` le signe et le copie. Le test de l'appli recalcule l'empreinte (`maison.empreinte_calculee() == maison.empreinte_ecrite()`) : une retouche locale fait échouer les tests. Un changement se fait dans le socle, puis se rediffuse.
- **Toujours un repli sur l'ancien nom** : `maison.mot_de_passe("APPLI_PASSWORD")`, `maison.jetons("ANCIEN_JETON")`. L'appli marche avant et après la bascule de la stack ; les anciens noms se retirent à la fin du chantier. Fin du chantier le 16/11/2026 (contrat 2) : les applis appellent `maison.mot_de_passe()`, `maison.jetons()` et `maison.jeton_a_envoyer()` sans ancien nom ; seule la variable de lecture seule propre à l'appli reste (forçage).
- **Lecture seule** : `maison.lecture_seule("APPLI_LECTURE_SEULE")`. La variable de l'appli, si elle dit oui ou non, l'emporte sur `MAISON_LECTURE_SEULE` ; l'écran Réglages dit d'où vient la lecture seule (`origine_lecture_seule`).
- **Jeton commun** pour les échanges entre applis maison (`MAISON_JETON`, en-tête `Authorization: Bearer`). Pendant un changement de jeton, l'ancien va dans `MAISON_JETON_ANCIEN`. Home Assistant et le PC de calcul gardent leurs jetons propres : ils sont hors de la stack.
- **Adresses des autres applis** : jamais une IP plus un port codés dans l'appli. `maison.Annuaire().adresse("Sillage", prive=maison.est_prive(hote), repli=...)` les lit dans l'Anneau, qui connaît l'adresse locale et l'adresse privée de chaque tuile ; l'adresse privée sert quand la page a été ouverte par Tailscale.
- **Bibliothèque standard seulement** dans ce module : il entre dans toutes les applis sans changer leurs dépendances.

## 21. Réglages d'usage dans l'appli, sauvegarde sans secret (16/11/2026)

- **Un réglage d'usage vit dans l'appli, pas dans la stack.** La stack dit comment l'appli est installée (mot de passe, jetons, dossiers, lecture seule) ; ce qu'on règle en s'en servant se change dans l'écran Réglages, sans redéployer. `maison.Reglages` garde un fichier JSON dans le dossier de données, écrit de façon atomique (fichier temporaire puis remplacement) ; un fichier abîmé redonne les valeurs par défaut au lieu d'empêcher le démarrage.
- **La variable n'est reprise qu'une fois.** Au premier démarrage où une clé manque dans le fichier, sa valeur vient de l'ancienne variable si elle est posée ; ensuite la variable n'est plus lue, même si elle reste dans la stack. Sinon on ne sait jamais qui fait foi, la stack ou l'écran. Une ligne au journal par reprise, avec le nom et sans la valeur.
- **Le type du défaut est le type du réglage.** `True` fait un oui/non, `3` un entier, `[]` une liste ; l'écran envoie des valeurs typées et un mauvais type répond 400 sans rien changer. Une route attrape `ValueError` **et** `TypeError` (une valeur vide pour un entier lève `TypeError`).
- **Une sauvegarde ne contient jamais de secret.** `maison.est_secret()` écarte tout nom qui ressemble à un secret, et chaque appli écrit sa liste d'exclusions même vide. Le filtre se trompe exprès dans le sens prudent : un réglage écarté par erreur se renomme. La porte `/externe/sauvegarde` s'ouvre au seul jeton commun ; la session ne suffit pas ; jeton vide, porte fermée.
- **Restaurer montre avant d'écrire.** Une date, la liste « actuel → sauvegardé », puis une confirmation. Ce qui n'a plus le bon type (réglage changé entre deux versions) est ignoré et nommé ; le reste s'applique. L'Anneau injoignable se dit en une phrase, sans erreur de page.
- **Déploiement en deux temps.** D'abord la nouvelle image avec la stack actuelle (les réglages sont repris des anciennes variables au premier démarrage), vérifier Réglages, puis la nouvelle stack sans les anciennes lignes. Dans l'autre ordre, les valeurs sont perdues sans bruit : le réglage prend son défaut.
- **Tests sans réseau** : l'Anneau se remplace par l'argument `lire=` de `maison.lire_sauvegarde` (dans le socle, `ETAT["lire_anneau"]`). Un faux Anneau qui sait répondre une date, une date inconnue (404) et une panne (`URLError`) couvre tous les messages de l'écran.

## 22. Santé des tâches de fond et copie des bases (socle 0.9.0, 18/11/2026)

- **Une boucle de fond qui meurt ne fait pas de bruit.** Chaque boucle se déclare dans `maison.TACHES` (`declarer("synchro-icloud", 3600)`, ou `type="demande"` pour un import lancé à la main) et entoure chaque tour de `with maison.TACHES.tour(nom):` (`async with maison.TACHES.tour_async(nom):` dans une coroutine). `/health` fusionne `maison.sante(request, session_ok=...)` : `version_socle`, `taches`, `copie_base`. Rien d'autre ne change dans `/health` : Home Assistant et l'Anneau lisent déjà les anciens champs.
- **Une seule règle pour une tâche régulière** : « ok » si la dernière réussite a moins de 2 × période + 10 min ; « bloquee » si un tour dure plus que sa période (2 h au plus) ; « jamais » pendant la première période après le démarrage ; sinon « en_retard ». Une tâche à la demande dit seulement « ok », « erreur » ou « jamais » : jamais d'orange pour elle.
- **Un message d'erreur peut porter un secret** (adresse avec identifiants, `token=…`, `Bearer …`) : `maison.message_erreur` garde le type et la première ligne, masque ce qui y ressemble, coupe à 160 caractères ; et `/health` ne montre les messages qu'avec le jeton commun ou une session.
- **Le registre vit en mémoire : un seul worker uvicorn.** Avec plusieurs workers, chacun aurait son registre et `/health` répondrait au hasard.
- **Copier une base SQLite vivante** : jamais un `cp` (on emporte une base à moitié écrite et son `-wal` à part). `maison.copier_bases` passe par l'API de sauvegarde de SQLite (instantané cohérent même pendant une écriture), vérifie la copie (`PRAGMA integrity_check`), la met en journal « delete » (un seul fichier) et ne remplace les copies de la veille que quand toutes les bases de l'appli sont bonnes. Une copie par base, écrasée chaque nuit (`<base>-derniere.db`) : Hyper Backup tient l'historique. Bloquant : dans un fil (`asyncio.to_thread`), jamais dans la boucle du serveur.
- **Heure de Paris, pas celle du conteneur** : `maison.planifier_copie` calcule l'heure en Europe/Paris quel que soit `TZ` (et sait faire sans données de fuseau) ; heures étalées par appli dans `maison.HEURES_COPIE`. Une heure qui n'existe pas (passage à l'heure d'été) tombe une heure plus tard. Attente par morceaux d'une heure : une horloge qui saute ne fait pas rater la nuit.
- **Une copie jamais remise en place ne prouve rien** : répéter la restauration (arrêter, remettre la copie, enlever `-wal`/`-shm`, redémarrer, contrôler) avant de dire que c'est fini.

## 23. Ranger des papiers dans Paperless (socle 0.12.0, 21/11/2026)

- Sonder la vraie installation avant de coder, avec de faux papiers, et noter seulement des formes et des codes : c'est la sonde qui a montré que Paperless 3 accepte les doublons et que ses tâches ne se retrouvent pas par leur identifiant.
- Un compte par appli, droits minimaux (Document, Tag, DocumentType : Add et View ; ni Delete ni Change). Une règle donne au propriétaire humain tout ce qui arrive par le dossier d'arrivée et le courrier ; un document sans propriétaire est visible par tous les comptes.
- Une règle qui ouvre un document à un compte ne lui retire jamais l'accès quand la condition cesse : l'écrire dans la note du service.
- Retrouver un envoi par son titre unique ; chercher avant d'envoyer ; ne jamais renvoyer automatiquement un envoi parti.
- Deux jetons qui se ressemblent se confondent : mettre un prénom sur chaque compte de service et faire refuser deux jetons identiques par les outils.

## 24. Listes déroulantes en thème sombre (socle 0.12.2, 23/11/2026)

- **La liste ouverte d'un `<select>` n'est pas dessinée par la page** : sur PC (Windows, Chrome, Edge et le navigateur de l'appli Claude), elle peut garder un fond clair malgré `color-scheme: dark`, tout en reprenant la couleur du texte du `<select>` (crème) : texte presque invisible. Styler le `<select>` ne suffit pas.
- Règle commune dans `app.css` : `select option, select optgroup { background-color: var(--popover); color: var(--popover-foreground); }`, titres de groupe en gras, choix désactivés en `--muted-foreground`. Un gris propre à l'appli (« déjà saisi ») reste dans le style de l'écran.
- L'iPhone dessine sa propre roue et ignore ces couleurs : une information portée par la couleur d'un choix doit aussi être écrite (« (déjà saisi) »).
- À vérifier à chaque nouvel écran : ouvrir une liste sur PC, pas seulement la regarder fermée.

## 25. Transactions et filtres qui ne cèdent pas en silence (revue du 28/11/2026)
- **Toute transaction ouverte à la main s'annule en cas d'erreur.** Sur une connexion SQLite partagée (`check_same_thread=False` + verrou), un `BEGIN` / `executemany` / `COMMIT` sans `ROLLBACK` laisse, après un échec (disque plein, contrainte), la transaction ouverte : les écritures suivantes ne sont jamais validées et le `BEGIN` suivant échoue. Forme à suivre : `BEGIN` ; `try` … `except BaseException: ROLLBACK; raise` ; `COMMIT` (Transhumance 0.10.2, comme Millésime et carnet).
- **Un filtre de protection distingue « rien à filtrer » de « filtre illisible ».** Personne inconnue de la source (404) : rien à filtrer. Source injoignable (503, erreur réseau) ou clé refusée (401) : le filtre n'a pas pu lire ; on avertit ou on refuse, jamais `except: pass` qui renvoie une liste vide (Gazette 0.31.5, sujets interdits).
- **Une erreur avalée laisse au moins une ligne de journal** (`log.warning(..., type(ex).__name__)`), sinon la panne ne s'explique plus. Contrôle : `ruff check app --select S110`.

## 15. Ce qui reste vrai d'une appli à l'autre

- Une première version qui ne fait que lire se livre en une séance et apprend plus qu'une sonde.
- Le périmètre annoncé dit aussi ce qui **n'est pas** fait.
- Ce qui n'a tourné que contre de faux services est dit tel quel, à chaque livraison.
- La première vraie donnée bat les données inventées : un vrai livre a cassé dès la première heure la lecture des numéros de page qui passait tous ses tests.
- Un réglage qui retire une protection (affichage dans un cadre, connexion sans mot de passe sur le réseau local) se propose, avec son prix, et ne se pose pas d'office.
- **Barre d'onglets du téléphone collée au bord bas** (22/11/2026). Classes : `fixed inset-x-0 bottom-0 justify-around border-t bg-card/95 px-2 pt-1.5 pb-[calc(0.375rem+env(safe-area-inset-bottom))]`, et sur PC `md:right-auto md:justify-start`. Un élément fixé sur le bord droit (index de lettres, bouton) se cale sur le haut **réel** de la liste, mesuré au défilement, jamais sur une hauteur d'en-tête supposée : dans l'Anneau, l'appli est dans un cadre et son en-tête ne touche pas le haut de l'écran (carnet 3.3.2).

## 26. Paperless : le nom des fichiers et les documents disparus (29/11/2026)
- **Le titre devient le nom des fichiers** (originaux `{type}/{année}/{titre}`, vignettes de l'export `AAAA-MM-JJ <titre>-thumbnail.webp`). Le dossier `coffre-paperless` est sur un dossier partagé **chiffré** du Synology (eCryptfs) : un nom y tient en **~143 octets**. Un titre de 152 octets a bloqué l'export de la nuit (`Errno 36 File name too long`). Borner les titres envoyés (Gazette 0.31.7 : 100 octets UTF-8 ; un tiret long « — » compte 3 octets), en gardant le suffixe qui rend le titre unique. Depuis le socle 0.14.1, `FileEnvois.ajouter` le fait pour toutes les applis (`paperless.borner_titre`).
- **« Rangé » n'est pas « encore là »** : un document supprimé dans Paperless (corbeille vidée) reste « rangé » dans la file de l'appli. `FileEnvois.verifier_ranges()` puis `remettre(cle)` (socle 0.12.4), sur un geste de Julien seulement : un document supprimé exprès ne doit jamais revenir seul.
- **Ne jamais déplacer un fichier de l'export dans `a-classer`** : Paperless l'avale puis l'efface ; l'export perd sa copie.

## 27. Une appli qui en remplace une partie d'une autre (appris en construisant Bastide, 02-03/12/2026)

- **Retirer une saisie n'est pas retirer un calcul.** En faisant d'une nouvelle appli la source de vérité d'un domaine, l'ancienne appli a perdu au passage des calculs qui restaient les siens (plus-value, comparaison de régimes, acomptes). Avant de retirer un écran, lister ce qu'il saisit et ce qu'il calcule ; seul le premier part.
- **Une appli peut lire une autre appli verrouillée, jamais l'inverse.** Quand l'une garde ses données chiffrées et calcule dans le navigateur, aucun chiffre ne peut en sortir sans un geste pendant qu'elle est ouverte : c'est elle qui lit ou qui publie, et ce qu'elle publie est le plus petit possible (un taux, pas un montant).
- **Deux signes négatifs se multiplient.** Une ligne de déclaration « à retrancher » marquée négative à deux endroits (la nature et la ligne) s'additionne. Un test de calcul doit relire le total après validation, pas seulement vérifier la réponse de la requête.
- **Le journal des écritures est une copie des données personnelles.** Anonymiser une personne sans purger ses copies dans le journal, et sans interdire « Annuler » sur elle, la fait revenir.
- **Une garde de démarrage casse la CI qui ne la connaît pas.** La garde du volume chiffré a refusé de démarrer dans l'essai de l'image : l'essai doit prouver le refus, puis démarrer avec le drapeau de première installation.
- **Aucun chemin de l'atelier dans les tests.** Un dossier de captures écrit en dur a fait échouer la CI : variable d'environnement, dossier temporaire par défaut.
- **Une tâche de fond oubliée dans un fichier de tests en fait échouer un autre.** Un test qui passait seul échouait en suite complète : les nouveaux tests démarraient l'appli avec la boucle Paperless active. Couper les tâches de fond dans toutes les fixtures, et chercher le coupable test par test.
- **Un test d'écran qui compte des tuiles se met à jour avec le registre.** Une nouvelle fiche « Connexion » fait changer le nombre attendu ; lancer les tests d'écran avant de pousser, même quand seule l'API change.

## 29. Audit des « 20 signes d'une appli faite à la va-vite » (12/12/2026)

- **Une route attrape-tout avale aussi les adresses de programme.** `/{chemin:path}` rendait la page d'accueil à `/api/…` inconnue (200, HTML) : l'écran restait sur « Lecture… » sans erreur. Garde `PREFIXES_MACHINE` (0.12.5) et son test dans chaque appli.
- **Une icône PNG oubliée trahit le modèle.** Registre avait son SVG mais les PNG du socle : l'iPhone prend le PNG. Refaire `icone-180.png` et `icone-512.png` depuis le SVG le jour où l'appli reçoit son icône (`rsvg-convert -w 180 -h 180 icone.svg -o icone-180.png`).
- **« Gardé tel quel » coûte cher quand dix téléphones l'ouvrent ensemble.** Une image déposée par l'hôte et servie à chaque invité se réduit à l'arrivée (WebP, côté max), sauf si elle est déjà légère.
- **Une tuile « prête pour plus tard » est un texte provisoire.** Un bloc sans usage dans la version livrée (« la restauration est prête pour les prochains ») se masque jusqu'au premier usage ; le code peut rester.
- **Une taille au jugé en appelle dix autres.** Le CSS écrit à la main dérive (0,78 / 0,8 / 0,82 / 0,85 rem…) ; l'échelle nommée du socle 0.13.0 l'arrête. Arrondir les espaces à 4 px.
- **Une version s'écrit dans `app/__init__.py` et `package.json` dans le même commit.** carnet 3.11.0 était resté à 3.10.1 dans le code : l'image publiée a été étiquetée 3.10.1.
- **Une couleur s'inscrit au tableau le jour où on la choisit.** Sept applis manquaient au tableau de `format.md` : deux doublons (trois cyans, un bleu à 5° de l'indigo de Tailwind). Comparer la teinte OKLCH, éviter l'or (l'Anneau), l'ambre et l'orange (des états).
- **Une erreur loin du champ ne se corrige pas.** Le serveur dit quel champ (`champ` dans la réponse), l'écran l'écrit dessous (`Champ`, `aria-invalid`).
- **Un test d'écran qui n'écoute pas la console laisse passer les `fetch` refusés.** `ouvrir(..., tolere=…)` pour une panne voulue ; une troisième taille à 360 px.
- **Une appli qui a ses propres portes de programme les ajoute à la garde.** `PREFIXES_MACHINE` couvre `/api`, `/ha`, `/externe` ; carnet y ajoute `/registre`, `/gazette`…, Sillage et Gazette doivent y ajouter `/registre`, Scriptorium `/calcul`.
- **Construire l'interface avant de lancer les tests sur l'atelier.** Sans `app/static` compilé, les tests d'écran tombent en délai dépassé au lieu d'être sautés dans certaines applis : ce n'est pas une régression.

## 30. Écrire dans la base d'un autre logiciel (appris en construisant Racines sur Gramps Web, 12-13/12/2026)

- **Un type s'envoie sous la forme que l'API accepte, pas sous celle qu'elle rend.** Gramps Web a accepté 281 personnes avec des types en objet sans « value » et a jeté leur texte sans erreur : arbre écrit mais introuvable. Le faux service des tests doit imiter cette perte, sinon il valide l'erreur (Racines 0.2.1).
- **Relire après avoir écrit, toujours.** La bascule n'a été sauvée que parce que `ecrire` relisait et comparait ; une écriture « 201 Created » ne prouve rien.
- **Un ETag n'est pas forcément l'empreinte de l'objet.** Derrière un cache de requêtes, l'ETag d'un GET peut être celui de la clé de cache : chaque `PUT` avec `If-Match` répond 412 à tort. Garder If-Match comme premier filet, l'abandonner dès qu'un 412 se montre faux, et contrôler par la transaction rendue (Racines 0.3.1–0.3.3).
- **Une transaction rendue n'a pas la forme d'un GET.** Gramps rend l'état « old » sous sa forme brute (types en objets), un GET en texte : ne jamais comparer champ à champ deux formes différentes ; comparer un horodatage (`change`) que les deux formes portent pareil. Le faux service doit rendre les deux formes, sinon le test passe et la vraie installation échoue (20 tests sont tombés dès que le faux a imité la forme brute).
- **Un geste = toutes ses écritures, annulées en un seul envoi.** Annuler transaction par transaction laisse un geste à moitié annulé au premier refus. Gramps l'offre (`POST /transactions/?undo=true`, sans `force`) : tout ou rien, refus si un objet a changé depuis.
- **Une opération qui ne rend pas ce qu'elle a fait ne s'annule pas.** La fusion de Gramps Web rend `{}` : Racines fusionne lui-même, geste par geste, pour garder Annuler.
- **Une question se pose avant la première écriture.** « Dans quelle famille ? », « Quel visage garder ? » : rien n'est écrit tant que la réponse manque ; sinon il faut défaire.
- **Un lien vers un autre service peut être périmé.** Deux fiches à fusionner portaient deux visages Immich, dont un supprimé depuis : lire le service avant de refuser, garder celui qui existe encore.
- **Une mention parle d'une personne ou d'un lien, jamais des deux.** « Sans parents écrits » sous un frère qui avait ses parents décrivait le lien de fratrie : écrire « sans parent commun écrit ».
- **Le contrôle anti-fuite se lance avant le commit, et son résultat arrête la chaîne.** `… | tail -1 && git commit` ne s'arrête jamais (le code de retour est celui de `tail`) : un prénom de test contenant un nom réel est parti. Tester le compte (`grep -q '^0 ligne'`).
- **Une version publiée relue une fois par heure peut être plus vieille que celle en service.** Plusieurs versions dans l'heure : ne jamais afficher de flèche vers une version plus ancienne (l'Anneau 0.22.8).

- **Jamais de `git stash` entre `git add` et `git commit`.** `stash pop` rend les fichiers modifiés mais pas leur état « ajouté » : le commit n'a pris que les fichiers nouveaux, l'image a cassé en CI (carnet 3.20.0). Contrôler avec `git diff --cached --stat` juste avant de valider.
- **Deux applis qui comparent la même chose finissent par se contredire.** carnet et Racines jugeaient tous deux les dates arbre ↔ contacts ; un désaccord réglé d'un côté revenait de l'autre. Un seul juge (Racines, décision du 13/12/2026).

## 31. Charte commune 0.17.0 : boutons, journal, secrets (appris en construisant le socle 0.17.0, 20/12/2026)

- **Un bouton de confirmation qui apparaît à la place du bouton d'origine se fait valider par un double toucher.** « Supprimer » puis « Valider » au même endroit : deux touchers à 80 ms suppriment sans confirmation. `BoutonMaintenu` ignore « Valider » 600 ms après son apparition, ainsi que `detail > 1` et la répétition de touche ; les tests attendent 700 ms avant de le toucher.
- **`setPointerCapture` empêche `pointerleave`** : un appui maintenu qui glisse hors du bouton continue. Contrôler la position à chaque `pointermove`.
- **Safari ne donne pas le focus à un `<button>` touché** : un `blur` peut annuler un geste en deux temps avant le clic. `tabindex="0"` et annulation seulement sur un `focusout` vers l'extérieur du composant.
- **tailwind-merge prend les tailles nommées (`text-petit`) pour des couleurs** et les retire quand une couleur `text-…` suit. Déclarer l'échelle `--text-*` dans `utils.ts` et dans `tv`.
- **Masquer un secret à l'écran ne suffit pas** : la route ne doit jamais le renvoyer (`{regle, fin}`), le formulaire ne doit pas pouvoir renvoyer le masque (« •••• », « … », « ... », espace de largeur nulle) et la sauvegarde exclut d'office les secrets du `Reglages`, même mal nommés.
- **Un module nommé `journal` masque le logger `journal`** des applis : importer `from . import journal as historique`.
- **Une reprise d'ancien historique se purge la première nuit si on ne l'exclut pas** de la durée de conservation ; une reprise sans clé se double à chaque démarrage.
- **Un seuil calculé au montage se fige sur 0 si les données arrivent après** : `Repliable` attend `pret`.
- **Un contrôle par expression régulière se contourne** (`<bUtton>`, `svelte:element`, `role="button"`) : le tester avec des cas qui doivent échouer.
- **Une expression régulière de Playwright tourne en JavaScript** : `\b` n'y connaît pas les lettres accentuées (`\bIgnoré\b` ne trouve jamais « Ignoré »). Écrire la chaîne sans `\b`, ou `exact=True` (pilote Projectionniste 0.7.0).
- **Un test d'écran qui lit un texte juste après une annonce** peut passer avant que l'écran se relise : attendre le texte (`wait_for`), jamais `assert … in texte(...)` aussitôt après un geste.
- **Une couleur d'appli n'est pas une couleur de texte** : le violet de Projectionniste et la prune de Comptoir font moins de 4,5:1 sur la carte. Chaque appli dérive `--app-texte` et `--app-contraste` de sa couleur (méthode OKLCH dans `app.css`).

## 32. Un composant commun d'affichage (parcours en frise, socle 0.19.0, 22/12/2026)

- **Le composant dessine, l'appli calcule** : statuts, dates, étape en cours arrivent prêts. Le repli sur les seuls statuts ne remplace pas la règle de l'appli (dates d'ouverture).
- **Une ligne cliquable faite avec le bouton du socle** doit défaire ses valeurs de bouton (`h-auto`, `whitespace-normal`, `shrink`, `justify-start`), sinon un nom long déborde à 360 px. Le pourtour de l'appli reste (§ 12) ; l'état « ouvert » se marque en plus.
- **Un fichier `.ts` partagé** se signe avec `// empreinte: …`, et importe ses voisins avec l'extension (`./dates.ts`) : Node peut alors le tester seul (`--experimental-strip-types`), sans vitest.
- **`[class*=size-]` attrape tous les boutons** du socle (leur classe de base contient `size-`) : un test qui écarte ainsi les boutons-icônes n'en mesure aucun.

