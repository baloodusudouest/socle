<script>
  // Planche des composants de base : ce que chaque appli reprend tel quel.
  import Tuile from '$lib/components/Tuile.svelte'
  import { Button } from '$lib/components/ui/button/index.js'
  import { Badge } from '$lib/components/ui/badge/index.js'
  import { Progress } from '$lib/components/ui/progress/index.js'
  import { Separator } from '$lib/components/ui/separator/index.js'
  import Champ from '$lib/components/Champ.svelte'
  import Attente from '$lib/components/Attente.svelte'
  import Vide from '$lib/components/Vide.svelte'
  import Repliable from '$lib/components/Repliable.svelte'
  import BoutonMaintenu from '$lib/components/BoutonMaintenu.svelte'
  import BoutonLong from '$lib/components/BoutonLong.svelte'
  import IconesLigne from '$lib/components/IconesLigne.svelte'
  import FriseEtapes from '$lib/components/FriseEtapes.svelte'
  import { dateCourte, dateHeure, ilYA, nuits, libelleNuits } from '$lib/dates.ts'
  import Pencil from '@lucide/svelte/icons/pencil'
  import Copy from '@lucide/svelte/icons/copy'
  import ExternalLink from '@lucide/svelte/icons/external-link'
  import Trash2 from '@lucide/svelte/icons/trash-2'
  import Send from '@lucide/svelte/icons/send'

  let avancement = $state(40)
  // 0.17.9 : boutons à bascule (`aria-pressed`)
  let favoris = $state(true)
  let sansAlcool = $state(false)
  // 0.15.0 : Repliable (toute liste dans un bloc qu'on replie ; replié au-delà de 5 éléments).
  const longue = Array.from({ length: 12 }, (_, i) => `Papier n° ${i + 1}`)
  const courte = ['Avis 2025', 'Déclaration 2025']
  // 0.13.0 : démonstration de Champ (erreur sous le champ), Attente (forme de l'écran) et Vide (une action sur place)
  let date = $state('15 mrs 1985')
  const erreurDate = $derived(/^\d{1,2}\/\d{1,2}(\/\d{4})?$/.test(date.trim()) || !date.trim()
    ? '' : 'Date illisible. Écris 15/03/1985, ou 15/03 sans année.')
  let ajoutes = $state(0)

  // 0.17.0 : boutons, geste long, icônes de ligne, dates
  let enAttente = $state(true)
  let efface = $state('')
  let envoi = $state({ etat: 'repos', progression: null, etape: '' })
  let panne = $state({ etat: 'repos' })
  let minuteurs = []
  function lancerEnvoi() {
    envoi = { etat: 'encours', progression: 0, etape: "Envoi des photos" }
    let n = 0
    const id = setInterval(() => {
      n += 1
      envoi = { etat: 'encours', progression: n / 4, etape: n < 3 ? 'Envoi des photos' : 'Rangement' }
      if (n >= 4) { clearInterval(id); envoi = { etat: 'fait', progression: 1, etape: '' } }
    }, 500)
    minuteurs.push(id)
  }
  let essais = 0
  function lancerPanne() {
    panne = { etat: 'encours', progression: null, etape: 'Lecture des albums' }
    const id = setTimeout(() => {
      essais += 1
      panne = essais % 2 ? { etat: 'echec', raison: "Le service ne répond pas. Vérifie qu'il est allumé, puis relance." } : { etat: 'fait' }
    }, 1500)
    minuteurs.push(id)
  }
  $effect(() => () => minuteurs.forEach((m) => { clearInterval(m); clearTimeout(m) }))
  const lignes = ['Album des vacances', 'Album de Noël']
  const actionsLigne = (l) => [
    { id: 'ouvrir', nom: 'Ouvrir dans le service', icone: ExternalLink, href: '#/composants', externe: false },
    { id: 'modifier', nom: 'Modifier', icone: Pencil, onclick: () => (efface = `Modifier : ${l}`) },
    { id: 'copier', nom: 'Copier le lien', icone: Copy, onclick: () => (efface = `Lien copié : ${l}`) },
    { id: 'supprimer', nom: 'Supprimer', icone: Trash2, supprimer: true, onclick: () => (efface = `Supprimé : ${l}`) },
  ]
  const exemple = new Date(2026, 11, 20, 11, 6, 0)

  // 0.19.0 : parcours en frise. Étapes inventées, déjà calculées (le composant ne calcule rien) : les six statuts.
  const etapes = [
    { id: 'profil', nom: 'Fiche à jour', statut: 'fait', date: '2027-01-01', confiance: 'vert', force: '2027-01-04' },
    { id: 'gestes', nom: 'Gestes avant la fin de l’année', statut: 'date_passee', date: '2026-12-31', confiance: 'vert' },
    { id: 'papiers', nom: 'Papiers rassemblés', statut: 'manque', date: '2027-04-10', confiance: 'orange',
      detail: 'À toi : déposer 2 papiers.', retiree: '2027-04-12' },
    { id: 'analyse', nom: 'Analyse et vérification', statut: 'en_cours', date: '2027-04-10', confiance: 'rouge',
      detail: 'À toi : saisir 3 lignes.' },
    { id: 'options', nom: 'Options à vérifier', statut: 'sans_objet' },
    { id: 'avis', nom: 'Réponse reçue et comparée à ce qui avait été envoyé', statut: 'a_venir', date: null },
  ]
  let ouverte = $state('analyse')
