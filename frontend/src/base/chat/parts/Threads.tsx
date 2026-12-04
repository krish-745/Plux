'use client'
/*
 * Threads: the student's chats, on assistant-ui's ThreadListPrimitive. Each row shows its title, its last line and
 * when, in words; tap to switch, archive from the row (with the archived ones folded below, each one tap back).
 * The list is pure data: a small external-store runtime of its own turns the props into assistant-ui's thread list.
 * The Board's drawer is the same list: every board is a thread, grouped under headings (`groups`), with its own words
 * ("Boards", "New board") and no archive on lessons that were never opened.
 */
import { createContext, useContext, useId, useState, type ReactNode } from 'react'
import { AssistantRuntimeProvider, ThreadListItemPrimitive, ThreadListPrimitive, useAuiState, useExternalStoreRuntime, type ThreadMessageLike } from '@assistant-ui/react'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { whenWords } from './words'
import type { ThreadInfo } from './types'

const NO_MESSAGES: ThreadMessageLike[] = []

type Props = {
  threads: readonly ThreadInfo[]
  current?: string
  now: number
  loading?: boolean
  onSwitch?: (id: string) => void
  onNew?: () => void
  onArchive?: (id: string) => void
  onUnarchive?: (id: string) => void
  /** The list's heading and its new-thread button. Default: "Chats", "New chat". */
  label?: string
  newLabel?: string
  /** What the list says before it has anything. */
  emptyText?: string
  /** Headings, in order: each live thread sits under its `group`. Threads with no group come first, unheaded. */
  groups?: readonly string[]
  /** Rows offer Archive (default true). */
  archivable?: boolean
  /** A quiet line under the list. */
  foot?: ReactNode
}

const CanArchive = createContext(true)

export function ThreadList(props: Props) {
  const { threads, current, now, onSwitch, onNew, onArchive, onUnarchive } = props
  const toData = (t: ThreadInfo) => ({ id: t.id, title: t.title, custom: { last: t.last, at: t.at, now } })
  const runtime = useExternalStoreRuntime<ThreadMessageLike>({
    messages: NO_MESSAGES,
    convertMessage: (m) => m,
    onNew: async () => {},
    adapters: {
      threadList: {
        threadId: current,
        isLoading: props.loading,
        threads: threads.filter((t) => !t.archived).map((t) => ({ ...toData(t), status: 'regular' as const })),
        archivedThreads: threads.filter((t) => t.archived).map((t) => ({ ...toData(t), status: 'archived' as const })),
        onSwitchToThread: (id: string) => onSwitch?.(id),
        onSwitchToNewThread: () => onNew?.(),
        onArchive: (id: string) => onArchive?.(id),
        onUnarchive: (id: string) => onUnarchive?.(id)
      }
    }
  })
  return (
    <AssistantRuntimeProvider runtime={runtime}>
      <Inner {...props} />
    </AssistantRuntimeProvider>
  )
}

function Inner({ threads, loading, label = 'Chats', newLabel = 'New chat', emptyText, groups, archivable = true, foot }: Props) {
  const [showArchived, setShowArchived] = useState(false)
  const body = useId()
  const liveThreads = threads.filter((t) => !t.archived)
  const live = liveThreads.length
  const archived = threads.length - live
  /* Grouped: each heading lists its rows by their index in the live list, so assistant-ui still owns every row. */
  const sections = groups
    ? [undefined, ...groups].map((g) => ({ g, idx: liveThreads.flatMap((t, i) => ((t.group && groups.includes(t.group) ? t.group : undefined) === g ? [i] : [])) })).filter((s) => s.idx.length)
    : null
  return (
    <CanArchive.Provider value={archivable}>
    <ThreadListPrimitive.Root className="cht-pt cht-threads" aria-label={label}>
      <header className="cht-threads-head">
        <h4>{label}</h4>
        <ThreadListPrimitive.New className="pill small ghosted">
          <Icon name="plus" size={14} />
          {newLabel}
        </ThreadListPrimitive.New>
      </header>
      {loading ? (
        <p className="cht-part-empty">
          <i className="cht-spin" aria-hidden="true" /> Getting your {label.toLowerCase()}
        </p>
      ) : live === 0 ? (
        <p className="cht-part-empty">{emptyText ?? 'No chats yet. Start one and it stays here.'}</p>
      ) : sections ? (
        sections.map((s) => (
          <section key={s.g ?? '-'} className="cht-threads-group" aria-label={s.g}>
            {s.g && <h5 className="cht-threads-group-h">{s.g}</h5>}
            <div className="cht-threads-list" role="list">
              {s.idx.map((i) => (
                <ThreadListPrimitive.ItemByIndex key={liveThreads[i]?.id ?? i} index={i} components={{ ThreadListItem: Row }} />
              ))}
            </div>
          </section>
        ))
      ) : (
        <div className="cht-threads-list" role="list">
          <ThreadListPrimitive.Items components={{ ThreadListItem: Row }} />
        </div>
      )}
      {archived > 0 && !loading && (
        <div className="cht-threads-arch">
          <button type="button" className="cht-threads-arch-head" aria-expanded={showArchived} aria-controls={body} onClick={() => setShowArchived((o) => !o)}>
            <span>Archived</span>
            <span className="cht-tb-meta">{archived}</span>
            <Icon name="chev" size={12} className={cx('cht-tb-caret', { open: showArchived })} />
          </button>
          <div id={body} className="cht-tb-body" data-open={showArchived} inert={!showArchived}>
            <div className="cht-threads-list is-archived" role="list">
              <ThreadListPrimitive.Items archived components={{ ThreadListItem: ArchivedRow }} />
            </div>
          </div>
        </div>
      )}
      {foot && <p className="cht-threads-foot">{foot}</p>}
    </ThreadListPrimitive.Root>
    </CanArchive.Provider>
  )
}

type Custom = { last?: string; at?: number; now?: number }

function useRow() {
  const title = useAuiState((s) => s.threadListItem.title)
  const custom = useAuiState((s) => s.threadListItem.custom) as Custom | undefined
  const when = custom?.at !== undefined && custom.now !== undefined ? whenWords(custom.at, custom.now) : ''
  return { title: title || 'New chat', last: custom?.last ?? '', when }
}

function Row() {
  const { title, last, when } = useRow()
  const canArchive = useContext(CanArchive)
  return (
    <ThreadListItemPrimitive.Root className="cht-thread" role="listitem">
      <ThreadListItemPrimitive.Trigger className="cht-thread-hit">
        <span className="cht-thread-top">
          <b className="cht-thread-title">{title}</b>
          <time className="cht-thread-when">{when}</time>
        </span>
        {last && <span className="cht-thread-last">{last}</span>}
      </ThreadListItemPrimitive.Trigger>
      {canArchive && (
        <ThreadListItemPrimitive.Archive className="ghost cht-ghost-sm cht-thread-act" aria-label={`Archive ${title}`}>
          <Icon name="pack" size={15} />
        </ThreadListItemPrimitive.Archive>
      )}
    </ThreadListItemPrimitive.Root>
  )
}

function ArchivedRow() {
  const { title, when } = useRow()
  return (
    <ThreadListItemPrimitive.Root className="cht-thread is-archived" role="listitem">
      <span className="cht-thread-hit">
        <span className="cht-thread-top">
          <b className="cht-thread-title">{title}</b>
          <time className="cht-thread-when">{when}</time>
        </span>
      </span>
      <ThreadListItemPrimitive.Unarchive className="pill small ghosted cht-thread-act">Bring back</ThreadListItemPrimitive.Unarchive>
    </ThreadListItemPrimitive.Root>
  )
}
