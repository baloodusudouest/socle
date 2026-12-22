<script lang="ts">
  // Parcours en frise (socle 0.19.0, format.md § 14). Fichier commun, signé : ne pas le retoucher dans une appli.
  // Il dessine, il ne calcule pas : les étapes arrivent avec leur statut et leur date (types et mots : lib/frise.ts).
  // - PC (900 px et plus) : la frise à gauche, le panneau de l'étape ouverte à droite ; plus étroit, le panneau dessous.
  // - Contrôlé par l'appli : `ouverte` (souvent lue dans l'adresse) et `onchoisir`. Sans `ouverte`, l'étape en cours.
  // - `lectureSeule` (iPhone) : l'étape en cours et la suivante, sans bouton, sans panneau, sans aucun geste.
  // - Clavier : Tab, flèches haut et bas, Début, Fin ; Entrée ou Espace ouvre.
  import type { Snippet } from 'svelte'
  import Check from '@lucide/svelte/icons/check'
  import Minus from '@lucide/svelte/icons/minus'
  import { Button } from '$lib/components/ui/button/index.js'
  import {
    MOTS_STATUT, etapeCourante, etapeSuivante, libelleDate, mentionDate, phraseForce, phraseRetiree,
    type Etape,
  } from '$lib/frise.ts'

  interface Props {
    etapes: Etape[]
    ouverte?: string | null
    courante?: string | null
    onchoisir?: (id: string) => void
    lectureSeule?: boolean
    titre?: string
    panneau?: Snippet<[Etape]>
  }

  let { etapes, ouverte = null, courante = undefined, onchoisir, lectureSeule = false, titre = '', panneau }: Props = $props()

  const uid = $props.id()
  let liste: HTMLOListElement | undefined = $state()

  const enCours = $derived(etapeCourante(etapes, courante))
  const choisie = $derived(etapes.find((e) => e.id === ouverte) ?? enCours ?? etapes[0] ?? null)
  const montrees = $derived(
    lectureSeule ? [enCours, etapeSuivante(etapes, enCours)].filter((e): e is Etape => e !== null) : etapes,
  )
  const avecPanneau = $derived(!lectureSeule && !!panneau && !!choisie)
  const numero = (e: Etape) => etapes.findIndex((x) => x.id === e.id) + 1

  function clavier(evenement: KeyboardEvent) {
    const boutons = [...(liste?.querySelectorAll<HTMLElement>('[data-etape-bouton]') ?? [])]
    const rang = boutons.indexOf(evenement.target as HTMLElement)
    if (rang < 0) return
    const vers = { ArrowDown: rang + 1, ArrowUp: rang - 1, Home: 0, End: boutons.length - 1 }[evenement.key]
    if (vers === undefined) return
    evenement.preventDefault()
    boutons[Math.max(0, Math.min(boutons.length - 1, vers))]?.focus()
  }

  // Une couleur = un sens : appli = fait ou en cours, orange = il manque, rouge = date passée, gris = le reste.
  const TEINTE_MOT = {
    fait: 'text-app-texte', en_cours: 'text-app-texte', manque: 'text-relancer',
    a_venir: 'text-muted-foreground', sans_objet: 'text-muted-foreground', date_passee: 'text-destructive',
  }
</script>

