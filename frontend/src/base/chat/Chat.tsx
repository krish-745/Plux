'use client'
/*
 * The conversation, on assistant-ui's primitives, in Plux's look: the agent sidebar's bubbles and face, matte card
 * stock for cards and the composer, glass only on what you press (.pill), Allo throughout. The composer is the one
 * moving part: when Plux asks something, it becomes a form (Ask.tsx) and goes back once answered (MOTION.md).
 *
 *   <ChatProvider script={…}>
 *     <ChatThread placeholder="Reply to Plux" empty="Ask about anything on the page." />
 *   </ChatProvider>
 */
import { useCallback, useEffect, useLayoutEffect, useRef, useState, type ReactNode } from 'react'
import { ActionBarPrimitive, AttachmentPrimitive, ComposerPrimitive, MessagePrimitive, SuggestionPrimitive, ThreadPrimitive, useAuiState } from '@assistant-ui/react'
import Icon, { MascotIcon } from '@/base/Icon'
import { cx } from '@/base/cx'
import { GlassSwap } from '@/base/glass/glass-layer'
import { canGather, gatherPage } from '@/base/glass/glass-gather'
import { AskBody, type Foot } from './Ask'
import { TOOL_CARDS, ToolFallback } from './cards'
import { useChat } from './runtime'
import type { AskSpec } from './types'
import './chat.css'

const reducedMotion = () => typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches

/** MOTION.md: the dock's surface resizes in MORPH_MS; the old body is gone in OUT_MS; the new one rises in after. */
export const MORPH_MS = 380
export const OUT_MS = 140

export function ChatThread({ placeholder = 'Reply to Plux', empty, className }: { placeholder?: string; empty?: ReactNode; className?: string }) {
  return (
    <ThreadPrimitive.Root className={cx('ch', className)}>
      <ThreadPrimitive.Viewport className="ch-log" aria-label="Conversation with Plux">
        <ThreadPrimitive.Empty>{empty && <p className="ch-empty">{empty}</p>}</ThreadPrimitive.Empty>
        <ThreadPrimitive.Messages components={{ UserMessage, AssistantMessage, UserEditComposer: EditComposer }} />
        <Typing />
      </ThreadPrimitive.Viewport>
      <div className="ch-foot-area">
        <Suggestions />
        <Dock placeholder={placeholder} />
      </div>
    </ThreadPrimitive.Root>
  )
}

/** Plux's dots, while it is about to say something. Named for assistive tech. */
function Typing() {
  const { typing } = useChat()
  if (!typing) return null
  return (
    <div className="ch-msg ch-a ch-typing" role="status" aria-label="Plux is writing">
      <MascotIcon size={22} className="ch-face" />
      <span className="ch-dots" aria-hidden="true">
        <i />
        <i />
        <i />
      </span>
    </div>
  )
}

function UserMessage() {
  return (
    <MessagePrimitive.Root className="ch-msg ch-u">
      <MessagePrimitive.Attachments components={{ Attachment: FileChip }} />
      <div className="ch-bubble">
        <MessagePrimitive.Parts components={{ Text: TextPart }} />
      </div>
      <ActionBarPrimitive.Root className="ch-acts" hideWhenRunning autohide="always">
        <ActionBarPrimitive.Edit className="ch-act" aria-label="Edit">
          <Icon name="pen" size={14} />
          <span>Edit</span>
        </ActionBarPrimitive.Edit>
      </ActionBarPrimitive.Root>
    </MessagePrimitive.Root>
  )
}

function AssistantMessage() {
  return (
    <MessagePrimitive.Root className="ch-msg ch-a">
      <MascotIcon size={22} className="ch-face" />
      <div className="ch-a-body">
        <MessagePrimitive.Parts components={{ Text: TextPart, tools: { by_name: TOOL_CARDS, Fallback: ToolFallback } }} />
        <ActionBarPrimitive.Root className="ch-acts" hideWhenRunning autohide="not-last">
          <ActionBarPrimitive.Copy className="ch-act" aria-label="Copy">
            <CopyLabel />
          </ActionBarPrimitive.Copy>
          <ActionBarPrimitive.Reload className="ch-act" aria-label="Try again">
            <Icon name="cycle" size={14} />
            <span>Again</span>
          </ActionBarPrimitive.Reload>
        </ActionBarPrimitive.Root>
      </div>
    </MessagePrimitive.Root>
  )
}

