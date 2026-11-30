import { Button } from '@ui-sdk/react/button'
import { Dialog, DialogBackdrop, DialogClose, DialogContent, DialogDescription, DialogTitle } from '@ui-sdk/react/dialog'
import { Field, FieldLabel } from '@ui-sdk/react/field'
import { ScrollArea, ScrollAreaContent, ScrollAreaScrollToEnd, ScrollAreaScrollbar, ScrollAreaThumb, ScrollAreaViewport, createScrollAreaController } from '@ui-sdk/react/scroll-area'
import { Separator } from '@ui-sdk/react/separator'
import { Textarea } from '@ui-sdk/react/textarea'
import { Toolbar, ToolbarButton, ToolbarSeparator } from '@ui-sdk/react/toolbar'
import { Tooltip, TooltipContent, TooltipTrigger } from '@ui-sdk/react/tooltip'
import { useEffect, useRef, useState } from 'react'
import Icon, { MascotIcon } from '@/base/Icon'
import { cx } from '@/base/cx'
import { persona } from '@/base/journey'
import { useTrack } from '@/base/store'
import { SUBJECT_WORD, dock } from '@/mvp/dock'
import { agent, ask, clearAgent, closeAgent, launchedFrom, popToSidebar } from './agent'
import { Beam } from './fx'
import TurnItem from './TurnItem'

export default function FullScreenChat() {
  useTrack(agent, dock)
  const field = useRef<HTMLTextAreaElement>(null)
  const [scroll] = useState(createScrollAreaController)
  const [draft, setDraft] = useState('')
  const chips = persona().chips
  const n = agent.turns.length
  const busy = agent.working

  useEffect(() => {
    if (agent.fullscreen) scroll.scrollToEnd({ behavior: 'smooth' })
  }, [n, agent.fullscreen, scroll])

  function send(raw = draft) {
    const text = raw.trim()
    if (!text) return
    launchedFrom(field.current?.getBoundingClientRect() ?? null)
    ask(text, dock.subject, { from: 'fullscreen' })
    setDraft('')
  }

  return (
    <Dialog
      open={agent.fullscreen}
      modal
      persistentElements={['.sw-trigger', '.proto-picker']}
      onOpenChange={(open, details) => {
        if (!open) {
          if (details.reason === 'escape-key' && draft.trim() && document.activeElement === field.current) {
            details.cancel()
            return
          }
          closeAgent()
        }
      }}
    >
      <DialogBackdrop className="ag-fs-backdrop" />
      <DialogContent inline className="ag-fs" initialFocus="#ag-fs-input" finalFocus="none" data-dock-keep="">
        <div className="ag-fs-shell">
          <header className="ag-fs-head">
            <div className="ag-who">
              <MascotIcon size={30} className="ag-face" />
              <div className="ag-who-copy">
                <DialogTitle className="ag-fs-title">Plux</DialogTitle>
                <span className="ui-status ag-status" data-state={busy ? 'working' : 'idle'} role="status">
                  {busy ? 'On it' : 'Conversation'}
                </span>
              </div>
            </div>
            <DialogDescription className="mv-sr">Ask Plux questions or tell it to open sections and update your plan.</DialogDescription>
            <Toolbar className="ag-fs-acts" aria-label="Conversation actions">
              <Tooltip>
                <TooltipTrigger
                  render={
                    <ToolbarButton className="ag-icon ag-fs-icon" aria-label="New chat" onClick={clearAgent} disabled={!n}>
                      <Icon name="plus" bold size={18} />
                    </ToolbarButton>
                  }
                />
                <TooltipContent className="ui-tip" side="bottom" sideOffset={8}>
                  New chat
                </TooltipContent>
              </Tooltip>
              <ToolbarSeparator className="ag-tb-sep" />
              <ToolbarButton className="ag-fs-sidebtn" aria-label="Open in sidebar" onClick={popToSidebar}>
                <Icon name="panel" size={16} />
                <span>Sidebar</span>
              </ToolbarButton>
              <Tooltip>
                <TooltipTrigger
                  render={
                    <DialogClose
                      render={
                        <ToolbarButton className="ag-icon ag-fs-icon" aria-label="Close, Esc">
                          <Icon name="close" bold size={18} />
                        </ToolbarButton>
                      }
                    />
                  }
                />
                <TooltipContent className="ui-tip" side="bottom" sideOffset={8}>
                  Close · Esc
                </TooltipContent>
              </Tooltip>
            </Toolbar>
          </header>

          <Separator className="ag-fs-sep" />

          <ScrollArea type="hover" stickToEnd controller={scroll} className="ag-scroll-area ag-fs-scroll">
            <ScrollAreaViewport className="ag-scroll-vp" role="log" aria-label="Conversation messages" aria-live="polite">
              <ScrollAreaContent className="ag-scroll-inner">
                {n === 0 ? (
                  <div className="ag-fs-empty">
                    <p>Ask me anything about your courses, progress or plan. Need me to open a section or move a card? Just tell me.</p>
                    <div className="ag-fs-chips">
                      {chips.map((c) => (
                        <Button key={c} type="button" className="pill small ghosted" onClick={() => send(c)}>
                          {c}
                        </Button>
                      ))}
                    </div>
                  </div>
                ) : (
                  <ol className="ag-log ag-fs-log">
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
            className="ag-compose ag-fs-compose"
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
            <Beam active={busy} size="sm" strength={0.85} duration={1.05} borderRadius={26} className="ag-field-beam">
              <Field className="ag-field ag-fs-field" name="prompt">
                <FieldLabel className="mv-sr" htmlFor="ag-fs-input">
                  Ask Plux
                </FieldLabel>
                <Textarea
                  id="ag-fs-input"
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
        </div>
      </DialogContent>
    </Dialog>
  )
}
