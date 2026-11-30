'use client'
/**
 * The dev switcher: one pill, bottom left, naming where you are. It opens a nested menu: each place, then the
 * screen that exists and the views PRD v2 still needs (their briefs, #todo/<id>), then the other screens and the
 * Studio's labs. Dev only (App shows it with ?dev on /mvp). Built on ui-sdk's Menu: arrows, typeahead, Escape.
 */
import { Menu, MenuContent, MenuGroup, MenuGroupLabel, MenuItem, MenuItemIndicator, MenuRadioGroup, MenuRadioItem, MenuSeparator, MenuSub, MenuSubContent, MenuSubTrigger, MenuTrigger } from '@ui-sdk/react/menu'
import { PLACES, viewById } from './plan'
import { STUDIO_SUBS } from './subs'
import { GROUNDS, ICON_SETS, LOOKS, look } from '@/base/look'
import { useTrack } from '@/base/store'

const DOT: Record<string, string> = { Exists: 'ok', Partial: 'part', Missing: 'miss' }
const dot = (status: string) => DOT[status.split(' ')[0]!] ?? 'else'

const MORE = [
  { href: '#landing', label: 'Landing' },
  { href: '#fork', label: 'Fork' },
  { href: '#lessons', label: 'Lessons' },
  { href: '#dev/holo', label: 'Holo card (bare)' }
]

function Chevron() {
  return (
    <svg className="sw-chev" viewBox="0 0 16 16" aria-hidden="true">
      <path d="M6 4l4 4-4 4" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  )
}

/** where the hash points, in words: "Today", "Today · Daily deck swipe", "Studio · Experiments" */
function here(screen: string, screens: { id: string; label: string }[]) {
  const sub = location.hash.split('/')[1] ?? ''
  if (screen === 'todo') {
    const hit = viewById(sub)
    return hit ? { place: hit.place.label, view: hit.view.name } : { place: 'To design', view: '' }
  }
  if (screen === 'studio') return { place: 'Studio', view: STUDIO_SUBS.find((s) => s.id === sub)?.label ?? '' }
  const place = PLACES.find((p) => p.screen === screen && p.id !== 'dock')
  return { place: place?.label ?? screens.find((s) => s.id === screen)?.label ?? screen, view: '' }
}

