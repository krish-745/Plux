/**
 * The student's pass: the react-bits Lanyard with a card face Flow redraws as answers arrive. Changing the face
 * repaints the texture without resetting the swing, so the card stays in the student's hand while it fills in.
 */
import { useEffect, useMemo, useState } from 'react'
import Lanyard from './Lanyard'
import './Lanyard.css'
import { back, fontsReady, front, strap, type BackFace, type CardFace } from './badge'

export interface PassProps {
  face: CardFace
  /** what the back prints (You: Plux's side and a few counts) */
  rear?: BackFace
  /** controlled turn: true shows the back */
  turned?: boolean
  onTurn?: (turned: boolean) => void
  /** the card's size in the scene (default 0.62) */
  size?: number
  strapLength?: number
  /** the strap's swing in from the side on first show (default on); off when the column is too narrow for it */
  intro?: boolean
  /** the chalk their points earned (economy CHALK, #rrggbb): the monogram's colour; default white */
  chalk?: string
  /** the card can be pulled anywhere on the page, not only inside its column (default on) */
  roam?: boolean
  className?: string
}

export default function Pass({ face, rear: rearFace, turned, onTurn, size = 0.62, strapLength = 0.42, intro = true, chalk, roam = true, className }: PassProps) {
  const [fonts, setFonts] = useState(false)
  useEffect(() => {
    void fontsReady().then(() => setFonts(true))
  }, [])
  const key = JSON.stringify(face)
  const img = useMemo(() => (fonts ? front(face, chalk) : undefined), [key, chalk, fonts])
  const rearKey = JSON.stringify(rearFace ?? {})
  const rear = useMemo(() => (fonts ? back(rearFace) : undefined), [rearKey, fonts])
  const band = useMemo(() => (fonts ? strap() : undefined), [fonts])

  return (
    <div className={className ?? 'v2-pass'}>
      {img && (
        <Lanyard
          frontImage={img}
          backImage={rear}
          strapImage={band}
          cardColor="#1e1e1e"
          finish="matte"
          metal="graphite"
          strapColor="#161616"
          size={size}
          strapLength={strapLength}
          intro={intro}
          turned={turned}
          onTurn={onTurn}
          roam={roam}
          breeze={0.35}
        />
      )}
    </div>
  )
}
