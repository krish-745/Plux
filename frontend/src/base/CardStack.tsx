/* Card stack, from Bencho (MIT, bencho.dev/licence), ported from React to Vue and back. The face is a render prop. */
import { useEffect, useImperativeHandle, useLayoutEffect, useRef, useState, type CSSProperties, type ReactNode, type Ref } from "react";
import { clamp, mix, stillness, useSpring } from "./spring";


/* ══ Card stack ════════════════════════════════════════════
   A short pile of cards that fans out when you go near it and
   packs itself away when you leave.

   ── IT IS ONE ROTATION PER CARD, AND NOTHING ELSE ─────────
   The reflex is to animate x, y and rotation separately and
   tune three curves until the three agree. They never quite
   do, because they are describing one physical thing — a card
   pivoting in a hand — with three independent numbers, and
   any disagreement between them reads as the cards sliding
   rather than turning.

   So there is one number per card: the angle it is turned to.
   The pivot is a point 200px BELOW the pile, well outside the
   block, and `transform-origin` puts it there — which means
   the sideways travel, the arc that drops the outer cards
   lower than the middle one, and the tilt are all the same
   rotation. The fan cannot come apart, because there is
   nothing to come apart.

   ── THE MARK LIVES IN THE LEFT EDGE ───────────────────────
   Which is not a decoration decision. A fanned card shows one
   sliver of itself — about 23px at the default spread — and
   that sliver is its left edge, because the card to its right
   covers the rest. Anything that identifies a card has to be
   inside that strip or it is only ever legible on the one
   card at the end of the fan. The numerals are at 12px, 12
   from the left, which is the whole of why they are there and
   not centred.

   ── AND THE SCATTER IS SEEDED, NOT RANDOM ─────────────────
   A pile that squared itself up perfectly reads as a graphic
   of a pile, and a fan whose cards are at exactly 6.6 degrees
   apart reads as a chart. Both want a little disagreement in
   them — but from a table written down here rather than from
   Math.random, for two reasons. A wall can hold several
   copies of this block and they must not each be sitting at a
   different angle; and a number nobody chose cannot be tuned,
   which means the "organic" version could never be made
   better or worse on purpose. These five columns were picked
   by eye and they are the same five every time. */

const rad = (deg: number) => (deg * Math.PI) / 180;

/* ── the card, and everything is measured off it ───────────
   A 3:4 rectangle, which is the proportion of nearly every
   card anybody has held. Change these two and the stage, the
   pivot's reach and the block's own box all follow. */
const CARD_W = 156;
const CARD_H = 208;

/* ── how far below the pile the hand is ────────────────────
   The whole geometry of the fan is this one distance. Short,
   and the cards swing wide for very little rotation — they
   read as sliding sideways. Long, and they rotate on the spot
   without ever separating.

   A little over a card and a quarter, which is where the two
   effects are about equal: at the widest setting the end card
   has turned 20 degrees and travelled about 90px, so you can
   see both happening and neither is doing all the work. It
   scales with the card, so the fan keeps its shape. */
const PIVOT = 260;

/* the widest the fan ever opens, corner to corner in degrees.
   Spread is a window on this, never the whole of it — see
   `arc` below. */
const ARC = 40;

/* ── the loosest the pile ever sits ────────────────────────
   Scatter at 100. A card can be five degrees off square and
   seven pixels off centre, which is a deck somebody put down
   in a hurry rather than a deck somebody dropped. Past that it
   stops being a stack and becomes a mess, and the block is
   about a stack. */
const SHUT_ROT = 5;
const SHUT_OFF = 7;

/* ── and the same disagreement in the OPEN fan ─────────────
   A SHARE OF THE STEP, not a number of degrees, and that
   correction is worth the line. It was a flat 2.2deg, which is
   a quarter of the step at the widest spread and nearly half
   of it at the tightest — so at Spread 0 with Scatter at 100
   two adjacent cards could land within half a degree of each
   other and one of them simply disappeared behind the other.

   Measured: three cards at Spread 0 drew two. A knob whose
   bottom end loses a card is a broken end, and this is a
   block where both ends of every range have to be a stack.

   As a share, the disorder is the same disorder at every
   spread and the cards cannot cross: the worst case is two
   neighbours leaning at each other by this much each, which
   still leaves more than half a step between them. */
const RAGGED = 0.22;