/** "Copy" becomes "Copied" by the glass letter swap, and back. */
function CopyLabel() {
  const copied = useAuiState((s) => s.message.isCopied)
  return (
    <>
      <Icon name={copied ? 'check' : 'notes'} size={14} />
      <span>
        <GlassSwap>{copied ? 'Copied' : 'Copy'}</GlassSwap>
      </span>
    </>
  )
}

function TextPart({ text }: { text: string }) {
  return <p className="ch-text">{text}</p>
}

/** A file on a sent message. */
function FileChip() {
  return <FileBody removable={false} />
}

/** A file in the composer, with Remove. */
function ComposerFile() {
  return <FileBody removable />
}

function FileBody({ removable }: { removable: boolean }) {
  const kind = useAuiState((s) => s.attachment.type)
  return (
    <AttachmentPrimitive.Root className="ch-file">
      <Icon name={kind === 'image' ? 'camera' : 'notes'} size={16} />
      <span className="ch-file-name">
        <AttachmentPrimitive.Name />
      </span>
      {removable && (
        <AttachmentPrimitive.Remove className="ch-file-x" aria-label="Remove file">
          <Icon name="close" size={12} />
        </AttachmentPrimitive.Remove>
      )}
    </AttachmentPrimitive.Root>
  )
}

function Suggestions() {
  const { ask, running } = useChat()
  if (ask || running) return null
  return (
    <div className="ch-suggest">
      <ThreadPrimitive.Suggestions components={{ Suggestion: SuggestionChip }} />
    </div>
  )
}

function SuggestionChip() {
  return (
    <SuggestionPrimitive.Trigger send className="pill small ch-suggestion">
      <SuggestionPrimitive.Title />
    </SuggestionPrimitive.Trigger>
  )
}

function EditComposer() {
  return (
    <ComposerPrimitive.Root className="ch-msg ch-u ch-edit">
      <label className="mv-sr" htmlFor="ch-edit-input">
        Edit your message
      </label>
      <ComposerPrimitive.Input id="ch-edit-input" className="ch-edit-input" autoFocus />
      <div className="ch-edit-acts">
        <ComposerPrimitive.Cancel className="pill small ghosted">Cancel</ComposerPrimitive.Cancel>
        <ComposerPrimitive.Send className="pill small accent">Send</ComposerPrimitive.Send>
      </div>
    </ComposerPrimitive.Root>
  )
}

/* ---------- The dock: one surface that is the composer, or the form Plux asked for ---------- */

/** What is leaving the dock: the composer, or the form that was just answered, with its foot as it last stood. */
type Leaving = { key: string; spec: AskSpec | null; foot: Foot | null }

const noop = () => {}

/**
 * The composer and the forms share one matte surface. When Plux asks, the surface resizes to the form (MORPH_MS,
 * ease-settle) while the composer's body leaves (OUT_MS, a blur, no travel) and the form's rows rise in behind it; the
 * page leans in towards the dock and a ripple runs out of it (glass-gather), the glass kit's own arrival. Answered, it
 * goes back the same way. Reduced motion: a cross-fade, no resize, no ripple.
 */
