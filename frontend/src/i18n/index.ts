import { proxy, subscribe } from 'valtio/vanilla'
import { ecris, lis } from '@/ui/stockage'
import { formePlurielle, interpoler } from './format'
import { choisirLangue, estLangue, type Langue, tagDe } from './langues'
import fr from './locales/fr'
import en from './locales/en'
import zh from './locales/zh'

export { LANGUES, type Langue } from './langues'

/**
 * `Record<Langue, typeof fr>` et pas un objet libre : ajouter une langue a
 * `LANGUES` sans ecrire son dictionnaire devient une erreur de compilation.
 */
const dictionnaires: Record<Langue, typeof fr> = { fr, en, zh }

/**
 * Chemins pointes du dictionnaire. C'est ce type qui fait que `t('reglage.x')`
 * ne compile pas : la signature de `t` n'accepte rien d'autre qu'une cle qui
 * existe vraiment dans `fr.ts`.
 */
type Chemins<T, P extends string = ''> = {
  [K in keyof T & string]: T[K] extends string ? `${P}${K}` : Chemins<T[K], `${P}${K}.`>
}[keyof T & string]

export type Cle = Chemins<typeof fr>

const etat = proxy({
  courante: choisirLangue(lis('langue'), navigator.languages ?? [navigator.language]) as Langue
})
/** Store a component tracks (`useTrack(i18n)`) to re-render when the language changes. */
export const i18n = etat

/**
 * Langue courante, en lecture et en ecriture (`v-model` compris).
 *
 * L'ecriture seule ecrit dans le stockage : la langue DETECTEE ne s'y inscrit
 * pas. Sans cette distinction, un premier passage depuis l'Angleterre figerait
 * l'anglais pour toujours, alors que la detection doit rester une hypothese
 * qu'on refait a chaque visite tant que l'utilisateur n'a pas tranche.
 */
export const langue = {
  get value(): Langue {
    return etat.courante
  },
  set value(valeur: Langue) {
    if (!estLangue(valeur)) return
    etat.courante = valeur
    ecris('langue', valeur)
  }
}

const dictionnaire = () => dictionnaires[etat.courante]

/** Etiquette BCP 47 de la langue courante, pour `Intl` et l'attribut `lang`. */
const tag = () => tagDe(etat.courante)

/**
 * L'attribut `lang` du document suit la langue : c'est lui qui fait choisir la
 * bonne voix au lecteur d'ecran et les bonnes regles de cesure. Le titre de
 * l'onglet, lui, reste celui de la page Next (`metadata`) : le studio bloub qui
 * le reecrivait n'est plus la.
 */
const suisLangue = () => {
  document.documentElement.lang = tag()
}
subscribe(etat, suisLangue, true)
suisLangue()

/** Les formateurs sont chers a construire et relus a chaque image de la piste. */
const formateurs = new Map<string, Intl.NumberFormat>()

function formateur(cle: string, options: Intl.NumberFormatOptions): Intl.NumberFormat {
  const memo = `${tag()}:${cle}`
  let f = formateurs.get(memo)
  if (!f) {
    f = new Intl.NumberFormat(tag(), options)
    formateurs.set(memo, f)
  }
  return f
}

/**
 * Nombre dans la convention de la langue. Indispensable pour les durees : le
 * separateur decimal est une virgule en francais et un point en anglais, et le
 * `.replace('.', ',')` qui tenait lieu de formatage etait donc faux des qu'on
 * quittait le francais.
 */
export function nombre(valeur: number, decimales = 0): string {
  return formateur(`n${decimales}`, {
    minimumFractionDigits: decimales,
    maximumFractionDigits: decimales
  }).format(valeur)
}

/**
 * Pourcentage, depuis une fraction. Le francais insere une espace insecable
 * avant le signe, l'anglais et le chinois le collent — `Intl` connait la regle,
 * la concatenation non.
 */
export function pourcentage(fraction: number): string {
  return formateur('%', { style: 'percent', maximumFractionDigits: 0 }).format(fraction)
}

function brut(cle: Cle): string {
  const noeud = cle
    .split('.')
    .reduce<unknown>((n, k) => (n as Record<string, unknown>)[k], dictionnaire())
  return noeud as string
}

/** `t('panel.shape')`, `t('cycles.menuRenameAria', { name })`. */
export function t(cle: Cle, valeurs?: Record<string, string | number>): string {
  return interpoler(brut(cle), valeurs)
}

/** Pluriel : `n` est toujours disponible comme `{n}` dans le gabarit. */
export function pluriel(cle: Cle, n: number, valeurs?: Record<string, string | number>): string {
  return interpoler(formePlurielle(brut(cle), n, tag()), { n, ...valeurs })
}

/**
 * Nom d'un montage. Un nom vide est celui du montage d'amorce, que l'utilisateur
 * n'a jamais nomme : il suit donc la langue. Type structurel plutot que `Cycle`
 * importe, pour que la couche i18n ne depende pas de `src/bot/`.
 */
export function nomDeCycle(cycle: { name: string }): string {
  return cycle.name || t('cycles.defaultName')
}

/** Duree lisible : `2,4 s`, `2.4 s`, `2.4 秒`. */
export function secondes(valeur: number): string {
  return t('units.seconds', { n: nombre(valeur, 1) })
}

/**
 * Meme duree, serree, pour la graduation de la regle : elle est chiffree tous
 * les 52 px et une espace de plus y ferait chevaucher les etiquettes.
 */
export function secondesCourtes(valeur: number, decimales: number): string {
  return t('units.secondsShort', { n: nombre(valeur, decimales) })
}
