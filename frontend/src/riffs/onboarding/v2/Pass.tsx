/**
 * The student's pass: the react-bits Lanyard with a card face Flow redraws as answers arrive. Changing the face
 * repaints the texture without resetting the swing, so the card stays in the student's hand while it fills in.
 * The caption names the last thing that changed, so the student sees cause and effect.
 */
import { useEffect, useMemo, useState } from 'react'
import Lanyard from './Lanyard'
import './Lanyard.css'
import { back, fontsReady, front, strap, type CardFace } from './badge'

export default function Pass({ face, changed }: { face: CardFace; changed: string | null }) {
  const [fonts, setFonts] = useState(false)
  useEffect(() => {
    void fontsReady().then(() => setFonts(true))
  }, [])
  const key = JSON.stringify(face)
  const img = useMemo(() => (fonts ? front(face) : undefined), [key, fonts])
  const rear = useMemo(() => (fonts ? back() : undefined), [fonts])
  const band = useMemo(() => (fonts ? strap() : undefined), [fonts])

  return (
    <div className="v2-pass">
      {img && (
        <Lanyard
          frontImage={img}
          backImage={rear}
          strapImage={band}
          cardColor="#f4f1ec"
          finish="matte"
          metal="graphite"
          strapColor="#1e1e1e"
          size={0.62}
          strapLength={0.42}
          breeze={0.35}
        />
      )}
      <p className="v2-pass-changed" key={changed ?? ''} aria-live="polite">
        {changed}
      </p>
    </div>
  )
}