function Dock({ placeholder }: { placeholder: string }) {
  const { ask, answer } = useChat()
  const key = ask ? ask.id : 'compose'
  const surface = useRef<HTMLDivElement>(null)
  const last = useRef<{ key: string; h: number } | null>(null)
  const [foot, setFoot] = useState<Foot | null>(null)
  const go = useRef<() => void>(noop)

  const onFoot = useCallback((f: Foot) => {
    go.current = f.go
    setFoot((p) => (p && p.label === f.label && p.ready === f.ready && p.hint === f.hint && p.keys === f.keys ? p : f))
  }, [])

  /* The layer that was live a moment ago stays OUT_MS, still drawn as it was, so it can fade where it stood. */
  const [shown, setShown] = useState<{ key: string; spec: AskSpec | null }>({ key, spec: ask })
  const [leaving, setLeaving] = useState<Leaving | null>(null)
  if (shown.key !== key) {
    setLeaving({ key: shown.key, spec: shown.spec, foot })
    setShown({ key, spec: ask })
    setFoot(null)
  }
  useEffect(() => {
    if (!leaving) return
    const t = window.setTimeout(() => setLeaving(null), OUT_MS + 40)
    return () => window.clearTimeout(t)
  }, [leaving])

  useLayoutEffect(() => {
    const el = surface.current
    if (!el) return
    const live = el.querySelector<HTMLElement>('.ch-layer:not(.leaving)')
    const h = live ? live.offsetHeight : el.offsetHeight
    const was = last.current
    last.current = { key, h }
    if (!was || was.key === key || reducedMotion()) return
    if (Math.abs(was.h - h) > 1) el.animate([{ height: `${was.h}px` }, { height: `${h}px` }], { duration: MORPH_MS, easing: 'cubic-bezier(0.22, 1, 0.36, 1)' })
    if (ask && canGather()) {
      const r = el.getBoundingClientRect()
      gatherPage({ x: r.left + r.width / 2, y: r.top + Math.min(r.height / 2, 60) }, { skip: (e) => e === el, span: 360 })
    }
  }, [key, ask])
  /* Keep the height current as a form grows (a search filtering, a step with more rows), so the next morph starts true. */
  useEffect(() => {
    const el = surface.current
    if (!el || typeof ResizeObserver === 'undefined') return
    const ro = new ResizeObserver(() => {
      const live = el.querySelector<HTMLElement>('.ch-layer:not(.leaving)')
      if (last.current && live) last.current.h = live.offsetHeight
    })
    ro.observe(el)
    return () => ro.disconnect()
  }, [])

  const draw = (spec: AskSpec | null, f: Foot | null, out: boolean) =>
    spec ? <AskLayer spec={spec} onFoot={out ? noop : onFoot} onAnswer={out ? noop : answer} foot={f} go={out ? noop : () => go.current()} /> : <Compose placeholder={placeholder} />

  return (
    <div ref={surface} className={cx('ch-dock', { asking: !!ask })} data-kind={ask?.kind ?? 'compose'}>
      {leaving && (
        <div key={leaving.key} className="ch-layer leaving" inert aria-hidden="true">
          {draw(leaving.spec, leaving.foot, true)}
        </div>
      )}
      <div key={key} className="ch-layer">
        {draw(ask, foot, false)}
      </div>
    </div>
  )
}

function Compose({ placeholder }: { placeholder: string }) {
  const { running } = useChat()
  return (
    <ComposerPrimitive.Root className="ch-compose">
      <ComposerPrimitive.Attachments components={{ Attachment: ComposerFile }} />
      <label className="mv-sr" htmlFor="ch-input">
        {placeholder}
      </label>
      <ComposerPrimitive.Input id="ch-input" className="ch-input-text" placeholder={placeholder} rows={1} autoFocus={false} />
      <div className="ch-bar">
        <ComposerPrimitive.AddAttachment className="ch-icon" aria-label="Add a file" data-tip="Add a file">
          <Icon name="plus" size={18} />
        </ComposerPrimitive.AddAttachment>
        <span className="ch-bar-note">Files stay on this device</span>
        {running ? (
          <ComposerPrimitive.Cancel className="pill small ch-key" aria-label="Stop">
            <Icon name="pause" size={16} />
          </ComposerPrimitive.Cancel>
        ) : (
          <ComposerPrimitive.Send className="pill accent small ch-key" aria-label="Send">
            <Icon name="send" size={16} />
          </ComposerPrimitive.Send>
        )}
      </div>
    </ComposerPrimitive.Root>
  )
}

function AskLayer({ spec, onFoot, onAnswer, foot, go }: { spec: AskSpec; onFoot: (f: Foot) => void; onAnswer: (a: import('./types').Answer) => void; foot: Foot | null; go: () => void }) {
  /* Esc skips a form that can be skipped. */
  useEffect(() => {
    if (!spec.skip) return
    const k = (e: KeyboardEvent) => e.key === 'Escape' && onAnswer({ skipped: true })
    addEventListener('keydown', k)
    return () => removeEventListener('keydown', k)
  }, [spec.skip, onAnswer])
  return (
    <div className="ch-ask-wrap" role="group" aria-label={`Plux asks: ${spec.title}`}>
      <AskBody spec={spec} onFoot={onFoot} onAnswer={onAnswer} />
      <div className="ch-bar">
        {foot?.keys ? (
          <span className="ch-keys" aria-hidden="true">
            <kbd>↑</kbd>
            <kbd>↓</kbd> to move
          </span>
        ) : (
          <span className="ch-bar-note">{foot?.hint}</span>
        )}
        {spec.skip && (
          <button type="button" className="pill small ghosted" onClick={() => onAnswer({ skipped: true })}>
            Skip
          </button>
        )}
        <button type="button" className="pill accent small ch-key" disabled={!foot?.ready} onClick={go}>
          <GlassSwap>{foot?.label ?? 'Send'}</GlassSwap>
        </button>
      </div>
    </div>
  )
}
