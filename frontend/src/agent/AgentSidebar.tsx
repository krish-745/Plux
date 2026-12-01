import { Button } from '@ui-sdk/react/button'
import { Field, FieldLabel } from '@ui-sdk/react/field'
import { ScrollArea, ScrollAreaContent, ScrollAreaScrollToEnd, ScrollAreaScrollbar, ScrollAreaThumb, ScrollAreaViewport, createScrollAreaController } from '@ui-sdk/react/scroll-area'
import { Separator } from '@ui-sdk/react/separator'
import { Textarea } from '@ui-sdk/react/textarea'
import { Toolbar, ToolbarButton, ToolbarSeparator } from '@ui-sdk/react/toolbar'
import { Tooltip, TooltipContent, TooltipTrigger } from '@ui-sdk/react/tooltip'
import { useEffect, useRef, useState, type CSSProperties } from 'react'
import Icon, { MascotIcon } from '@/base/Icon'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { SUBJECT_WORD, dock } from '@/mvp/dock'
import { agent, ask, clearAgent, closeAgent, dropOffRecord, expandToFullScreen, launchedFrom } from './agent'
import { OffRecord } from '@/mvp/DockMore'
import { Beam } from './fx'
import TurnItem from './TurnItem'

export default function AgentSidebar() {
  useTrack(agent, dock)
  const field = useRef<HTMLTextAreaElement>(null)
  const [scroll] = useState(createScrollAreaController)
  const [draft, setDraft] = useState('')
  const n = agent.turns.length
  const busy = agent.working

  useEffect(() => {
    const k = (e: KeyboardEvent) => {
      if (!agent.open || agent.talk) return
      if (e.key === 'Escape' && !(e.target === field.current && draft.trim())) {
        e.stopPropagation()
        closeAgent()
      }
    }
    addEventListener('keydown', k, { capture: true })
    return () => removeEventListener('keydown', k, { capture: true })
  }, [draft])

  useEffect(() => {
    if (agent.open) scroll.scrollToEnd({ behavior: 'smooth' })
  }, [n, agent.open, scroll])

  useEffect(() => {
    if (agent.open) window.setTimeout(() => field.current?.focus({ preventScroll: true }), 80)
  }, [agent.open])

  function send() {
    if (!draft.trim()) return
    launchedFrom(field.current?.getBoundingClientRect() ?? null)
    ask(draft, dock.subject, { from: 'sidebar' })
    setDraft('')
  }

  return (
    <aside className={cx('ag-side', { open: agent.open })} inert={!agent.open} aria-label="Plux" data-dock-keep="">
      <header className="ag-head">
        <span className="ag-who">
          <MascotIcon size={28} className="ag-face" />
          <b>Plux</b>
          {busy && (
            <span className="ui-status ag-status" data-state="working" role="status">
              On it
            </span>
          )}
        </span>
        <Toolbar className="ag-head-acts" aria-label="Sidebar actions">
          <Tooltip>
            <TooltipTrigger
              render={
                <ToolbarButton className={cx('ag-icon', { on: dock.offRecord })} style={{ '--i': 0 } as CSSProperties} aria-label={dock.offRecord ? 'Off the record' : 'Go off the record'} aria-pressed={dock.offRecord} onClick={() => (dock.offRecord ? ((dock.offRecord = false), dropOffRecord()) : (dock.offRecord = true))}>
                  <Icon name="lock" bold size={18} />
                </ToolbarButton>
              }
            />
            <TooltipContent className="ui-tip" side="bottom" sideOffset={8}>
              {dock.offRecord ? 'Off the record' : 'Go off the record'}
            </TooltipContent>
          </Tooltip>
          <Tooltip>
            <TooltipTrigger
              render={
                <ToolbarButton className="ag-icon" style={{ '--i': 0 } as CSSProperties} aria-label="New chat" onClick={clearAgent} disabled={!n}>
                  <Icon name="plus" bold size={18} />
                </ToolbarButton>
              }
            />
            <TooltipContent className="ui-tip" side="bottom" sideOffset={8}>
              New chat
            </TooltipContent>
          </Tooltip>
          <Tooltip>
            <TooltipTrigger
              render={
                <ToolbarButton className="ag-icon" style={{ '--i': 1 } as CSSProperties} aria-label="Full screen" onClick={expandToFullScreen}>
                  <Icon name="arrow" bold size={16} className="ag-expand-ic" />
                </ToolbarButton>
              }
            />
            <TooltipContent className="ui-tip" side="bottom" sideOffset={8}>
              Full screen
            </TooltipContent>
          </Tooltip>
          <ToolbarSeparator className="ag-tb-sep" />
          <Tooltip>
            <TooltipTrigger
              render={
                <ToolbarButton className="ag-icon" style={{ '--i': 2 } as CSSProperties} aria-label="Close, Esc" onClick={closeAgent}>
                  <Icon name="panel" bold size={18} />
                </ToolbarButton>
              }
            />
            <TooltipContent className="ui-tip" side="bottom" sideOffset={8}>
              Close · Esc
            </TooltipContent>
          </Tooltip>
        </Toolbar>
      </header>

      <Separator className="ag-side-sep" />

      <OffRecord onBack={dropOffRecord} />

      <ScrollArea type="hover" stickToEnd controller={scroll} className="ag-scroll-area ag-side-scroll">
        <ScrollAreaViewport className="ag-scroll-vp" role="log" aria-label="Conversation messages" aria-live="polite">
          <ScrollAreaContent className="ag-scroll-inner">
            {n === 0 ? (
              <div className="ag-empty">
                <p>Ask about anything on the page. I’ll open the place and show you what I changed.</p>
              </div>
            ) : (
              <ol className="ag-log">
                {agent.turns.map((t, i) => (
                  <TurnItem key={t.id} at={t} newest={i === n - 1} onAsk={(x) => (setDraft(x), field.current?.focus())} />
                ))}
              </ol>
            )}
          </ScrollAreaContent>
        </ScrollAreaViewport>
        <ScrollAreaScrollbar orientation="vertical" className="ag-scrollbar">
          <ScrollAreaThumb className="ag-scrollbar-thumb" />
        </ScrollAreaScrollbar>
        <ScrollAreaScrollToEnd className="pill small ag-jump-end" aria-label="Jump to latest">
          <span>Latest</span>
          <Icon name="arrow" size={12} className="ag-jump-ic" />
        </ScrollAreaScrollToEnd>
      </ScrollArea>

      <form
        className="ag-compose"
        onSubmit={(e) => {
          e.preventDefault()
          send()
        }}
      >
        {dock.subject && (
          <span className="fa-subject ag-subject">
            <small>{SUBJECT_WORD[dock.subject.kind]}</small> {dock.subject.label}
            <Button type="button" aria-label="Clear what’s selected" onClick={() => (dock.subject = null)}>
              <Icon name="close" size={12} />
            </Button>
          </span>
        )}
        <Beam active={busy} size="sm" strength={0.85} duration={1.05} borderRadius={24} className="ag-field-beam">
          <Field className="ag-field" name="prompt">
            <FieldLabel className="mv-sr" htmlFor="ag-input">
              Ask Plux
            </FieldLabel>
            <Textarea
              id="ag-input"
              ref={field}
              rows={1}
              autoResize
              submitShortcut="enter"
              value={draft}
              placeholder={n ? 'Reply to Plux' : 'What do you need help with?'}
              onValueChange={setDraft}
            />
            <div className="ag-field-acts">
              <Tooltip>
                <TooltipTrigger
                  render={
                    <Button type="button" className="ag-icon ag-compose-btn ag-talk" aria-label="Talk" onClick={() => (agent.talk = true)}>
                      <Icon name="mic" bold size={18} />
                    </Button>
                  }
                />
                <TooltipContent className="ui-tip" side="top" sideOffset={8}>
                  Talk
                </TooltipContent>
              </Tooltip>
              <Button type="submit" className={cx('round send ag-send', { off: !draft.trim() })} aria-label="Send" disabled={!draft.trim()}>
                <Icon name="send" size={16} />
              </Button>
            </div>
          </Field>
        </Beam>
      </form>
    </aside>
  )
}
