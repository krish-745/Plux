/**
 * The shop (ECO-11/12, R-194): its own tab, next to Marks. Your points at the counter, the items on a shelf (each a
 * tile you can pick up), and one item opened at a time in a sheet: what it does, where it shows, its limit, and Buy.
 * Something you can't buy yet says why, in points or in its rule. Points come from proof, never from time.
 */
import { useState, type CSSProperties } from 'react'
import { GlassDialog, GlassDialogClose, GlassDialogContent, GlassDialogDescription, GlassDialogFooter, GlassDialogTitle, toast } from '@/base/glass'
import { PackPouch, skill } from '@/base/cards'
import Icon from '@/base/Icon'
import Count from '@/base/Count'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { SHOP, type ShopItem } from '../data'
import { blockedReason, buyNow, record } from '../record'

/** each place an item shows has its colour, so the shelf reads by where a buy lands */
const TINT: Record<ShopItem['where'], string> = { Board: 'var(--c-lav)', Today: 'var(--brand-amber)', Arena: 'var(--c-mar)' }
const owned = (it: ShopItem) => record.bought.includes(it.id) && (it.id === 'theme' || it.id === 'character')

function Tile({ it, onOpen }: { it: ShopItem; onOpen: () => void }) {
  useTrack(record)
  const why = blockedReason(it.id)
  const mine = owned(it)
  return (
    <li>
      <button type="button" className={cx('yr-ware', why && !mine && 'short', mine && 'mine')} style={{ '--tint': TINT[it.where] } as CSSProperties} onClick={onOpen}>
        <span className={cx('yr-ware-ic', it.id === 'pack' && 'is-pack')}><Ware it={it} size={52} /></span>
        <b className="yr-ware-t">{it.t}</b>
        <span className="yr-ware-foot">
          {mine ? <span className="yr-ware-mine"><Icon name="check" size={13} />Yours</span> : <span className="yr-ware-price num">{it.price}<small> pts</small></span>}
          <span className="yr-ware-where">{it.where}</span>
        </span>
      </button>
    </li>
  )
}

/** The shop's pack is the pack itself: the design system's bronze pouch, small, where other items show their icon. */
function Ware({ it, size }: { it: ShopItem; size: number }) {
  if (it.id === 'pack') return <PackPouch tier="bronze" done={0} need={0} card={skill('arrays')} h={Math.round(size * 0.92)} />
  return <Icon name={it.icon} size={size} />
}

/** one item, picked up: what it does, where it shows, the rule on it, and Buy */
function Sheet({ it, onClose }: { it: ShopItem | null; onClose: () => void }) {
  useTrack(record)
  /* live, the toast and the new points wait for the server; a refusal stays in the sheet */
  const [busy, setBusy] = useState(false)
  const [said, setSaid] = useState<string | null>(null)
  const close = () => { setSaid(null); onClose() }
  const onBuy = async (x: ShopItem) => {
    setBusy(true)
    const no = await buyNow(x.id)
    setBusy(false)
    if (no) { setSaid(no); return }
    toast(`Bought: ${x.t}`, { description: `${x.effect}. On ${x.where}.` })
    close()
  }
  const why = it ? blockedReason(it.id) : null
  const mine = it ? owned(it) : false
  return (
    <GlassDialog open={!!it} onOpenChange={(o) => !o && close()}>
      {it && (
        <GlassDialogContent className="yr-ware-sheet" style={{ '--tint': TINT[it.where] } as CSSProperties}>
          <span className={cx('yr-ware-ic big', it.id === 'pack' && 'is-pack')} aria-hidden><Ware it={it} size={68} /></span>
          <GlassDialogTitle>{it.t}</GlassDialogTitle>
          <GlassDialogDescription>{it.effect}. It shows on {it.where}.</GlassDialogDescription>
          {it.limit && <p className="yr-ware-rule"><Icon name="lock" size={13} />{it.limit}</p>}
          {said && <p className="yr-receipt" role="alert">{said}</p>}
          <GlassDialogFooter>
            <GlassDialogClose>Not now</GlassDialogClose>
            {mine ? <span className="yr-ware-mine"><Icon name="check" size={13} />Yours already</span> : (
              <button
                type="button"
                className="pill matte accent"
                disabled={!!why || busy}
                onClick={() => void onBuy(it)}
              >
                {why ?? `Buy for ${it.price} points`}
              </button>
            )}
          </GlassDialogFooter>
        </GlassDialogContent>
      )}
    </GlassDialog>
  )
}

export default function Shop() {
  useTrack(record)
  const [open, setOpen] = useState<ShopItem | null>(null)
  return (
    <div className="yr-store">
      <div className="yr-counter">
        <p className="yr-wallet"><b className="num"><Count value={record.points} /></b><span>points to spend</span></p>
        <p className="yr-faint">Earned by proof, never by time. Hints on cards your goal needs are always free.</p>
      </div>
      <ul className="yr-shelf" aria-label="In the shop">
        {SHOP.map((it) => <Tile key={it.id} it={it} onOpen={() => setOpen(it)} />)}
      </ul>
      <Sheet it={open} onClose={() => setOpen(null)} />
    </div>
  )
}