{#snippet contenu(etape: Etape)}
  {@const mention = mentionDate(etape)}
  {@const date = libelleDate(etape)}
  <span class="flex size-6 shrink-0 items-center justify-center" data-marque={etape.statut} aria-hidden="true">
    {#if etape.statut === 'fait'}
      <Check class="size-5 text-app-texte" />
    {:else if etape.statut === 'en_cours'}
      <span class="size-4 rounded-full border-4 border-(--app)"></span>
    {:else if etape.statut === 'manque'}
      <span class="size-3 rounded-full bg-relancer"></span>
    {:else if etape.statut === 'date_passee'}
      <span class="size-3 rounded-full bg-destructive"></span>
    {:else if etape.statut === 'sans_objet'}
      <Minus class="size-4 text-muted-foreground" />
    {:else}
      <span class="size-3 rounded-full border border-muted-foreground"></span>
    {/if}
  </span>
  <span class="flex min-w-0 flex-1 flex-col gap-1">
    <span class={['text-courant font-medium wrap-break-word', etape.statut === 'sans_objet' ? 'text-muted-foreground' : 'text-foreground']}>
      <span class="tabular-nums">{numero(etape)}.</span> {etape.nom}
    </span>
    <span class="flex flex-wrap items-center gap-x-3 gap-y-1 text-secondaire font-normal text-muted-foreground">
      <span class={TEINTE_MOT[etape.statut]} data-statut>{MOTS_STATUT[etape.statut]}</span>
      {#if date}<span data-date>{date}</span>{/if}
      {#if mention}<span class="text-petit" data-mention>{mention}</span>{/if}
    </span>
    {#if etape.detail}<span class="text-secondaire font-normal wrap-break-word text-muted-foreground">{etape.detail}</span>{/if}
    {#if phraseForce(etape)}<span class="text-petit font-normal text-muted-foreground">{phraseForce(etape)}</span>{/if}
    {#if phraseRetiree(etape)}<span class="text-petit font-normal text-muted-foreground">{phraseRetiree(etape)}</span>{/if}
  </span>
{/snippet}

<div class="flex w-full min-w-0 flex-col gap-3" data-frise={lectureSeule ? 'lecture' : 'complete'}>
  {#if titre}<h2 id={`${uid}-titre`} class="text-intertitre font-medium">{titre}</h2>{/if}
  <div class={['grid min-w-0 grid-cols-1 items-start gap-4', avecPanneau && 'md:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]']}>
    {#if montrees.length}
      <ol bind:this={liste} class="flex min-w-0 flex-col gap-1" aria-labelledby={titre ? `${uid}-titre` : undefined}
          aria-label={titre ? undefined : 'Étapes'}>
        {#each montrees as etape (etape.id)}
          {@const actuelle = etape.id === enCours?.id}
          <li class="min-w-0" value={numero(etape)} data-etape={etape.statut}
              aria-current={lectureSeule && actuelle ? 'step' : undefined}>
            {#if lectureSeule}
              <div class={['flex min-w-0 items-start gap-3 rounded-lg border px-3 py-2', actuelle && 'border-(--app)']}>
                {@render contenu(etape)}
              </div>
            {:else}
              {@const ouvert = etape.id === choisie?.id}
              <Button variant="ghost" data-etape-bouton onclick={() => onchoisir?.(etape.id)} onkeydown={clavier}
                      aria-current={actuelle ? 'step' : undefined} aria-expanded={avecPanneau ? ouvert : undefined}
                      aria-controls={avecPanneau && ouvert ? `${uid}-panneau` : undefined}
                      class="h-auto min-h-11 w-full min-w-0 shrink justify-start gap-3 px-3 py-2 text-left whitespace-normal aria-expanded:shadow-[inset_4px_0_0_var(--app)] active:not-aria-[haspopup]:translate-y-0">
                {@render contenu(etape)}
              </Button>
            {/if}
          </li>
        {/each}
      </ol>
    {:else}
      <p class="text-secondaire text-muted-foreground">{etapes.length ? 'Toutes les étapes sont faites.' : 'Aucune étape.'}</p>
    {/if}
    {#if avecPanneau && choisie && panneau}
      <section id={`${uid}-panneau`} class="flex min-w-0 flex-col gap-3 rounded-2xl border bg-card p-4" aria-labelledby={`${uid}-ouverte`}>
        <h3 id={`${uid}-ouverte`} class="text-intertitre font-medium wrap-break-word">{numero(choisie)}. {choisie.nom}</h3>
        {@render panneau(choisie)}
      </section>
    {/if}
  </div>
</div>
<!-- empreinte: 39f2d17d54241e7c -->
