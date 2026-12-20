<script>
  // Navigation commune aux applis (0.2.0, revue en 0.17.0) : rail à gauche sur PC, barre d'icônes collée en bas sur iPhone
  // (lib/components/Rail.svelte). Entrées, dans cet ordre (format.md § 1) : « À traiter » en premier, les écrans de travail,
  // puis « Connexion » et « Réglages » en dernier ; rien d'autre entre eux ni après. Ce qui sert rarement va en lien de bas
  // de rail (`liens`). L'appli s'ouvre sur son écran principal (ECRAN_PRINCIPAL, lib/config.js) quand l'adresse est vide ;
  // une adresse précise ouvre toujours l'écran demandé.
  import { onMount } from 'svelte'
  import { fly } from 'svelte/transition'
  import ListTodo from '@lucide/svelte/icons/list-todo'
  import LayoutGrid from '@lucide/svelte/icons/layout-grid'
  import Network from '@lucide/svelte/icons/network'
  import SlidersHorizontal from '@lucide/svelte/icons/sliders-horizontal'
  import Shapes from '@lucide/svelte/icons/shapes'
  import BookOpen from '@lucide/svelte/icons/book-open'
  import { api } from '$lib/api.js'
  import { NOM_APPLI, ICONE_APPLI, ECRAN_PRINCIPAL } from '$lib/config.js'
  import Rail from '$lib/components/Rail.svelte'
  import Changelog from '$lib/components/Changelog.svelte'
  import Connexion from './pages/Connexion.svelte'
  import ATraiter from './pages/ATraiter.svelte'
  import Synthese from './pages/Synthese.svelte'
  import Services from '$lib/services/Services.svelte'   // 0.10.0 : écran commun (contrat 3)
  import Reglages from './pages/Reglages.svelte'
  import Composants from './pages/Composants.svelte'
  import Documents from './pages/Documents.svelte'

  // Menu : À traiter, puis le travail de l'appli, puis Connexion et Réglages
  const onglets = [
    { page: 'a-traiter', nom: 'À traiter', icone: ListTodo },
    { page: 'synthese', nom: 'Synthèse', icone: LayoutGrid },
    { page: 'connexion', nom: 'Connexion', icone: Network },
    { page: 'reglages', nom: 'Réglages', icone: SlidersHorizontal },
  ]
  // Liens secondaires : au bas du rail (PC), en bas de Réglages (iPhone)
  const liens = [
    { page: 'documents', nom: 'Documents', icone: BookOpen },
    { page: 'composants', nom: 'Composants', icone: Shapes },
  ]
  const connues = [...onglets, ...liens].map((o) => o.page)

  let connecte = $state(null) // null : on ne sait pas encore
  let session = $state({ version: '', lecture_seule: false, origine_lecture_seule: '' })
  let page = $state(lirePage())
  let aTraiter = $state(0)
  let changelog = $state(false)
  let retourFocus = $state(null)
  function ouvrirChangelog() { retourFocus = document.activeElement; changelog = true }

  // Adresse vide : écran principal. Adresse connue : cet écran (le « ?tuile=… » d'un lien de l'Anneau est ignoré ici).
  function lirePage() {
    const p = location.hash.replace(/^#\/?/, '').split('?')[0]
    if (!p) return ECRAN_PRINCIPAL
    if (connues.includes(p)) return p
    // Adresse inconnue : on la réécrit vers l'écran principal, pour que l'adresse affichée dise vrai (et se partage juste)
    history.replaceState(null, '', '#/' + ECRAN_PRINCIPAL)
    return ECRAN_PRINCIPAL
  }

  const entrees = $derived(onglets.map((o) => (o.page === 'a-traiter' && aTraiter > 0 ? { ...o, compteur: aTraiter } : o)))

  async function verifier() {
    try {
      const s = await api.get('/api/session')
      session = s
      connecte = s.connecte
      if (connecte) lireATraiter()
    } catch {
      connecte = false
    }
  }

  async function lireATraiter() {
    try { aTraiter = (await api.get('/api/maison/a-traiter')).total ?? 0 } catch { /* le compteur se tait */ }
  }

  async function deconnecter() {
    try { await api.post('/api/deconnexion') } catch { /* déjà déconnecté */ }
    connecte = false
  }

  onMount(() => {
    verifier()
    const id = setInterval(() => { if (connecte) lireATraiter() }, 60000)
    return () => clearInterval(id)
  })
</script>

<svelte:window onhashchange={() => (page = lirePage())} />

{#if connecte === false}
  <Connexion onconnecte={verifier} />
{:else if connecte}
  <!-- Modale ouverte : tout le reste est inerte (ni focus, ni lecteur d'écran, ni clic derrière le panneau) -->
  <div class="md:pl-52" inert={changelog}>
    <Rail nom={NOM_APPLI} icone={ICONE_APPLI} {entrees} {liens} {page} version={session.version} onversion={ouvrirChangelog} />

    <main
      class="mx-auto max-w-5xl px-[max(1rem,env(safe-area-inset-left))] pt-[calc(1.25rem+env(safe-area-inset-top))] pb-[calc(6rem+env(safe-area-inset-bottom))] md:px-8 md:pt-8 md:pb-10"
    >
      {#key page}
        <div in:fly={{ y: 6, duration: 180 }}>
          {#if page === 'documents'}
            <Documents />
          {:else if page === 'composants'}
            <Composants />
          {:else if page === 'connexion'}
            <Services lectureSeule={session.lecture_seule} ondeconnecte={() => (connecte = false)} />
          {:else if page === 'reglages'}
            <Reglages {session} {deconnecter} {liens} onversion={ouvrirChangelog} />
          {:else if page === 'a-traiter'}
            <ATraiter onmaj={(n) => (aTraiter = n)} />
          {:else}
            <Synthese ondeconnecte={() => (connecte = false)} />
          {/if}
        </div>
      {/key}
    </main>
  </div>
  <Changelog ouvert={changelog} retour={retourFocus} onferme={() => (changelog = false)} />
{/if}