/* how much of the fan the SHUT pile already shows. A share of
   the open angle, so the resting pile is the same fan held
   nearly closed — every card's edge peeks out on its own side
   — and opening is that fan carrying on rather than a squared
   pile changing into one. It sits inside the open fan's own
   reach, so the stage does not grow for it. */
const REST = 0.4;

/* how far each card behind the front one peeks out of the
   top of the pile, and how much smaller it is drawn. The
   recession is what makes five cards in nearly the same place
   read as five cards rather than as one thick one.

   5 rather than the 3.5 it was drawn at, and the wall is what
   decided it. A card there is 260px for a block measured at
   366, so everything in the shut pile arrives at about seven
   tenths of the size it was tuned at — and at 3.5 the whole
   stack collapsed into what read as a single card with a
   shadow. The resting state is the thumbnail for this block,
   so it has to be a STACK at the size the wall draws it and
   not only at the size the overlay does. */
const DEEP = 5;
const SINK = 0.016;

/* how far the card under the pointer slides out of the fan,
   along its own axis — so it leaves the fan radially, the way
   a card is drawn from a hand, rather than simply moving up.

   20, and it is load-bearing rather than decorative: the card
   stays where it is in the stacking order, so this distance is
   the whole of what makes it legible. Less than about 14 and
   it reads as the fan wobbling. */
const LIFT = 20;

/* the beat between one card and the next. 70ms is about as
   long as a cascade of six can be before the last one reads
   as late rather than as following, and 55 keeps the cards
   reading as one motion travelling along the fan. */
const BEAT = 55;

/* the most cards the fan is ever asked to hold. Six springs
   are built whatever the count says, because a hook cannot be
   drawn conditionally — see `at` below. */
const MAX = 6;

/* ── the disagreement, written down ────────────────────────
   Five columns per card, all in -1..1, all multiplied by
   Scatter before they reach anything: how far off square it
   sits in the pile, how far off centre in each axis, how late
   it is out of the pile, and how much livelier or heavier its
   own spring is than the knob says.

   The last one is the one that does the most work. Six
   springs at identical stiffness arrive together however they
   are staggered, and a fan whose cards all stop on the same
   frame is the mechanical version of this no matter how
   uneven the angles are. */
const SEED = [
  { rot: -0.62, dx: 0.41, dy: -0.28, beat: 0.34, tune: -0.22 },
  { rot: 0.83, dx: -0.55, dy: 0.36, beat: -0.47, tune: 0.31 },
  { rot: -0.24, dx: 0.68, dy: 0.52, beat: 0.71, tune: -0.44 },
  { rot: 0.47, dx: -0.31, dy: -0.63, beat: -0.18, tune: 0.58 },
  { rot: -0.91, dx: -0.72, dy: 0.19, beat: 0.52, tune: -0.36 },
  { rot: 0.36, dx: 0.24, dy: -0.47, beat: -0.66, tune: 0.27 },
];

/* ── the room the block keeps, and it is ARITHMETIC ────────
   The wall measures a component and scales what it measures,
   and `.bench-card-stage` clips — so a fan that opened past
   the block's own box would be cut off square, and cut at a
   different place on the wall than in the overlay. The box
   has to contain the widest thing this block can ever draw.

   `MOST` is that: half the widest arc, plus the raggedness
   that sits on top of it — and the raggedness is worst at
   THREE cards, where one step is the whole half-arc.
   Everything below falls out of it and out of the card's own
   size, so changing a constant above moves the box with it
   rather than leaving a number here that used to be right. */
const MOST = (ARC / 2) * (1 + RAGGED);
/* how far the end card's centre swings, and how far the arc
   carries it down */
const SWING = PIVOT * Math.sin(rad(MOST));
const DROP = PIVOT * (1 - Math.cos(rad(MOST)));
/* a turned rectangle is wider and taller than a square one */
const EXT_X = (CARD_W * Math.cos(rad(MOST)) + CARD_H * Math.sin(rad(MOST))) / 2;
const EXT_Y = (CARD_W * Math.sin(rad(MOST)) + CARD_H * Math.cos(rad(MOST))) / 2;
/* what the loosest pile adds on every side */
const JIT =
  SHUT_OFF + (CARD_W * Math.sin(rad(SHUT_ROT)) + CARD_H * (1 - Math.cos(rad(SHUT_ROT)))) / 2;
/* and how far the back of a full pile reaches above the front
   card's own top edge */
const PILE = (MAX - 1) * DEEP;

