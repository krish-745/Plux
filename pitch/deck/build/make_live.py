"""Writes review_live/index.html: the team review page published as an Artifact (comments are claude.ai threads)."""
import base64, html, json
meta = json.load(open('/tmp/deckwork/live_meta.json'))
font = base64.b64encode(open('assets/AlloVariable.woff2', 'rb').read()).decode()
E = html.escape
rail, cards = [], []
for m in meta:
    sid = 's-' + m['n'].lower()
    kind = 'Appendix ' if m['appx'] else 'Slide '
    t = E(m['title']) or '<span class="none">No title on this slide</span>'
    rail.append(f'<a href="#{sid}" class="{"ax" if m["appx"] else "mn"}"><b>{E(m["n"])}</b><span>{t}</span></a>')
    cards.append(f'''<article class="slide {"ax" if m["appx"] else "mn"}" id="{sid}">
  <header><span class="num">{kind}{E(m["n"])}</span><h2>{t}</h2></header>
  <img src="{m["img"]}" alt="{kind}{E(m["n"])}: {E(m["title"])}" loading="lazy" width="1600" height="900">
</article>''')
n_main = sum(1 for m in meta if not m['appx'])
page = f'''<title>Plux Deck Review</title>
<meta name="claude:search" content="A review board for the Plux team pitch deck. Every slide of the deck is shown in order as an image with its number and title, so teammates can leave comment threads on any slide. Dark warm design with an amber accent and a slide index. Also called deck feedback board or slide review.">
<meta name="claude:viewport-fit-sides" content="cover">
<style>
@font-face {{ font-family: 'Allo'; src: url(data:font/woff2;base64,{font}) format('woff2'); font-weight: 100 900; font-display: swap; }}
/* Layout: sticky top bar; index rail beside a single column of slides (rail hides on phones). Single dark look, matching the deck. */
:root {{
  --ground: #15110d; --deep: #0f0c09; --raise: #221d18; --line: rgb(244 241 236 / .10);
  --paper: #f4f1ec; --soft: rgb(244 241 236 / .70); --faint: rgb(244 241 236 / .46);
  --amber: #d8a25e; --amber-ink: #2a1c0c; --pis: #bed599;
  --sans: 'Allo', ui-sans-serif, system-ui, -apple-system, 'Segoe UI', sans-serif;
  color-scheme: dark;
}}
html, body {{ background: var(--ground); color: var(--paper); }}
body {{ font-family: var(--sans); font-size: 15px; line-height: 1.5; padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px)); padding-block: 0 64px; }}
body::before {{ content: ""; position: fixed; inset: 0 0 auto; height: env(safe-area-inset-top, 0px); z-index: 10; background: var(--deep); }}
a {{ color: inherit; }}
.bar {{ position: sticky; top: env(safe-area-inset-top, 0px); z-index: 5; background: rgb(15 12 9 / .92); backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px); border-bottom: 1px solid var(--line); margin-inline: calc(-1 * max(16px, env(safe-area-inset-left, 0px))); padding: 12px max(16px, env(safe-area-inset-left, 0px)); display: flex; align-items: center; gap: 14px; flex-wrap: wrap; }}
.brand {{ font-weight: 700; font-size: 18px; letter-spacing: -.01em; }}
.brand b {{ color: var(--amber); font-weight: 700; }}
.chips {{ display: flex; gap: 6px; margin-left: auto; }}
.chips button {{ font: inherit; font-size: 13px; color: var(--soft); background: var(--raise); border: 1px solid var(--line); border-radius: 999px; padding: 5px 12px; cursor: pointer; }}
.chips button[aria-pressed="true"] {{ color: var(--amber); border-color: var(--amber); }}
.chips button:focus-visible, .rail a:focus-visible {{ outline: 2px solid var(--amber); outline-offset: 2px; }}
.wrap {{ display: grid; grid-template-columns: 260px minmax(0, 1fr); gap: 32px; max-width: 1500px; margin: 0 auto; padding-top: 24px; }}
.rail {{ position: sticky; top: calc(env(safe-area-inset-top, 0px) + 72px); align-self: start; max-height: calc(100vh - 96px); overflow-y: auto; display: flex; flex-direction: column; gap: 2px; padding-right: 6px; }}
.rail .group {{ font-size: 11px; text-transform: uppercase; letter-spacing: .08em; color: var(--faint); padding: 12px 8px 6px; }}
.rail a {{ display: grid; grid-template-columns: 34px 1fr; gap: 6px; text-decoration: none; padding: 6px 8px; border-radius: 8px; font-size: 13px; color: var(--soft); line-height: 1.35; }}
.rail a:hover {{ background: var(--raise); color: var(--paper); }}
.rail a b {{ color: var(--faint); font-weight: 600; font-variant-numeric: tabular-nums; }}
.rail a span {{ display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }}
main {{ min-width: 0; display: flex; flex-direction: column; gap: 40px; }}
.intro {{ background: var(--raise); border: 1px solid var(--line); border-radius: 16px; padding: 20px 22px; display: grid; gap: 10px; max-width: 900px; }}
.intro h1 {{ font-size: 26px; line-height: 1.2; letter-spacing: -.015em; text-wrap: balance; }}
.intro p, .intro li {{ color: var(--soft); max-width: 68ch; }}
.intro ol {{ padding-left: 20px; display: grid; gap: 4px; }}
.intro strong {{ color: var(--paper); }}
.stats {{ display: flex; gap: 18px; flex-wrap: wrap; color: var(--faint); font-size: 13px; }}
.stats b {{ color: var(--amber); font-variant-numeric: tabular-nums; }}
.section {{ font-size: 12px; text-transform: uppercase; letter-spacing: .1em; color: var(--amber); border-top: 1px solid var(--line); padding-top: 18px; margin-bottom: -18px; }}
.slide {{ display: grid; gap: 12px; scroll-margin-top: calc(env(safe-area-inset-top, 0px) + 80px); }}
.slide header {{ display: flex; align-items: baseline; gap: 14px; flex-wrap: wrap; }}
.slide .num {{ font-size: 12px; text-transform: uppercase; letter-spacing: .08em; color: var(--faint); font-weight: 600; white-space: nowrap; font-variant-numeric: tabular-nums; }}
.slide h2 {{ font-size: 19px; font-weight: 600; line-height: 1.3; text-wrap: balance; min-width: 0; flex: 1; }}
.slide img {{ width: 100%; max-width: 100%; height: auto; aspect-ratio: 16 / 9; border-radius: 10px; background: var(--deep); box-shadow: 0 0 0 1px var(--line), 0 18px 50px rgb(0 0 0 / .45); }}
.none {{ color: var(--faint); font-style: italic; font-weight: 400; }}
.hide-mn .mn, .hide-ax .ax {{ display: none; }}
@media (max-width: 900px) {{ .wrap {{ grid-template-columns: minmax(0, 1fr); }} .rail {{ display: none; }} .chips {{ margin-left: 0; }} }}
</style>
<div class="bar">
  <div class="brand">{{<b>plux</b>}} deck review</div>
  <div class="chips" role="group" aria-label="Show slides">
    <button id="f-all" aria-pressed="true">All</button><button id="f-main" aria-pressed="false">Main</button><button id="f-appx" aria-pressed="false">Appendix</button>
  </div>
</div>
<div class="wrap" id="wrap">
  <nav class="rail" aria-label="Slide index"><div class="group">Main talk</div>{"".join(r for r, m in zip(rail, meta) if not m["appx"])}<div class="group">Appendix</div>{"".join(r for r, m in zip(rail, meta) if m["appx"])}</nav>
  <main>
    <section class="intro">
      <h1>Review the pitch deck, slide by slide</h1>
      <ol>
        <li><strong>Comment on any slide.</strong> Use the comment button and point at the slide or its title. Say what's wrong and what would be better.</li>
        <li><strong>Reply to each other</strong> in the same thread, so one slide's discussion stays together.</li>
        <li><strong>Want Claude to change it?</strong> Mention @claude or choose Send to Claude on the thread. Claude reads the thread, updates the slide and replies with what changed.</li>
      </ol>
      <div class="stats"><span><b>{n_main}</b> main slides</span><span><b>{len(meta) - n_main}</b> appendix slides</span><span>1920 × 1080, the same render as the PDF</span></div>
    </section>
    <div class="section mn">Main talk</div>
    {"".join(c for c, m in zip(cards, meta) if not m["appx"])}
    <div class="section ax">Appendix</div>
    {"".join(c for c, m in zip(cards, meta) if m["appx"])}
  </main>
</div>
<script>
const wrap = document.getElementById('wrap');
const set = f => {{
  wrap.classList.toggle('hide-ax', f === 'main'); wrap.classList.toggle('hide-mn', f === 'appx');
  for (const [id, k] of [['f-all', 'all'], ['f-main', 'main'], ['f-appx', 'appx']]) document.getElementById(id).setAttribute('aria-pressed', String(f === k));
}};
document.getElementById('f-all').onclick = () => set('all');
document.getElementById('f-main').onclick = () => set('main');
document.getElementById('f-appx').onclick = () => set('appx');
</script>
'''
open('review_live/index.html', 'w').write(page)
print('ok', len(page) // 1024, 'KB')
