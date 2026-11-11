/** UI icons: mx-icons, linear unless bold is asked for. */
import type { CSSProperties } from 'react'
import { ICONS } from './icons'

export default function Icon({ name, size = 20, bold, className, style }: { name: string; size?: number; bold?: boolean; className?: string; style?: CSSProperties }) {
  return <svg className={className} style={style} width={size} height={size} viewBox="0 0 24 24" fill="none" aria-hidden="true" dangerouslySetInnerHTML={{ __html: (bold ? ICONS[name]?.b : ICONS[name]?.l) ?? '' }} />
}