const STAGE_W = Math.ceil((SWING + EXT_X + JIT) * 2);
/* The scatter margin is counted on both sides and the lift is
   counted once, above — and the two never happen at the same
   moment, because the pile only scatters when it is shut and
   a card is only drawn when the fan is open. The margin is
   shared on purpose rather than added twice. */
const ABOVE = Math.max(CARD_H / 2 + PILE, EXT_Y - DROP) + LIFT + JIT;
const BELOW = Math.max(CARD_H / 2, EXT_Y + DROP) + JIT;
const STAGE_H = Math.ceil(ABOVE + BELOW);

/* ── a card taken out to look at ───────────────────────────
   Click one and it leaves the deck, turns over once on its way
   and lands face up in the middle, as large as the block's own
   box allows; a click anywhere else (or Esc) sends it back to
   the place in the fan it came from — wherever that place is by
   then, since the fan may have folded meanwhile.

   It is ONE element flying, not the card restyled. The card
   stays where it is, hidden, so the fan's springs and the lift
   never meet the flight; the flyer starts on the card's own
   centre, angle and size and ends square in the middle. A face
   on each side, both the photograph, so the turn reads as a
   card being flipped over rather than a picture spinning.

   Sized to the stage, never past it: the wall clips at the
   block's box, so a viewer bigger than the fan is a viewer cut
   off square. */
const VIEW_H = STAGE_H - 24;
const VIEW_W = Math.round((VIEW_H * CARD_W) / CARD_H);
const VIEW_IN = 920;
const VIEW_OUT = 660;
/* the most the card in view leans under the pointer, at its edge */
const TILT = 6;
/* the pose at rest in the middle: turned over once, full size */
const VIEW_AT = "perspective(2000px) translate(0px, 0px) rotate(0deg) rotateY(180deg) scale(1)";


export interface CardStackHandle {
  /* Funda: picking the same card from the tabs puts it on top without the flight. */
  top(id: number): void;
}

export interface CardStackProps<T> {
  cards: T[];
  /* how wide the fan opens, 0..100 */
  spread?: number;
  /* the spring, 0..100 — see springOf in ./spring */
  bounce?: number;
  /* how much the pile and the fan disagree with themselves */
  scatter?: number;
  /* the card's corner, px; the card in view keeps the same roundness, scaled */
  corner?: number;
  /* Funda: the block is measured at one size and drawn at this one. */
  scale?: number;
  face: (card: T, big: boolean) => ReactNode;
  onOpen?: (card: T) => void;
  /* Funda /mvp: someone else shows the card in view (the holo layer); the stack only says which card and where it sits */
  takeover?: (card: T, from: HTMLElement, rot: number) => void;
  ref?: Ref<CardStackHandle | null>;
}

