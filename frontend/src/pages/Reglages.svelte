<script>
  // « Réglages » (socle 0.17.0, format.md § 8) : seulement ce qui est propre à l'appli, regroupé par fonction ; puis le commun,
  // toujours dans cet ordre : Restaurer les réglages, Journal, lignes d'état, version et déconnexion.
  //  - Un bloc par groupe de fonction, un seul « Enregistrer » par bloc ; en pourtour seul tant que rien n'a changé.
  //  - Un réglage qui concerne un autre service va sur la fiche de ce service dans Connexion, pas ici.
  //  - Un réglage SECRET n'est jamais renvoyé par le serveur : on reçoit { regle, fin } et l'écran montre « Réglé (…abcd) »
  //    et un champ « Remplacer » vide ; un champ laissé vide ne change rien ; « Effacer » (appui maintenu) le vide.
  //  - Aucun nom de variable, d'identifiant ni de date au format machine à l'écran.
  import { onMount } from 'svelte'
  import { api } from '$lib/api.js'
  import { NOM_APPLI } from '$lib/config.js'
  import { dateCourte } from '$lib/dates.ts'
  import { Button } from '$lib/components/ui/button/index.js'
  import Champ from '$lib/components/Champ.svelte'
  import Interrupteur from '$lib/components/Interrupteur.svelte'
  import BoutonMaintenu from '$lib/components/BoutonMaintenu.svelte'
  import Journal from '$lib/components/Journal.svelte'

  let { session, deconnecter, onversion = () => {}, liens = [] } = $props()

  // Noms affichés des réglages : UNE seule table, celle du serveur (REGLAGES_LIBELLES, rendue par GET /api/reglages dans
  // `noms`), la même que celle du Journal. Tant qu'elle n'est pas lue, ou pour une clé inconnue : jamais le nom technique.
  let noms = $state({})
  const nom = (cle) => noms[cle] ?? 'Un autre réglage'

  // ------------------------------------------------------------ réglages (groupe « Synthèse »)
  let reglages = $state(null)
  let brouillon = $state({ message_accueil: '', afficher_mesures: true })
  let messageReglages = $state('')
  let enregistrement = $state(false)
  let journal = $state(null)           // le Journal est rechargé par journal.lire(), jamais recréé (F16)
  const modifie = $derived(
    !!reglages && (brouillon.message_accueil !== reglages.message_accueil || brouillon.afficher_mesures !== reglages.afficher_mesures),
  )

  // ------------------------------------------------------------ réglage secret (groupe « Alertes »)
  let secret = $state({ regle: false, fin: '' })
  let remplacer = $state('')
  let erreurSecret = $state('')
  let messageSecret = $state('')
  let enregistrementSecret = $state(false)
  const secretModifie = $derived(remplacer.trim() !== '')

  function prendre(r, tableau) {
    if (tableau) noms = tableau
    reglages = { message_accueil: r.message_accueil ?? '', afficher_mesures: r.afficher_mesures ?? true }
    brouillon = { ...reglages }
    const s = r.webhook_demo
    secret = s && typeof s === 'object' ? { regle: !!s.regle, fin: s.fin || '' } : { regle: !!s, fin: '' }
  }

  async function lireReglages() {
    try {
      { const rep = await api.get('/api/reglages'); prendre(rep.reglages, rep.noms) }
    } catch (err) {
      messageReglages = err.message
    }
  }

  async function enregistrer(e) {
    e.preventDefault()
    enregistrement = true
    try {
      prendre((await api.put('/api/reglages', { ...brouillon })).reglages)
      messageReglages = 'Réglages enregistrés.'
      journal?.lire()
    } catch (err) {
      messageReglages = err.message
    }
    enregistrement = false
  }

  async function enregistrerSecret(e) {
    e.preventDefault()
    const v = remplacer.trim()
    erreurSecret = ''
    if (/^[•…]/.test(v)) { erreurSecret = 'Écris l\'adresse en entier : un texte masqué ne peut pas la remplacer.'; return }
    enregistrementSecret = true
    try {
      prendre((await api.put('/api/reglages', { webhook_demo: v })).reglages)
      remplacer = ''
      messageSecret = 'Adresse enregistrée.'
      journal?.lire()
    } catch (err) {
      if (err.champ) erreurSecret = err.message
      else messageSecret = err.message
    }
    enregistrementSecret = false
  }

  async function effacerSecret() {
    try {
      prendre((await api.put('/api/reglages', { webhook_demo: null })).reglages)
      remplacer = ''
      erreurSecret = ''
      messageSecret = 'Adresse effacée.'
      journal?.lire()
    } catch (err) {
      messageSecret = err.message
    }
  }

  // ------------------------------------------------------------ restaurer
  let dates = $state(null)          // null : pas encore demandé
  let choisie = $state('')
  let apercu = $state(null)         // { le, version, differences }
  let confirmer = $state(false)
  let messageRestaurer = $state('')
  let attente = $state(false)
  let lectureDates = $state(false)

  async function lireDates() {
    messageRestaurer = ''
    lectureDates = true
    try {
      dates = (await api.get('/api/restaurer')).dates
      if (dates.length && !choisie) await choisir(dates[0])
    } catch (err) {
      dates = []
      messageRestaurer = err.message
    }
    lectureDates = false
  }

  async function choisir(le) {
    choisie = le
    apercu = null
    confirmer = false
    messageRestaurer = ''
    if (!le) return
    try {
      apercu = await api.get('/api/restaurer?le=' + encodeURIComponent(le))
    } catch (err) {
      messageRestaurer = err.message
    }
  }

  async function restaurer() {
    attente = true
    try {
      const r = await api.post('/api/restaurer', { le: choisie })
      prendre(r.reglages)
      messageRestaurer = `${r.appliques.length} réglage${r.appliques.length > 1 ? 's' : ''} restauré${r.appliques.length > 1 ? 's' : ''}`
        + (r.ignores.length ? ` ; ignoré${r.ignores.length > 1 ? 's' : ''} (valeur d'une autre version) : ${r.ignores.map(nom).join(', ')}.` : '.')
      apercu = { ...apercu, differences: [] }
      journal?.lire()
    } catch (err) {
      messageRestaurer = err.message
    }
    confirmer = false
    attente = false
  }

  function valeur(v) {
    if (v === true) return 'oui'
    if (v === false) return 'non'
    if (v === '' || v === null || v === undefined) return '(vide)'
    if (Array.isArray(v)) return v.length ? v.join(', ') : '(vide)'
    if (typeof v === 'object') return v.regle ? 'réglé' : '(vide)'
    return String(v)
  }

  // ------------------------------------------------------------ lignes d'état (GET /api/etat)
  let etat = $state(null)
  let erreurEtat = $state(false)
  async function lireEtat() {
    try { etat = await api.get('/api/etat') } catch { erreurEtat = true }
  }
  const lectureSeule = $derived(etat ? etat.lecture_seule : session.lecture_seule)

  onMount(() => {
    lireReglages()
    lireEtat()
  })
