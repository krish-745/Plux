import { mixHex } from '@/bot/skins'

/**
 * What a character is made of. Geometry and timing stay in the engine.
 * Material follows Caddy: flat matte surfaces, a hard highlight along the top edge,
 * a hard edge below, or die-cut paper like its scrapbook photos.
 */
export interface Tone {
  id: string
  hex: string
}

export const TONES: Tone[] = [
  { id: 'Butter', hex: '#f9f2ae' },
  { id: 'Marigold', hex: '#c9742a' },
  { id: 'Pine', hex: '#457958' },
  { id: 'Pistachio', hex: '#bed599' },
  { id: 'Cornflower', hex: '#96c5f9' },
  { id: 'Navy', hex: '#254b84' },
  { id: 'Rose', hex: '#c29b92' },
  { id: 'Chestnut', hex: '#a96948' },
  { id: 'Off-white', hex: '#f4f1ec' }
]

export type Material = 'moulded' | 'sticker'
export type Furniture = 'none' | 'glasses' | 'sprout'

export interface AvatarSkin {
  material: Material
  furniture: Furniture
  top: string
  main: string
  lip: string
  edge: string
  eye: string
  paper: string
  frame: string
  leaf: string
  notif: string
  rings: string[]
}

function luminance(hex: string): number {
  const v = parseInt(hex.slice(1), 16)
  return (0.2126 * ((v >> 16) & 255) + 0.7152 * ((v >> 8) & 255) + 0.0722 * (v & 255)) / 255
}

export function makeSkin(material: Material, furniture: Furniture, hex: string): AvatarSkin {
  return {
    material,
    furniture,
    top: mixHex(hex, '#ffffff', 0.14),
    main: hex,
    lip: mixHex(hex, '#ffffff', 0.5),
    edge: mixHex(hex, '#1e1e1e', 0.34),
    eye: luminance(hex) > 0.42 ? '#1e1e1e' : '#f4f1ec',
    paper: '#f4f1ec',
    frame: '#40242b',
    leaf: '#bed599',
    notif: '#615cf5',
    rings: ['#615cf5', '#96c5f9', '#bed599', '#f9f2ae', '#c9742a', '#c8b3d3']
  }
}

export interface Character {
  id: string
  name: string
  shape: string
  material: Material
  furniture: Furniture
  tone: string
}

export const CHARACTERS: Character[] = [
  { id: 'sticker', name: 'Sticker', shape: 'funda-sticker', material: 'sticker', furniture: 'none', tone: '#f9f2ae' },
  { id: 'professor', name: 'Professor', shape: 'funda-professor', material: 'moulded', furniture: 'glasses', tone: '#c9742a' },
  { id: 'sprout', name: 'Sprout', shape: 'funda-sprout', material: 'moulded', furniture: 'sprout', tone: '#457958' }
]
