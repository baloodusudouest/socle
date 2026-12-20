<script>
  // « À traiter » (socle 0.17.0) : une tuile par type de chose à faire, avec son nombre ; une tuile à 0 ne s'affiche pas ;
  // tout à 0 : « Rien à traiter », sans bouton. Lu sur GET /api/maison/a-traiter (le même calcul que celui de l'Anneau).
  // Le socle n'a qu'une tuile possible : le dossier de données qui refuse l'écriture (id « donnees », jamais acceptable).
  // L'Anneau ouvre cet écran sur une tuile par « #/a-traiter?tuile=<id> » (AllerALaTuile).
  import { onMount } from 'svelte'
  import { api } from '$lib/api.js'
  import Tuile from '$lib/components/Tuile.svelte'
  import Attente from '$lib/components/Attente.svelte'
  import Vide from '$lib/components/Vide.svelte'
  import { Button } from '$lib/components/ui/button/index.js'
  import AllerALaTuile from '$lib/services/AllerALaTuile.svelte'

  let { onmaj = () => {} } = $props()
  let donnees = $state(null)
  let erreur = $state('')
  let lecture = $state(false)

  async function lire() {
    lecture = true
    try {
      donnees = await api.get('/api/maison/a-traiter')
      erreur = donnees.erreur || ''
      onmaj(donnees.total ?? 0)
    } catch (err) {
      erreur = err.message
    }
    lecture = false
  }

  onMount(() => {
    lire()
    const id = setInterval(lire, 30000)
    return () => clearInterval(id)
  })

  const tuiles = $derived((donnees?.tuiles ?? []).filter((t) => t.nombre > 0))
</script>

<header class="mb-5">
  <h1 class="titre">À traiter</h1>
</header>

{#if erreur && !donnees?.tuiles?.length}
  <Vide titre="Le calcul ne s'est pas fait." texte={erreur} action={{ libelle: 'Vérifier', onclick: lire }} />
{:else if !donnees}
  <Attente nombre={2} libelle="Lecture de ce qui attend…" />
{:else if tuiles.length === 0}
  <Vide ton="calme" titre="Rien à traiter." />
{:else}
  <div class="grid grid-cols-2 gap-3 md:grid-cols-3 md:gap-4">
    {#each tuiles as t (t.id)}
      <div id={t.id} class="min-w-0 outline-none" tabindex="-1">
        <Tuile etiquette={t.nom} class="h-full">
          <p class="chiffre text-affiche">{t.nombre}</p>
        </Tuile>
      </div>
    {/each}
  </div>
  {#if lecture}<p class="sr-only" role="status">Mise à jour…</p>{/if}
{/if}
<AllerALaTuile pret={!!donnees} />