</script>

<header class="mb-5">
  <h1 class="titre">Réglages</h1>
</header>

<div class="grid gap-3 md:grid-cols-2 md:gap-4">
  <section class="flex min-w-0 flex-col gap-4 rounded-2xl border bg-card p-5" aria-label="Réglages">
    <div>
      <h2 class="text-intertitre font-semibold">Réglages</h2>
      <p class="mt-1 text-secondaire text-muted-foreground">Ils se changent ici. L'Anneau en garde une copie chaque nuit.</p>
    </div>
    {#if !reglages}
      <p class="text-secondaire text-muted-foreground" role="status">{messageReglages || 'Lecture des réglages…'}</p>
    {:else}
      <form class="flex flex-col gap-4" onsubmit={enregistrer}>
        <Champ label={nom('message_accueil')}>
          <input
            id="message-accueil"
            type="text"
            maxlength="200"
            placeholder="Affiché en tête de la Synthèse"
            bind:value={brouillon.message_accueil}
            class="h-11 min-w-0 rounded-lg border border-input bg-transparent px-3 text-courant outline-none focus:border-ring md:h-10"
          />
        </Champ>
        <div class="flex items-center justify-between gap-3 text-secondaire">
          <span id="libelle-mesures">{nom('afficher_mesures')}</span>
          <Interrupteur bind:coche={brouillon.afficher_mesures} libelleId="libelle-mesures" />
        </div>
        <div class="flex flex-wrap items-center gap-3">
          <Button type="submit" attente={!modifie} disabled={enregistrement}>{enregistrement ? 'Enregistrement…' : 'Enregistrer'}</Button>
          {#if messageReglages}<p class="text-secondaire" role="status">{messageReglages}</p>{/if}
        </div>
      </form>
    {/if}
  </section>

  <section class="flex min-w-0 flex-col gap-4 rounded-2xl border bg-card p-5" aria-label="Alertes">
    <div>
      <h2 class="text-intertitre font-semibold">Alertes</h2>
      <p class="mt-1 text-secondaire text-muted-foreground">L'adresse où l'appli envoie ses alertes. Elle ne s'affiche jamais en entier : tu peux la remplacer, pas la relire.</p>
    </div>
    {#if !reglages}
      <p class="text-secondaire text-muted-foreground" role="status">Lecture des réglages…</p>
    {:else}
      <form class="flex flex-col gap-4" onsubmit={enregistrerSecret}>
        <p class="text-secondaire" data-etat-secret>
          {nom('webhook_demo')} :
          {#if secret.regle}<span class="font-medium">Réglée{secret.fin ? ` (…${secret.fin})` : ''}</span>{:else}<span class="text-muted-foreground">pas encore réglée</span>{/if}
        </p>
        <Champ label={secret.regle ? 'Remplacer' : 'Régler'} erreur={erreurSecret}>
          <input
            id="remplacer-secret"
            type="password"
            autocomplete="new-password"
            autocapitalize="off"
            spellcheck="false"
            placeholder={secret.regle ? 'Laisse vide pour ne rien changer' : ''}
            bind:value={remplacer}
            class="h-11 min-w-0 rounded-lg border border-input bg-transparent px-3 text-courant outline-none focus:border-ring aria-invalid:border-destructive md:h-10"
          />
        </Champ>
        <div class="flex flex-wrap items-center gap-3">
          <Button type="submit" attente={!secretModifie} disabled={enregistrementSecret}>{enregistrementSecret ? 'Enregistrement…' : 'Enregistrer'}</Button>
          {#if secret.regle}<BoutonMaintenu forme="bouton" nom="Effacer" onconfirme={effacerSecret} />{/if}
          {#if messageSecret}<p class="text-secondaire" role="status">{messageSecret}</p>{/if}
        </div>
      </form>
    {/if}
  </section>

  <section class="flex min-w-0 flex-col gap-4 rounded-2xl border bg-card p-5 md:col-span-2" aria-label="Restaurer les réglages">
    <div>
      <h2 class="text-intertitre font-semibold">Restaurer les réglages</h2>
      <p class="mt-1 text-secondaire text-muted-foreground">Reprendre les réglages d'un jour gardé par l'Anneau. Seuls les réglages de l'appli changent.</p>
    </div>
    {#if dates === null}
      <div><Button variant="outline" onclick={lireDates} disabled={lectureDates}>{lectureDates ? 'Lecture…' : 'Voir les sauvegardes'}</Button></div>
    {:else if dates.length === 0}
      <p class="text-secondaire text-muted-foreground" role="status">{messageRestaurer || "L'Anneau n'a encore aucune sauvegarde de cette appli."}</p>
      <div><Button variant="outline" onclick={lireDates} disabled={lectureDates}>Vérifier</Button></div>
    {:else}
      <Champ label="Sauvegarde du">
        <select
          id="date-sauvegarde"
          value={choisie}
          onchange={(e) => choisir(e.currentTarget.value)}
          class="h-11 min-w-0 rounded-lg border border-input bg-card px-3 text-courant outline-none focus:border-ring md:h-10"
        >
          {#each dates as d}<option value={d}>{dateCourte(d)}</option>{/each}
        </select>
      </Champ>
      {#if apercu}
        {#if apercu.differences.length === 0}
          <p class="text-secondaire text-muted-foreground">Rien ne diffère des réglages actuels.</p>
        {:else}
          <ul class="flex flex-col divide-y rounded-xl border" aria-label="Différences">
            {#each apercu.differences as d}
              <li class="flex min-w-0 flex-col gap-0.5 px-3 py-2 text-secondaire">
                <span class="font-medium">{nom(d.cle)}</span>
                <span class="min-w-0 break-words text-muted-foreground">
                  {valeur(d.actuel)} <span aria-hidden="true">→</span><span class="sr-only">devient</span> <span class="text-foreground">{valeur(d.sauve)}</span>
                </span>
              </li>
            {/each}
          </ul>
          {#if confirmer}
            <div class="flex flex-wrap items-center gap-2" role="group" aria-label="Confirmer la restauration">
              <span class="text-secondaire">Remplacer {apercu.differences.length} réglage{apercu.differences.length > 1 ? 's' : ''} ?</span>
              <Button variant="valider" onclick={restaurer} disabled={attente}>Confirmer</Button>
              <Button variant="outline" onclick={() => (confirmer = false)}>Annuler</Button>
            </div>
          {:else}
            <div><Button onclick={() => (confirmer = true)}>Restaurer</Button></div>
          {/if}
        {/if}
      {/if}
      {#if messageRestaurer}<p class="text-secondaire" role="status">{messageRestaurer}</p>{/if}
    {/if}
  </section>

  <div class="min-w-0 md:col-span-2"><Journal bind:this={journal} /></div>

  <section class="rounded-2xl border bg-card p-5 md:col-span-2" aria-label="État">
    <h2 class="text-intertitre font-semibold">État</h2>
    <dl class="mt-3 grid gap-x-6 gap-y-2 text-secondaire sm:grid-cols-[auto_1fr]">
      <dt class="text-muted-foreground">Données</dt>
      <dd>{#if etat}{etat.donnees_ecriture ? 'écriture possible' : 'écriture refusée'}{:else if erreurEtat}état indisponible{:else}lecture…{/if}</dd>
      <dt class="text-muted-foreground">Écriture</dt>
      <dd>{lectureSeule ? 'lecture seule' : 'permise'}</dd>
    </dl>
    {#if lectureSeule}
      <p class="mt-2 text-secondaire text-muted-foreground">L'appli lit tout mais n'écrit nulle part hors de chez elle. Les réglages restent modifiables : ils sont à l'appli.</p>
    {/if}
  </section>

  {#if liens.length}
    <!-- iPhone : les écrans rarement utiles ne sont pas dans la barre du bas, on les trouve ici (sur PC, au bas du rail) -->
    <section class="rounded-2xl border bg-card p-5 md:hidden" aria-label="Autres écrans">
      <h2 class="text-intertitre font-semibold">Autres écrans</h2>
      <ul class="mt-2 flex flex-col">
        {#each liens as l (l.page)}
          {@const Icone = l.icone}
          <li><a href={'#/' + l.page} class="flex h-11 items-center gap-3 text-courant"><Icone class="size-4 text-muted-foreground" aria-hidden="true" />{l.nom}</a></li>
        {/each}
      </ul>
    </section>
  {/if}
</div>

<p class="mt-6 flex items-center justify-between gap-3 text-secondaire text-muted-foreground">
  <Button variant="ghost" onclick={onversion} aria-haspopup="dialog" aria-label={`Nouveautés de la version ${session.version}`}>{NOM_APPLI} {session.version}</Button>
  <Button variant="outline" onclick={deconnecter}>Se déconnecter</Button>
</p>