export default function CardStack<T>({ cards, spread = 85, bounce = 5, scatter = 0, corner = 14, scale = 1, face, onOpen, takeover, ref }: CardStackProps<T>) {
  const n = clamp(Math.round(cards.length), 3, MAX);
  const sc = clamp(scatter, 0, 100) / 100;
  const [still] = useState(stillness);

  /* `on` is the pointer. `lit` is what each spring is aiming at, which is the same thing a moment later — and the moment is the cascade. */
  const [hover, setHover] = useState(false);
  const [lit, setLit] = useState<boolean[]>(() => Array(MAX).fill(false));
  /* which card the pointer is actually over, by index. Null rather than -1 so "none" cannot be confused with a card. */
  const [near, setNear] = useState<number | null>(null);
  /* the card being looked at — by its id, not its slot, since it comes back to a different slot — and the pose it left from */
  const [view, setView] = useState<{ id: number; from: string } | null>(null);
  /* the fan stays out while a card is in view, wherever the pointer goes */
  const on = hover || !!view;
  /* the order of the deck, top first, as card ids. A card looked at goes back on TOP; slot i shows deck[n - 1 - i] */
  const [deck, setDeck] = useState<number[]>(() => Array.from({ length: MAX }, (_, k) => k));
  /* while the others shift down a slot to make room on top, their transforms glide rather than jump (see .stk[data-shuffle]) */
  const [shuffle, setShuffle] = useState(false);
  const root = useRef<HTMLDivElement>(null);
  const faces = useRef<(HTMLElement | null)[]>([]);
  const flyer = useRef<HTMLSpanElement>(null);
  const tiltEl = useRef<HTMLSpanElement>(null);
  const closing = useRef(false);
  /* each card's angle and recession as last drawn, so the flight can start from exactly where the card is */
  const poses = useRef<{ rot: number; scale: number }[]>([]);
  const live = useRef({ view, deck, n });
  live.current = { view, deck, n };

  /* where card i is now, as a transform on the flyer: its centre read off the screen (a rotated box keeps its centre),
     divided by whatever scale the wall or the overlay draws the block at */
  function poseOf(i: number) {
    const r = root.current?.getBoundingClientRect();
    const f = faces.current[i]?.getBoundingClientRect();
    const p = poses.current[i] ?? { rot: 0, scale: 1 };
    if (!r || !f || !r.width) return VIEW_AT;
    const k = r.width / STAGE_W;
    const dx = (f.left + f.width / 2 - (r.left + r.width / 2)) / k;
    const dy = (f.top + f.height / 2 - (r.top + r.height / 2)) / k;
    const s = (CARD_W / VIEW_W) * p.scale;
    return `perspective(2000px) translate(${dx.toFixed(2)}px, ${dy.toFixed(2)}px) rotate(${p.rot.toFixed(3)}deg) rotateY(0deg) scale(${s.toFixed(4)})`;
  }

  function open(i: number) {
    if (live.current.view) return;
    closing.current = false;
    const id = live.current.deck[live.current.n - 1 - i]!;
    const el = faces.current[i];
    if (takeover && el) {
      takeover(cards[id]!, el, poses.current[i]?.rot ?? 0);
      onOpen?.(cards[id]!);
      return;
    }
    const v = { id, from: poseOf(i) };
    live.current.view = v;
    setView(v);
    onOpen?.(cards[id]!);
  }

  /* home is the TOP of the deck: the front slot's pose is read before the deck reorders, then the card goes on top
     and the ones it passed slide down a slot while it flies in */
  function close() {
    const el = flyer.current;
    const v = live.current.view;
    if (!v || closing.current) return;
    closing.current = true;
    /* level again on the way home */
    if (tiltEl.current) tiltEl.current.style.transform = "";
    const home = poseOf(live.current.n - 1);
    const id = v.id;
    const moved = live.current.deck[0] !== id;
    setDeck((d) => [id, ...d.filter((x) => x !== id)]);
    if (moved) setShuffle(true);
    const done = () => {
      setView(null);
      setShuffle(false);
    };
    if (!el || still) {
      done();
      return;
    }
    const back = el.animate([{ transform: VIEW_AT }, { transform: home }], {
      duration: VIEW_OUT,
      easing: "cubic-bezier(0.4, 0, 0.2, 1)",
      fill: "forwards",
    });
    back.onfinish = done;
  }

  useImperativeHandle(ref, () => ({
    top(id: number) {
      if (live.current.deck[0] === id || live.current.view) return;
      setDeck((d) => [id, ...d.filter((x) => x !== id)]);
      setShuffle(true);
      window.setTimeout(() => setShuffle(false), 480);
    },
  }));

  /* the flight in, the moment the flyer exists */
  useLayoutEffect(() => {
    const el = flyer.current;
    if (!view || !el) return;
    el.animate([{ transform: view.from }, { transform: VIEW_AT }], {
      duration: still ? 1 : VIEW_IN,
      easing: still ? "linear" : "cubic-bezier(0.25, 0.8, 0.25, 1)",
      fill: "both",
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [view?.id]);

  /* a press anywhere but the card in view puts it back. Trusted presses only */
  useEffect(() => {
    if (!view) return;
    const down = (e: PointerEvent) => {
      if (!e.isTrusted) return;
      if (flyer.current?.contains(e.target as Node)) return;
      close();
    };
    const key = (e: KeyboardEvent) => {
      if (e.key === "Escape") close();
    };
    document.addEventListener("pointerdown", down, true);
    document.addEventListener("keydown", key);
    return () => {
      document.removeEventListener("pointerdown", down, true);
      document.removeEventListener("keydown", key);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [view]);

  useEffect(() => {
    const timers: number[] = [];
    const gap = still ? 0 : BEAT;
    for (let i = 0; i < MAX; i += 1) {
      /* out in front, home last: opening runs from the top of the pile down, closing the other way */
      const place = on ? n - 1 - i : i;
      const at = Math.max(0, gap * (place + SEED[i]!.beat * sc * 0.6));
      const want = on;
      const set = () =>
        setLit((l) => {
          if (l[i] === want) return l;
          const next = [...l];
          next[i] = want;
          return next;
        });
      if (at <= 0) set();
      else timers.push(window.setTimeout(set, at));
    }
    return () => timers.forEach(clearTimeout);
  }, [on, n, sc, still]);

  /* Six, always, whatever `count` says: a hook cannot be drawn conditionally. */
  const tune = (i: number) => clamp(bounce * (1 + SEED[i]!.tune * sc * 0.45), 0, 100);
  const at: number[] = [];
  for (let i = 0; i < MAX; i++) {
    // eslint-disable-next-line react-hooks/rules-of-hooks
    at.push(useSpring(lit[i] ? 100 : 0, tune(i), still));
  }

  /* ── the fan is a WIDTH, not a gap between cards ───────────
       Spread sets the whole arc and the cards divide it, so
       turning Cards up packs more into the same fan instead of
       growing the block. The alternative — a fixed angle per
       card — is the version whose box changes size when you
       change the count, which on a wall that scales what it
       measures means the block redraws itself smaller as you
       add a card.
  
       And the floor is 10 degrees rather than 0. A Spread knob
       whose bottom end is a stack that does not open is a knob
       with a broken setting on it; 10 is a deck squaring itself
       up and just showing its edges, which is a thing. */
  const arc = 10 + (clamp(spread, 0, 100) / 100) * (ARC - 10);
  const step = arc / (n - 1);

  /* ── the open fan's own footprint, and a little air ────────
     The pad used to grow to the whole stage once the fan was out,
     and the stage is sized for the widest fan the knobs can make —
     so at the default you had to travel well clear of the cards
     before the deck folded. Now it is the fan as it is drawn: the
     end cards' outer corners, the lifted card's top, the arc's
     drop below, plus PAD all round. Cards overlap, so there is no
     gap inside it to fall through. */
  const PAD = 14;
  const padStyle = (() => {
    if (!on) {
      return { left: `${(STAGE_W - CARD_W) / 2 - 10}px`, top: `${ABOVE - CARD_H / 2 - PILE - 10}px`, width: `${CARD_W + 20}px`, height: `${CARD_H + PILE + 20}px` };
    }
    const half = rad((arc / 2) * (1 + RAGGED * sc));
    const fanX = PIVOT * Math.sin(half) + (CARD_W * Math.cos(half) + CARD_H * Math.sin(half)) / 2;
    const fanTop = ABOVE - CARD_H / 2 - LIFT;
    const fanBottom = ABOVE + (CARD_W * Math.sin(half) + CARD_H * Math.cos(half)) / 2 + PIVOT * (1 - Math.cos(half));
    return { left: `${STAGE_W / 2 - fanX - PAD}px`, top: `${fanTop - PAD}px`, width: `${(fanX + PAD) * 2}px`, height: `${fanBottom - fanTop + PAD * 2}px` };
  })();

  const rootStyle = {
    width: `${STAGE_W}px`,
    height: `${STAGE_H}px`,
    scale,
    "--stk-lift": `${LIFT}px`,
    "--stk-r": `${clamp(corner, 0, CARD_W / 2)}px`,
    "--stk-vr": `${((clamp(corner, 0, CARD_W / 2) * VIEW_W) / CARD_W).toFixed(2)}px`,
    /* the lift rides a CSS transition rather than a spring of its own: a separate element and a separate
       property (`translate`, not `transform`), so the two cannot meet. A soft ease with no overshoot. */
    "--stk-ease": still ? "linear" : "cubic-bezier(0.4, 0, 0.2, 1)",
  } as CSSProperties;

  /* ── `over`/`out`, not `enter`/`leave`: the wrapper takes no pointer events, so the handlers sit on an event that
     bubbles from the hit pad and the cards; the containment test turns `out` back into `leave`. */
  function out(e: React.PointerEvent) {
    const to = e.relatedTarget as Node | null;
    if (to && (e.currentTarget as HTMLElement).contains(to)) return;
    /* folding back to rest is silent (2026-11-06) */
    setHover(false);
    setNear(null);
  }
  function cancel() {
    setHover(false);
    setNear(null);
  }
  /* the pad is behind every card, so being over it is the definition of not being over one */
  const clearNear = () => setNear(null);

  const drawn = Array.from({ length: n }, (_, i) => {
    const u = at[i]! / 100;
    /* 0 at the back of the pile, n-1 on top */
    const back = n - 1 - i;
    const c = i - (n - 1) / 2;
    const seed = SEED[i]!;
    /* where it sits shut, and where it sits open. One number each, and the card is somewhere between them on its own spring. */
    const openRot = c * step + seed.rot * sc * RAGGED * step;
    const shutRot = c * step * REST + seed.rot * sc * SHUT_ROT * 0.6;
    const shutX = seed.dx * sc * SHUT_OFF;
    const shutY = -back * DEEP + seed.dy * sc * SHUT_OFF;

    const id = deck[back]!;
    const lift = on && near === i && !view;
    const rot = mix(shutRot, openRot, u);
    const recede = 1 - back * SINK * (1 - u);
    poses.current[i] = { rot, scale: recede };

    return {
      i,
      id,
      lift,
      recede,
      style: {
        left: `${(STAGE_W - CARD_W) / 2}px`,
        top: `${ABOVE - CARD_H / 2}px`,
        width: `${CARD_W}px`,
        height: `${CARD_H}px`,
        /* the hand, 200px below the card's middle: every card turns about the same point */
        transformOrigin: `50% ${CARD_H / 2 + PIVOT}px`,
        /* rotate about that point, then nudge */
        transform: `translate(${mix(shutX, 0, u).toFixed(2)}px, ${mix(shutY, 0, u).toFixed(2)}px) rotate(${rot.toFixed(3)}deg)`,
        /* out of the deck while it is in view; it is still measured, so the flight home finds its place */
        visibility: view?.id === id ? "hidden" : undefined,
        /* and the lifted card does not come forward: in a fan every card overlaps the one to its right */
        zIndex: i,
      } as CSSProperties,
    };
  });

  /* on the press, not the click: a first press often lands while the fan is still opening */
  function press(e: React.PointerEvent, i: number) {
    if (e.button === 0) open(i);
  }
  /* a slight tilt under the pointer, on an inner layer: the flyer's own transform belongs to the flight.
     Inside a card turned over (rotateY 180) the X axis runs backwards, so rotateX takes +ny. */
  function lean(e: React.PointerEvent) {
    const t = tiltEl.current;
    if (!t || closing.current || still) return;
    const r = (e.currentTarget as HTMLElement).getBoundingClientRect();
    const nx = clamp(((e.clientX - r.left) / r.width) * 2 - 1, -1, 1);
    const ny = clamp(((e.clientY - r.top) / r.height) * 2 - 1, -1, 1);
    t.style.transform = `rotateX(${(ny * TILT).toFixed(2)}deg) rotateY(${(nx * TILT).toFixed(2)}deg)`;
  }
  function level() {
    if (tiltEl.current) tiltEl.current.style.transform = "";
  }
  const viewStyle = {
    left: `${(STAGE_W - VIEW_W) / 2}px`,
    top: `${(STAGE_H - VIEW_H) / 2}px`,
    width: `${VIEW_W}px`,
    height: `${VIEW_H}px`,
    transform: view?.from,
  };

  return (
    <div className="stk-box" style={{ width: `${STAGE_W * scale}px`, height: `${STAGE_H * scale}px` }}>
      <div ref={root} className="stk" data-viewing={view ? "" : undefined} data-shuffle={shuffle ? "" : undefined} style={rootStyle} onPointerOver={() => setHover(true)} onPointerOut={out} onPointerCancel={cancel}>
        <span className="stk-hit" aria-hidden="true" style={padStyle} onPointerOver={clearNear} />
        {drawn.map((c) => (
          <span
            key={c.id}
            className="stk-card"
            style={c.style}
            role="button"
            tabIndex={0}
            onPointerEnter={() => near !== c.i && setNear(c.i)}
            onPointerDown={(e) => press(e, c.i)}
            onFocus={() => setHover(true)}
            onBlur={() => setHover(false)}
            onKeyDown={(e) => {
              if (e.key === "Enter" || e.key === " ") {
                e.preventDefault();
                open(c.i);
              }
            }}
          >
            <span
              ref={(el) => {
                faces.current[c.i] = el;
              }}
              className="stk-face"
              data-lift={c.lift || undefined}
              style={{ scale: c.recede } as CSSProperties}
            >
              {face(cards[c.id]!, false)}
            </span>
          </span>
        ))}
        {view && (
          <span ref={flyer} className="stk-view" role="img" aria-label="Card in view; click outside or press Escape to put it back" style={viewStyle} onPointerMove={lean} onPointerLeave={level}>
            <span ref={tiltEl} className="stk-view-tilt">
              <span className="stk-view-face">{face(cards[view.id]!, true)}</span>
              <span className="stk-view-face" data-back="">
                {face(cards[view.id]!, true)}
              </span>
            </span>
          </span>
        )}
      </div>
    </div>
  );
}
