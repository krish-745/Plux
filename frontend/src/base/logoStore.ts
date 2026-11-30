import { proxy } from 'valtio/vanilla'

/** Which logo shows. `auto` is the brand rule (Logo.tsx); the others are forced from DialKit for review. */
export type LogoVariant = 'auto' | 'word' | 'braced' | 'lockup' | 'full' | 'mascot'
export const LOGO_VARIANTS: LogoVariant[] = ['auto', 'word', 'braced', 'lockup', 'full', 'mascot']

/** `avatars` counts the Plux avatars on screen right now; FundaAvatar keeps it current. */
export const logo = proxy({ override: 'auto' as LogoVariant, avatars: 0 })