export default function Switcher({ screen, screens }: { screen: string; screens: { id: string; label: string }[] }) {
  const at = here(screen, screens)
  const current = location.hash
  const has = new Set(screens.map((s) => s.id))
  useTrack(look)

  return (
    <Menu>
      <MenuTrigger className="sw-trigger" aria-label={`Prototype: ${at.place}${at.view ? `, ${at.view}` : ''}. Switch screen`}>
        <span className="sw-badge">MVP</span>
        <b>{at.place}</b>
        {at.view && <span className="sw-view">{at.view}</span>}
        <svg className="sw-caret" viewBox="0 0 16 16" aria-hidden="true">
          <path d="M4 10l4-4 4 4" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </MenuTrigger>
      <MenuContent className="ui-menu sw-menu" side="top" align="start" sideOffset={8} collisionPadding={12}>
        <MenuGroup>
          <MenuGroupLabel className="ui-menu-label">Places</MenuGroupLabel>
          {PLACES.map((p) => {
            const built = p.views.filter((v) => v.status.startsWith('Exists')).length
            const open = p.screen && p.id !== 'dock' && has.has(p.screen) ? `#${p.screen}` : null
            return (
              <MenuSub key={p.id}>
                <MenuSubTrigger className="ui-menu-item" data-current={at.place === p.label || undefined}>
                  <span className="ui-menu-text">
                    {p.label}
                    {p.isNew && <span className="sw-new">new</span>}
                  </span>
                  <small className="ui-menu-meta">
                    {built}/{p.views.length}
                  </small>
                  <Chevron />
                </MenuSubTrigger>
                <MenuSubContent className="ui-menu sw-menu" sideOffset={4} collisionPadding={12}>
                  {open && (
                    <>
                      <MenuItem className="ui-menu-item sw-open" render={<a href={open} />} aria-current={current === open ? 'page' : undefined}>
                        <span className="ui-menu-text">Open {p.label}</span>
                        <small className="ui-menu-meta">screen</small>
                      </MenuItem>
                      <MenuSeparator className="ui-menu-sep" />
                    </>
                  )}
                  <MenuGroup>
                    <MenuGroupLabel className="ui-menu-label">Views to design</MenuGroupLabel>
                    {p.views.map((v) => {
                      const href = `#todo/${v.id}`
                      return (
                        <MenuItem key={v.id} className="ui-menu-item" render={<a href={href} />} aria-current={current === href ? 'page' : undefined}>
                          <i className={`rs-dot ${dot(v.status)}`} aria-hidden="true" />
                          <span className="ui-menu-text">{v.name}</span>
                          <small className="ui-menu-meta">
                            {v.status.split(' ')[0]} · {v.pri}
                          </small>
                        </MenuItem>
                      )
                    })}
                  </MenuGroup>
                </MenuSubContent>
              </MenuSub>
            )
          })}
        </MenuGroup>
        <MenuSeparator className="ui-menu-sep" />
        <MenuSub>
          <MenuSubTrigger className="ui-menu-item">
            <span className="ui-menu-text">More screens</span>
            <Chevron />
          </MenuSubTrigger>
          <MenuSubContent className="ui-menu sw-menu" sideOffset={4} collisionPadding={12}>
            {MORE.map((m) => (
              <MenuItem key={m.href} className="ui-menu-item" render={<a href={m.href} />} aria-current={current === m.href ? 'page' : undefined}>
                <span className="ui-menu-text">{m.label}</span>
              </MenuItem>
            ))}
          </MenuSubContent>
        </MenuSub>
        <MenuSub>
          <MenuSubTrigger className="ui-menu-item sw-studio" data-current={screen === 'studio' || undefined}>
            <span className="ui-menu-text">Studio</span>
            <Chevron />
          </MenuSubTrigger>
          <MenuSubContent className="ui-menu sw-menu" sideOffset={4} collisionPadding={12}>
            {STUDIO_SUBS.map((s) => {
              const href = `#studio${s.id ? `/${s.id}` : ''}`
              return (
                <MenuItem key={s.id} className="ui-menu-item" render={<a href={href} />} aria-current={current === href ? 'page' : undefined}>
                  <span className="ui-menu-text">{s.label}</span>
                  <small className="ui-menu-meta">{s.note}</small>
                </MenuItem>
              )
            })}
            <MenuSeparator className="ui-menu-sep" />
            <MenuItem className="ui-menu-item" render={<a href="/lab" />}>
              <span className="ui-menu-text">Avatar lab</span>
              <small className="ui-menu-meta">/lab</small>
            </MenuItem>
          </MenuSubContent>
        </MenuSub>
        <MenuSeparator className="ui-menu-sep" />
        <MenuGroup>
          <MenuGroupLabel className="ui-menu-label">A/B</MenuGroupLabel>
          <MenuSub>
            <MenuSubTrigger className="ui-menu-item">
              <span className="ui-menu-text">Look</span>
              <small className="ui-menu-meta">{LOOKS.find((l) => l.id === look.look)?.label}</small>
              <Chevron />
            </MenuSubTrigger>
            <MenuSubContent className="ui-menu sw-menu" sideOffset={4} collisionPadding={12}>
              <MenuRadioGroup value={look.look} onValueChange={(v) => (look.look = v as never)}>
                {LOOKS.map((l) => (
                  <MenuRadioItem key={l.id} value={l.id} className="ui-menu-item">
                    <MenuItemIndicator className="sw-tick">
                      <i className="rs-dot ok" aria-hidden="true" />
                    </MenuItemIndicator>
                    <span className="ui-menu-text">{l.label}</span>
                  </MenuRadioItem>
                ))}
              </MenuRadioGroup>
            </MenuSubContent>
          </MenuSub>
          <MenuSub>
            <MenuSubTrigger className="ui-menu-item">
              <span className="ui-menu-text">Icons</span>
              <small className="ui-menu-meta">{ICON_SETS.find((l) => l.id === look.icons)?.label}</small>
              <Chevron />
            </MenuSubTrigger>
            <MenuSubContent className="ui-menu sw-menu" sideOffset={4} collisionPadding={12}>
              <MenuRadioGroup value={look.icons} onValueChange={(v) => (look.icons = v as never)}>
                {ICON_SETS.map((l) => (
                  <MenuRadioItem key={l.id} value={l.id} className="ui-menu-item">
                    <MenuItemIndicator className="sw-tick">
                      <i className="rs-dot ok" aria-hidden="true" />
                    </MenuItemIndicator>
                    <span className="ui-menu-text">{l.label}</span>
                  </MenuRadioItem>
                ))}
              </MenuRadioGroup>
            </MenuSubContent>
          </MenuSub>
          <MenuSub>
            <MenuSubTrigger className="ui-menu-item">
              <span className="ui-menu-text">Ground</span>
              <small className="ui-menu-meta">{GROUNDS.find((l) => l.id === look.ground)?.label}</small>
              <Chevron />
            </MenuSubTrigger>
            <MenuSubContent className="ui-menu sw-menu" sideOffset={4} collisionPadding={12}>
              <MenuRadioGroup value={look.ground} onValueChange={(v) => (look.ground = v as never)}>
                {GROUNDS.map((l) => (
                  <MenuRadioItem key={l.id} value={l.id} className="ui-menu-item">
                    <MenuItemIndicator className="sw-tick">
                      <i className="rs-dot ok" aria-hidden="true" />
                    </MenuItemIndicator>
                    <span className="ui-menu-text">{l.label}</span>
                  </MenuRadioItem>
                ))}
              </MenuRadioGroup>
            </MenuSubContent>
          </MenuSub>
        </MenuGroup>
      </MenuContent>
    </Menu>
  )
}
