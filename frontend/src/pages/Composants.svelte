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

  let avancement = $state(40)
  // 0.15.0 : Repliable (toute liste dans un bloc qu'on replie ; replié au-delà de 5 éléments).
  const longue = Array.from({ length: 12 }, (_, i) => `Papier n° ${i + 1}`)
  const courte = ['Avis 2025', 'Déclaration 2025']
  // 0.13.0 : démonstration de Champ (erreur sous le champ), Attente (forme de l'écran) et Vide (une action sur place)
  let date = $state('15 mrs 1985')
  const erreurDate = $derived(/^\d{1,2}\/\d{1,2}(\/\d{4})?$/.test(date.trim()) || !date.trim()
    ? '' : 'Date illisible. Écris 15/03/1985, ou 15/03 sans année.')
  let ajoutes = $state(0)
</script>

<header class="mb-5">
  <p class="etiquette">socle</p>
  <h1 class="titre">Composants</h1>
</header>

<div class="grid gap-3 md:grid-cols-2 md:gap-4">
  <Tuile etiquette="Boutons">
    <div class="flex flex-wrap gap-2">
      <Button>Valider</Button>
      <Button variant="outline">Voir</Button>
      <Button variant="secondary">Plus tard</Button>
      <Button variant="ghost">Annuler</Button>
      <Button variant="destructive">Supprimer</Button>
    </div>
    <p class="text-sm text-muted-foreground">Un seul bouton plein par écran : l'action attendue.</p>
  </Tuile>

  <Tuile etiquette="Pastilles">
    <div class="flex flex-wrap gap-2">
      <Badge>À traiter</Badge>
      <Badge variant="secondary">Validée</Badge>
      <Badge variant="outline">Brouillon</Badge>
      <Badge variant="destructive">Erreur</Badge>
    </div>
    <p class="text-sm text-muted-foreground">La couleur de l'appli marque ce qui demande ton attention, rien d'autre.</p>
  </Tuile>

  <Tuile etiquette="Avancement">
    <div class="flex items-baseline justify-between">
      <p class="chiffre text-4xl">{avancement} %</p>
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
             class="h-11 min-w-0 rounded-lg border border-input bg-background px-3 text-base outline-none focus:border-ring aria-invalid:border-destructive" />
    </Champ>
    <p class="text-sm text-muted-foreground">L'erreur s'écrit sous le champ en cause, jamais dans un bandeau loin de lui.</p>
  </Tuile>

  <Tuile etiquette="Vide">
    {#if ajoutes === 0}
      <Vide titre="Personne n'est attendu pour l'instant." action={{ libelle: 'Nouveau séjour', onclick: () => (ajoutes += 1) }} />
    {:else}
      <p class="text-sm">{ajoutes} séjour noté.</p>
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
      <ul class="divide-y">{#each longue as l}<li class="px-2 py-2 text-sm">{l}</li>{/each}</ul>
    </Repliable>
    <Repliable titre="Courte liste" nombre={courte.length}>
      <ul class="divide-y">{#each courte as l}<li class="px-2 py-2 text-sm">{l}</li>{/each}</ul>
    </Repliable>
  </Tuile>

  <Tuile etiquette="Texte">
    <p class="titre">Titre d'écran</p>
    <Separator />
    <p>Texte courant, 15 px (--text-courant), pour les fiches et les listes.</p>
    <p class="text-secondaire text-muted-foreground">Texte secondaire, 14 px (--text-secondaire), pour les précisions.</p>
    <p class="etiquette">Étiquette de tuile</p>
  </Tuile>
</div>