</script>

<header class="mb-5">
  <h1 class="titre">Composants</h1>
</header>

<div class="grid gap-3 md:grid-cols-2 md:gap-4">
  <Tuile etiquette="Boutons">
    <div class="flex flex-wrap gap-2">
      <Button attente={enAttente} onclick={() => (enAttente = true)}>Enregistrer</Button>
      <Button variant="valider">Valider</Button>
      <Button variant="relancer">Relancer</Button>
      <Button variant="supprimer">Supprimer</Button>
      <Button variant="outline">Vérifier</Button>
      <Button variant="secondary">Passer</Button>
      <Button variant="ghost">Annuler</Button>
    </div>
    <div class="flex flex-wrap items-center gap-2">
      <Button variant="outline" size="sm" onclick={() => (enAttente = !enAttente)}>{enAttente ? 'Simuler un changement' : 'Revenir à rien changé'}</Button>
    </div>
    <p class="text-secondaire text-muted-foreground">La couleur dit le geste (vert, orange, rouge, neutre) ; le pourtour est celui de l'appli. « Enregistrer » est en pourtour seul tant que rien n'a changé. Un seul bouton plein par bloc.</p>
  </Tuile>

  <Tuile etiquette="Supprimer">
    <div class="flex flex-wrap items-center gap-4">
      <BoutonMaintenu forme="icone" nom="Supprimer" onconfirme={() => (efface = 'Supprimé : la corbeille')} />
      <BoutonMaintenu forme="bouton" nom="Tout vider" onconfirme={() => (efface = 'Tout est vidé.')} />
    </div>
    <p class="text-secondaire text-muted-foreground">À la souris : appui maintenu 1,5 s. Au toucher et au lecteur d'écran : « Supprimer », puis « Valider ».</p>
    <p class="text-secondaire" role="status" data-efface>{efface}</p>
  </Tuile>

  <Tuile etiquette="Geste long" class="md:col-span-2">
    <div class="flex flex-wrap items-start gap-6">
      <BoutonLong libelle="Envoyer les photos" icone={Send} etat={envoi.etat} progression={envoi.progression} etape={envoi.etape} reste_s={envoi.etat === 'encours' ? 3 : null}
                  onclick={lancerEnvoi} />
      <BoutonLong libelle="Analyser les albums" etat={panne.etat} progression={null} etape={panne.etape} raison={panne.raison}
                  onclick={lancerPanne} onrelancer={lancerPanne} />
    </div>
    <p class="text-secondaire text-muted-foreground">La barre montre la vraie progression quand le serveur la connaît ; sinon elle défile, sans chiffre.</p>
  </Tuile>

  <Tuile etiquette="Lignes de liste" class="md:col-span-2">
    <ul class="divide-y rounded-xl border" aria-label="Albums">
      {#each lignes as l}
        <li class="flex items-center justify-between gap-3 px-3 py-1.5">
          <span class="min-w-0 truncate">{l}</span>
          <IconesLigne actions={actionsLigne(l)} etiquette={`Actions : ${l}`} />
        </li>
      {/each}
    </ul>
    <p class="text-secondaire text-muted-foreground">Trois icônes au plus, puis « ⋯ » ; la corbeille est toujours la dernière. Sous 400 px : une icône, puis « ⋯ ».</p>
  </Tuile>

  <Tuile etiquette="Dates">
    <dl class="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-secondaire" data-dates>
      <dt class="text-muted-foreground">Date</dt><dd>{dateCourte(exemple)}</dd>
      <dt class="text-muted-foreground">Date et heure</dt><dd>{dateHeure(exemple)}</dd>
      <dt class="text-muted-foreground">Récent</dt><dd>{ilYA(exemple, new Date(exemple.getTime() + 15000))}</dd>
      <dt class="text-muted-foreground">Séjour</dt><dd>{libelleNuits(nuits('2026-12-20', '2026-12-23'))}</dd>
      <dt class="text-muted-foreground">Impossible</dt><dd>{dateCourte('2026-02-31') || 'date illisible'}</dd>
    </dl>
  </Tuile>

  <Tuile etiquette="Pastilles">
    <div class="flex flex-wrap gap-2">
      <Badge>À traiter</Badge>
      <Badge variant="secondary">Validée</Badge>
      <Badge variant="outline">Brouillon</Badge>
      <Badge variant="destructive">Erreur</Badge>
    </div>
    <p class="text-secondaire text-muted-foreground">La couleur de l'appli marque ce qui demande ton attention, rien d'autre.</p>
  </Tuile>

  <Tuile etiquette="Avancement">
    <div class="flex items-baseline justify-between">
      <p class="chiffre text-affiche">{avancement} %</p>
      <div class="flex gap-2">
        <Button variant="outline" size="sm" onclick={() => (avancement = Math.max(0, avancement - 20))}>− 20</Button>
        <Button variant="outline" size="sm" onclick={() => (avancement = Math.min(100, avancement + 20))}>+ 20</Button>
      </div>
    </div>
    <Progress value={avancement} aria-label="Avancement" />
  </Tuile>

  <Tuile etiquette="Champ">
    <Champ label="Anniversaire" aide="15/03/1985, ou 15/03 sans année" erreur={erreurDate}>
      <input bind:value={date} autocomplete="off"
             class="h-11 min-w-0 rounded-lg border border-input bg-background px-3 text-courant outline-none focus:border-ring aria-invalid:border-destructive" />
    </Champ>
    <p class="text-secondaire text-muted-foreground">L'erreur s'écrit sous le champ en cause, jamais dans un bandeau loin de lui.</p>
  </Tuile>

  <Tuile etiquette="Vide">
    {#if ajoutes === 0}
      <Vide titre="Personne n'est attendu pour l'instant." action={{ libelle: 'Nouveau séjour', onclick: () => (ajoutes += 1) }} />
    {:else}
      <p class="text-secondaire">{ajoutes} séjour noté.</p>
    {/if}
    <Vide ton="calme" titre="Rien à traiter." texte="Une bonne nouvelle : pas d'action." />
  </Tuile>

  <Tuile etiquette="Attente" class="md:col-span-2">
    <Attente nombre={3} libelle="Lecture des tuiles…" />
    <Attente forme="liste" nombre={3} libelle="Lecture de la liste…" />
  </Tuile>

  <Tuile etiquette="Repliable" class="md:col-span-2">
    <Repliable titre="Papiers vus" nombre={longue.length} sousTitre="Replié au départ : plus de 5 éléments">
      {#snippet actions()}<Button size="sm" variant="outline" onclick={() => {}}>Chercher</Button>{/snippet}
      <ul class="divide-y">{#each longue as l}<li class="px-2 py-2 text-secondaire">{l}</li>{/each}</ul>
    </Repliable>
    <Repliable titre="Courte liste" nombre={courte.length}>
      <ul class="divide-y">{#each courte as l}<li class="px-2 py-2 text-secondaire">{l}</li>{/each}</ul>
    </Repliable>
  </Tuile>

  <Tuile etiquette="Parcours en frise" class="md:col-span-2">
    <FriseEtapes {etapes} {ouverte} courante="analyse" titre="Un parcours d’exemple" onchoisir={(id) => (ouverte = id)}>
      {#snippet panneau(etape)}
        <p class="text-secondaire text-muted-foreground" data-panneau={etape.id}>Le contenu de l'étape vient de l'appli.</p>
      {/snippet}
    </FriseEtapes>
  </Tuile>

  <Tuile etiquette="Parcours en consultation" class="md:col-span-2">
    <FriseEtapes {etapes} courante="analyse" titre="Sur iPhone" lectureSeule />
  </Tuile>

  <Tuile etiquette="Texte">
    <p class="titre">Titre d'écran</p>
    <Separator />
    <p>Texte courant, 15 px (--text-courant), pour les fiches et les listes.</p>
    <p class="text-secondaire text-muted-foreground">Texte secondaire, 14 px (--text-secondaire), pour les précisions.</p>
    <p class="etiquette">Étiquette de tuile</p>
  </Tuile>

  <Tuile etiquette="Boutons à bascule">
    <div class="flex flex-wrap gap-2">
      <Button variant="outline" aria-pressed={favoris} onclick={() => (favoris = !favoris)}>Favoris</Button>
      <Button variant="outline" aria-pressed={sansAlcool} onclick={() => (sansAlcool = !sansAlcool)}>Sans alcool</Button>
      <Button variant="outline" aria-pressed={true} data-selection="propre" class="aria-pressed:bg-secondary aria-pressed:text-foreground">Style propre</Button>
    </div>
    <p class="text-secondaire text-muted-foreground">Choisi : fond plein de la couleur de l'appli, texte sombre. Pas choisi : fond sombre, pourtour et texte de la couleur de l'appli. Une appli qui garde son propre style le dit avec <code>data-selection="propre"</code>.</p>
  </Tuile>
</div>
