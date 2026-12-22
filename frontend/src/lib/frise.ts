// Parcours en frise (socle 0.19.0, format.md § 14) : types, mots et aides d'affichage de FriseEtapes.svelte.
// Fichier commun, signé : ne pas le retoucher dans une appli (le corriger dans le socle, puis rediffuser).
// Rien ici ne calcule : ni statut, ni date, ni montant. Chaque appli calcule ses étapes et les donne prêtes.
import { dateCourte } from './dates.ts'

export type StatutEtape = 'fait' | 'en_cours' | 'manque' | 'a_venir' | 'sans_objet' | 'date_passee'

export type ConfianceDate = 'vert' | 'orange' | 'rouge'

export interface Etape {
  id: string // stable, jamais affiché
  nom: string
  statut: StatutEtape
  date?: string | null // ISO ; null = « date non publiée » ; absent = l'étape n'a pas de date
  confiance?: ConfianceDate // de CETTE date
  detail?: string // une phrase sous le nom (dit qui agit)
  force?: string | null // date de la confirmation à la main
  retiree?: string | null // date où la confirmation est tombée
}

/** Un statut est toujours dit en mots, jamais par la seule couleur. */
export const MOTS_STATUT: Record<StatutEtape, string> = {
  fait: 'Fait',
  en_cours: 'En cours',
  manque: 'Il manque quelque chose',
  a_venir: 'À venir',
  sans_objet: 'Sans objet',
  date_passee: 'Date passée',
}

/** La date telle qu'elle s'écrit : « 27 mai 2027 », « date non publiée », ou rien si l'étape n'a pas de date. */
export function libelleDate(etape: Etape): string {
  if (etape.date === undefined) return ''
  return dateCourte(etape.date) || 'date non publiée'
}

/**
 * Ce qu'il faut savoir de la date, en petit texte neutre (jamais en couleur : orange et rouge disent un statut), ou
 * chaîne vide. Une date vérifiée ne dit rien ; une date absente s'écrit déjà « date non publiée » (libelleDate).
 */
export function mentionDate(etape: Etape): string {
  if (!dateCourte(etape.date)) return ''
  if (etape.confiance === 'orange') return 'date provisoire'
  if (etape.confiance === 'rouge') return 'date non vérifiée'
  return ''
}

/** « confirmé à la main le … », ou chaîne vide. */
export function phraseForce(etape: Etape): string {
  const le = dateCourte(etape.force)
  return le ? `confirmé à la main le ${le}` : ''
}

/** « confirmation retirée le … : les données ont changé », ou chaîne vide. */
export function phraseRetiree(etape: Etape): string {
  const le = dateCourte(etape.retiree)
  return le ? `confirmation retirée le ${le} : les données ont changé` : ''
}

/**
 * L'étape en cours. `courante` (l'appli sait quelle est la sienne, dates d'ouverture comprises) l'emporte ; `null` dit
 * qu'il n'y en a pas. Sans elle, repli sur les seuls statuts : la première « en cours », sinon « il manque », sinon
 * « à venir », sinon « date passée » (une date passée ne masque jamais ce qui reste à faire).
 */
export function etapeCourante(etapes: Etape[], courante?: string | null): Etape | null {
  if (courante === null) return null
  const donnee = etapes.find((e) => e.id === courante)
  if (donnee) return donnee
  for (const statut of ['en_cours', 'manque', 'a_venir', 'date_passee'] as StatutEtape[]) {
    const e = etapes.find((x) => x.statut === statut)
    if (e) return e
  }
  return null
}

/** La première étape après `etape` qui n'est ni faite ni sans objet, ou null. */
export function etapeSuivante(etapes: Etape[], etape: Etape | null): Etape | null {
  if (!etape) return null
  const rang = etapes.findIndex((e) => e.id === etape.id)
  if (rang < 0) return null
  return etapes.slice(rang + 1).find((e) => e.statut !== 'fait' && e.statut !== 'sans_objet') ?? null
}
// empreinte: afbfc8987f608f32
