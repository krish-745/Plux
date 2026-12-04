/**
 * The A/B switches for the visual direction (dev only, set from the switcher or the URL).
 *   look:  'glass' is the current look; 'desk' is the Night desk direction (paper on walnut, no decorative glass).
 *   icons: 'mx' the old mx-icons; 'plux' our own set (draw-icons, icons.yaml); 'kubai' Kubai two-tone.
 *   ground (desk only): 'toner' a still tile of ASCII grain; 'field' a live Allo-glyph field that drifts and answers the cursor;
 *          'lens' the live field with every panel a glass lens over it (AsciiField.tsx).
 * `?look=desk&icons=kubai&ground=lens` sets them for a visit; the switcher saves them for the next one.
 */
import { proxy, subscribe } from 'valtio/vanilla'

export type Look = 'glass' | 'ascii' | 'desk'
export type IconSet = 'mx' | 'plux' | 'kubai'
export const LOOKS: { id: Look; label: string }[] = [
  { id: 'ascii', label: 'Glass, ASCII glow' },
  { id: 'glass', label: 'Glass (as before)' },
  { id: 'desk', label: 'Night desk' }
]
export type Ground = 'toner' | 'field' | 'lens'
export const GROUNDS: { id: Ground; label: string }[] = [
  { id: 'toner', label: 'Still toner' },
  { id: 'field', label: 'Live field' },
  { id: 'lens', label: 'Live field, glass lenses' }
]
export const ICON_SETS: { id: IconSet; label: string }[] = [
  { id: 'mx', label: 'mx-icons (old)' },
  { id: 'plux', label: 'Plux, Allo weight' },
  { id: 'kubai', label: 'Kubai two-tone' }
]

function read<T extends string>(key: string, ok: readonly T[], fallback: T): T {
  try {
    const q = new URLSearchParams(location.search).get(key)
    if (q && ok.includes(q as T)) return q as T
    const s = localStorage.getItem(`plux-${key}`)
    if (s && ok.includes(s as T)) return s as T
  } catch {
    /* No storage: the default holds. */
  }
  return fallback
}

const browser = typeof window !== 'undefined'
/* 2026-11-30 (later): our own Plux set is the default (product lead; taste.md > Icons). Kubai stays as an A/B option.
   Earlier visits saved 'mx' or 'kubai', so forget that saved choice once; a set picked after this is kept. */
if (browser) {
  try {
    if (localStorage.getItem('plux-icons-v') !== '3') {
      localStorage.removeItem('plux-icons')
      localStorage.setItem('plux-icons-v', '3')
    }
  } catch {
    /* No storage: the default holds. */
  }
}
export const look = proxy({
  /* The look is never remembered. The product is glass with its glow from below, now set in ASCII ('ascii', the default);
     ?look=glass shows it as before and ?look=desk the shelved Night desk, so a test can never leave someone stuck in one. */
  look: browser ? (({ desk: 'desk', glass: 'glass' } as Record<string, Look>)[new URLSearchParams(location.search).get('look') ?? ''] ?? 'ascii') : ('ascii' as Look),
  icons: browser ? read<IconSet>('icons', ['mx', 'plux', 'kubai'], 'plux') : ('plux' as IconSet),
  ground: browser ? read<Ground>('ground', ['toner', 'field', 'lens'], 'lens') : ('lens' as Ground)
})

if (browser) {
  const apply = () => {
    document.documentElement.dataset.look = look.look
    document.documentElement.dataset.icons = look.icons
    document.documentElement.dataset.ground = look.ground
    try {
      localStorage.removeItem('plux-look')
      localStorage.setItem('plux-icons', look.icons)
      localStorage.setItem('plux-ground', look.ground)
    } catch {
      /* The choice still holds for this visit. */
    }
  }
  apply()
  subscribe(look, apply)
}
