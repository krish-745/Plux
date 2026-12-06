#!/usr/bin/env python3
"""Build data/sources.csv: one row per source of anything that ships in seed_data/.

Seed rows are traced to their origin, then grouped into sources:
  external  -> scrape item (manifest, items.d, link catalogue) or, failing that, a URL group
  institute -> (graph, document type), masked
  rules     -> seed/rules/sources.csv register
  generated -> bank question family, graph/skill build, embeddings, WDI figures
Run: python seed/sources/build_data_sources.py [--check]
Env FUNDA_EXTERNAL / FUNDA_INTERNAL point at the local scrape folders (gitignored, not shipped).
"""
import csv, functools, glob, hashlib, json, os, re, subprocess, sys
from collections import defaultdict
from urllib.parse import urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SEED = os.path.join(ROOT, 'seed_data')
OUT = os.path.join(ROOT, 'data', 'sources.csv')
EXT = os.environ.get('FUNDA_EXTERNAL', 'C:/Users/rahul/Downloads/funda-interiit/External Scrapped Data')
FAMS = sorted((f.removesuffix('.py') for f in os.listdir(os.path.join(ROOT, 'bank', 'families')) if not f.startswith(('_', 'REPORT'))), key=len, reverse=True)
GEN = 'prototype/seed_data/generators/'  # where scripts/stage-prototype-seed.sh puts generator code
SITE_LICENCE = {'wikibooks.org': 'CC-BY-SA (per revision)', 'wikipedia.org': 'CC-BY-SA (per revision)', 'wikiversity.org': 'CC-BY-SA (per revision)',
                'stackexchange.com': 'CC-BY-SA (per post)'}
INST_URL = 'https://<ACADEMIC_CELL>.<INSTITUTE>.ac.in/'  # institute material and catalogue rows
RULES_URL = 'https://<INSTITUTE>.ac.in/'  # rules documents (ordinance, orders, curricula); placeholder, owner to set
INST_URL = 'https://<ACADEMIC_CELL>.<INSTITUTE>.ac.in/'
GRAPHS = ['common', 'cs', 'design', 'econ', 'founder', 'me', 'upsc']
# retrieved_basis and sha256_basis are still tracked per source in memory but not written (see SOURCES_CSV_REVIEW.md)
COLS = ['source_id', 'title', 'kind', 'section_or_page', 'retrieved', 'sha256', 'locator', 'licence', 'access', 'used_for', 'graphs', 'rows_in_seed']
INSTITUTE_CHECKED = '2026-11-17'  # Internal Scrapped Data/README.md "Last checked"
LICENCE_FIX = {'CC BY-NC-SA 4.0': 'CC-BY-NC-SA-4.0', 'OGL v3.0': 'OGL-UK-3.0', 'CC BY 4.0': 'CC-BY-4.0',
               'CC BY-SA 4.0': 'CC-BY-SA-4.0', 'CC BY-SA 3.0': 'CC-BY-SA-3.0'}


def jload(p, default=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except OSError:
        return default


def jl(p):
    try:
        with open(p, encoding='utf-8') as f:
            return [json.loads(x) for x in f if x.strip()]
    except OSError:
        return []


def sha(b):
    return hashlib.sha256(b).hexdigest()


def sha_files(paths, base=ROOT):
    """SHA-256 over sorted (path relative to base, bytes); recomputable from the shipped copy."""
    h = hashlib.sha256()
    for p in sorted(paths):
        h.update(os.path.relpath(p, base).replace('\\', '/').encode() + b'\0')
        with open(p, 'rb') as f:
            h.update(f.read())
    return h.hexdigest()


def manifest_hash(keys):
    return sha('\n'.join(sorted(set(keys))).encode())


@functools.lru_cache(maxsize=None)
def gitfirst(rel):
    """Date the file first entered the repo: stable, unlike the last commit date."""
    try:
        out = subprocess.check_output(['git', 'log', '--format=%cs', '--', rel], cwd=ROOT, text=True).split()
        return out[-1] if out else 'unknown'
    except Exception:
        return 'unknown'


@functools.lru_cache(maxsize=None)
def gitdate(rel):
    try:
        return subprocess.check_output(['git', 'log', '-1', '--format=%cs', '--', rel], cwd=ROOT, text=True).strip() or 'unknown'
    except Exception:
        return 'unknown'


def lic(x):
    x = (x or '').strip()
    return LICENCE_FIX.get(x, x) or 'not stated'


def slug(s, n=48):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')[:n] or 'x'


def ocw_key(num, term, year):
    return slug(f'{num}-{term}-{year}'.replace('.', '-'), 40)


def ocw_from_slug(sl):
    """'6-302-feedback-systems-spring-2007' -> ('6-302', 'spring', '2007')"""
    m = re.match(r'^(\d+-[0-9a-z]+?)-(?=[a-z])', sl); t = re.search(r'-(fall|spring|summer|iap)-(\d{4})$', sl)
    return (m.group(1), t.group(1), t.group(2)) if m and t else None


def ocw_from_att(att):
    m = re.match(r'MIT OpenCourseWare, ([\w.]+) (.+?), (Fall|Spring|Summer|IAP) (\d{4})', att or '')
    return (m.group(1).replace('.', '-').lower(), m.group(3).lower(), m.group(4), m.group(2)) if m else None


def url_group(url, attribution=''):
    u = urlparse(url); h = u.netloc.lower().removeprefix('www.'); parts = [p for p in u.path.split('/') if p]
    if h == 'ocw.mit.edu' and len(parts) >= 2 and parts[0] == 'courses':
        return f'{h}/courses/{parts[1]}'
    if h == 'github.com' and len(parts) >= 2:
        return f'{h}/{parts[0]}/{parts[1]}'
    if h.endswith('wikibooks.org') and len(parts) >= 2:
        return f'{h}/wiki/{parts[1].split("/")[0]}'
    if h.endswith('libretexts.org') and len(parts) >= 2:
        return f'{h}/{parts[0]}/{parts[1]}/{parts[2] if len(parts) > 2 else ""}'.rstrip('/')
    if h == 'nptel.ac.in' and len(parts) >= 2:
        return f'{h}/{parts[0]}/{parts[1]}'
    if 'youtube' in h or h == 'youtu.be':
        return 'youtube.com/' + slug(re.split(r'[.(]| CC | Licen', attribution or 'video')[0], 40)
    return h


class Idx:
    """Local scrape records, used to resolve seed rows to real items."""
    def __init__(self):
        self.by_sha, self.by_url, self.items, self.v6 = {}, {}, {}, {}
        for x in jl(f'{EXT}/manifest.jsonl'):
            if x.get('sha256'):
                self.by_sha.setdefault(x['sha256'], x)
            if x.get('url'):
                self.by_url.setdefault(x['url'], x)
        for p in glob.glob(f'{EXT}/items.d/*.jsonl'):
            for x in jl(p):
                self.items[x['item_id']] = x
        for p in glob.glob(f'{EXT}/links/*.jsonl'):
            for x in jl(p):
                if x.get('url') and x.get('parent_id'):
                    self.by_url.setdefault(x['url'], {'item_id': x['parent_id'], 'retrieved_on': None})
        for x in jl(f'{EXT}/deep-goals-v6/manifest.jsonl'):
            self.v6[x['key']] = x
        self.ext_src = {}
        for p in glob.glob(os.path.join(ROOT, 'kg', '*', 'ext', 'sources.json')):
            for s in jload(p, []):
                self.ext_src.setdefault(s['sha256'], s)

    def item_of(self, sh, url):
        r = self.by_sha.get(sh) or self.by_url.get(url)
        return r.get('item_id') if r else None


def institute_locator(loc, team):
    """Every institute source points to one placeholder, never to the real host or path."""
    if team or not (loc.startswith('<institute-host>') or loc == 'not on file'):
        return loc  # team repo paths and public non-institute sources (NPTEL) stay as recorded
    return RULES_URL


def main(out=OUT):
    ix = Idx()
    S = {}  # source_id -> dict

    def add(sid, **kw):
        s = S.setdefault(sid, dict(source_id=sid, title='', kind='', section_or_page='', retrieved='', retrieved_basis='',
                                   sha256='', sha256_basis='', locator='', licence='', access='', used_for=set(),
                                   graphs=set(), rows=0, keys=[], dates=[]))
        for k, v in kw.items():
            if v and not s.get(k):
                s[k] = v
        return s

    def hit(sid, graph, use, key, date=None):
        s = S[sid]; s['used_for'].add(use); s['graphs'].add(graph); s['rows'] += 1; s['keys'].append(key)
        if date:
            s['dates'].append(date)

    def external(graph, use, sh, url, name, licence, nc, attribution, solution=False):
        iid = ix.item_of(sh, url)
        if iid and ix.items.get(iid, {}).get('url'):
            it = ix.items[iid]; sid = 'SRC-EXT-' + slug(iid.replace(':', '-'), 60)
            o = ocw_from_slug(iid.split(':', 1)[1]) if iid.startswith('mit_ocw:') else None
            if o:
                sid = 'SRC-EXT-mit-ocw-' + ocw_key(*o)
            date = (ix.by_sha.get(sh) or {}).get('retrieved_on') or it.get('retrieved_on')
            add(sid, title=it.get('title') or iid, kind='external', locator=it.get('url') or '',
                licence=lic(it.get('licence_id') or licence), retrieved_basis='scrape manifest (items.d retrieved_on)',
                access='open licence, redistributable' if not it.get('nc') else 'non-commercial licence; check before reuse',
                section_or_page=('commit ' + it['version'].split()[-1][:12] + '; ' if it.get('version') else '') + 'files used listed by hash in file_sources',
                sha256_basis='SHA-256 of the sorted SHA-256 / URL keys of the rows used from this item')
            hit(sid, graph, use, sh or url, date)
            return
        g = url_group(url or '', attribution)
        sid = 'SRC-EXT-' + slug(g.replace('/', '-'), 60)
        oa = ocw_from_att(attribution)
        o = ocw_from_slug(g.split('/courses/', 1)[1]) if g.startswith('ocw.mit.edu/courses/') else None
        if o:
            sid = 'SRC-EXT-mit-ocw-' + ocw_key(*o)
        elif oa:
            sid = 'SRC-EXT-mit-ocw-' + ocw_key(*oa[:3])
        add(sid, title=(f'MIT OCW {oa[0].replace("-", ".")} {oa[3]}, {oa[1].title()} {oa[2]}' if oa else re.split(r'\.? (?:CC|GNU|Apache|BSD|OGL|Open)|, (?:CC|GNU|Apache|BSD)', attribution or '')[0].strip()[:110] or g), kind='external', locator='https://www.youtube.com/' if g.startswith('youtube.com/') else ('https://' + g if '/' in g or '.' in g else g),
            licence=lic(licence) if licence else SITE_LICENCE.get(next((k for k in SITE_LICENCE if g.split('/')[0].endswith(k)), ''), 'not stated'), retrieved_basis='seed packaged (no scrape record found)',
            access='non-commercial licence; check before reuse' if nc else 'open licence, redistributable',
            section_or_page=(attribution or '')[:160],
            sha256_basis='SHA-256 of the sorted SHA-256 / URL keys of the rows used from this source')
        hit(sid, graph, use, sh or url, gitfirst(f'seed_data/kg/{graph}/kg_resources.json'))

    # institute rows grouped by (graph, document type); sha -> (graph, type) from documents.json
    inst_type = {}
    for g in GRAPHS:
        for d in jload(f'{SEED}/kg/{g}/documents.json', []):
            if d['sha256'] not in ix.by_sha and d['sha256'] not in ix.ext_src:
                inst_type[d['sha256']] = (g, d['doc_type'])

    def institute(graph, dtype, key, use):
        dt = {'exam': 'exam_paper', 'exam_solution': 'exam_paper'}.get(dtype, dtype)
        sid = f'SRC-INST-{graph}-{slug(dt)}'
        add(sid, title=f'Institute {dt.replace("_", " ")} ({graph} programmes)', kind='institute',
            locator=INST_URL, licence='institute material, no licence published',
            retrieved=INSTITUTE_CHECKED, retrieved_basis='internal catalogue last checked',
            access='shared by institute for this project',  # past papers included: covered by the institute's consent (product lead, 6 Dec)
            section_or_page='course material by anonymised course code',
            sha256_basis='SHA-256 of the sorted SHA-256 hashes of the files used')
        hit(sid, graph, use, key)


    def archived(graph, use, sh, e):
        """Material that came in a later archive (More Data V2) or was written by the team; no scrape manifest row."""
        att = e.get('attribution') or ''
        if e['archive'] == 'Repository authored notes':
            sid = 'SRC-AUTH-study-notes'
            add(sid, title='Study notes written by the team for this project', kind='authored', locator='kg/packs/notes',
                licence=lic(e.get('licence_id')), access='open licence, redistributable', retrieved_basis='notes file last commit',
                retrieved=gitdate('kg/packs/notes'), section_or_page='original notes (UPSC and others), one file per note',
                sha256_basis='SHA-256 of the sorted SHA-256 keys of the notes used')
        else:
            parts = e['archive_path'].split('/'); item = parts[4] if len(parts) > 5 else (e.get('label') or att)
            sid = 'SRC-EXT-' + slug(item, 60)
            oa = ocw_from_att(att)
            wb = item.startswith('Wikibooks - ') and 'https://en.wikibooks.org/wiki/' + item[len('Wikibooks - '):].replace(' ', '_')
            if wb:
                sid = 'SRC-EXT-' + slug(wb[len('https://'):].replace('/', '-'), 60)
            if 'Grinstead' in att:  # same book as the chance.dartmouth.edu resource row
                sid = 'SRC-EXT-chance-dartmouth-edu'; item = 'chance.dartmouth.edu'; att = att + ' chance.dartmouth.edu'
            if oa:
                sid = 'SRC-EXT-mit-ocw-' + ocw_key(*oa[:3]); item = f'MIT OCW {oa[0].replace("-", ".")} {oa[3]}, {oa[1].title()} {oa[2]}'
            m = re.search(r'((?:github\.com|gitlab\.com)/[\w.-]+/[\w.-]+|[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:org|com|edu|in|gov|uk|net)(?:/[\w.-]+)?)', att)
            zp = os.path.join(os.path.dirname(EXT), e['archive'])
            day = __import__('time').strftime('%Y-%m-%d', __import__('time').localtime(os.path.getmtime(zp))) if os.path.exists(zp) else ''
            add(sid, title=item, kind='external', locator=wb or (('https://' + m.group(1)) if m else ('https://ocw.mit.edu/' if oa else att[:120])), licence=lic(e.get('licence_id')),
                access='non-commercial licence; check before reuse' if e.get('nc') else 'open licence, redistributable',
                retrieved=day, retrieved_basis='archive file date (More Data V2 collection)', section_or_page=att[:160],
                sha256_basis='SHA-256 of the sorted SHA-256 keys of the files used')
        hit(sid, graph, use, sh, None)

    def ext_by_sha(graph, use, sh):
        """A document or note whose hash is in the external scrape but not a resource row."""
        r = ix.by_sha.get(sh); e = ix.ext_src.get(sh)
        if e and not r and not (e.get('archive_path') or '').startswith('Data/') and e.get('archive'):
            archived(graph, use, sh, e); return
        url = (r or {}).get('url')
        if not url:  # no URL on file: take the host or repo named in the attribution, e.g. "(github.com/owner/repo)"
            m = re.search(r'((?:github\.com|gitlab\.com)/[\w.-]+/[\w.-]+|[a-z0-9-]+(?:\.[a-z0-9-]+)+\.[a-z]{2,}(?:/[\w.-]+)?)', (e or {}).get('attribution') or '')
            url = 'https://' + m.group(1) if m else None
        external(graph, use, sh, url, (r or {}).get('title') or (e or {}).get('label'),
                 (e or {}).get('licence_id') or (r or {}).get('licence_id'), bool((e or {}).get('nc')),
                 (e or {}).get('attribution') or '')

    unsourced = defaultdict(int)
    for g in GRAPHS:
        d = f'{SEED}/kg/{g}/'
        for r in jload(d + 'kg_resources.json', []):
            external(g, 'learning resources', r.get('sha256'), r.get('url'), r.get('name'), r.get('licence'),
                     r.get('nc'), r.get('attribution'))
        for r in jload(d + 'documents.json', []):
            sh = r['sha256']
            if sh in inst_type:
                institute(g, r['doc_type'], sh, 'documents')
            else:
                ext_by_sha(g, 'documents', sh)
        for r in jload(d + 'kg_notes.json', []):
            sh = r.get('sha256')
            if sh in inst_type:
                institute(g, inst_type[sh][1], sh, 'notes')
            elif sh in ix.by_sha or sh in ix.ext_src:
                ext_by_sha(g, 'notes', sh)
            else:
                institute(g, 'notes', sh or r['id'], 'notes')
        for r in jload(d + 'kg_question_sources.json', []):
            sh = r['sha256']
            if sh in inst_type:
                institute(g, inst_type[sh][1], sh, 'questions (past papers)')
            else:
                unsourced['question_sources hash in no register'] += 1
        qsrc = {x['question_id']: x['sha256'] for x in jload(d + 'kg_question_sources.json', [])}
        for q in jload(d + 'kg_questions.json', []):
            src, qid = q.get('source'), q['id']
            if not src:
                qsh = qsrc.get(qid) or qsrc.get(q.get('stem_id'))
                if qsh in inst_type:
                    institute(g, inst_type[qsh][1], qid, 'questions (past-paper parts)'); continue
                # shared stems carry no source field; the id names the document kind (q_<course>_<kind>_<hash>_<n>)
                m = re.match(r'q_[a-z0-9]+?_(assignment|tutorial|lab|project)_', qid)
                if q.get('kind') == 'stem' and qid.startswith('q_'):
                    institute(g, m.group(1) if m else 'exam_paper', qid, 'questions (shared stems)'); continue
            if src == 'generated':
                b = qid[2:]
                fam = next((f for f in FAMS if b == f or b.startswith(f + '_')), re.sub(r'_\d+$', '', b))
                fam = re.sub(r'_c\d+$', '', fam)  # quick_band3_c01..c18 share one generator pattern
                sid = f'SRC-GEN-QBANK-{slug(fam)}'
                if sid not in S:
                    fd = os.path.join(SEED, 'generators', 'bank', 'families', fam)  # the copy that ships
                    files = [p for pat in (fd + '/**/*', fd + '_c*/**/*', fd + '.py', fd + '_c*.py')
                             for p in glob.glob(pat, recursive=True) if os.path.isfile(p)
                             and '__pycache__' not in p and not os.path.basename(p).startswith('test_')]
                    hand = fam in ('upsc_gs_mcq', 'csat_verbal')  # written by hand, keys checked by kg/upsc/make_keys.py
                    if hand:
                        files = [os.path.join(SEED, 'generators', 'kg', 'upsc', n) for n in ('keys.json', 'make_keys.py')]
                    add(sid, title=(f'Hand-written UPSC MCQs, family "{fam}" (keys checked by code)' if hand
                                    else f'Question family "{fam}" (code-generated, key computed by code)'),
                        kind='authored' if hand else 'generated', locator=GEN + ('kg/upsc/keys.json' if hand else f'bank/families/{fam}' + ('' if os.path.isdir(fd) or os.path.exists(fd + '.py') else '_c*')), licence='ours (generated by team code)', access='generated',
                        retrieved=max([gitdate(os.path.relpath(p, os.path.join(SEED, 'generators')).replace(chr(92), '/')) for p in files] or ['unknown']), retrieved_basis='generator last commit',
                        sha256=sha_files(files, os.path.join(SEED, 'generators', 'kg', 'upsc') if hand else os.path.join(SEED, 'generators', 'bank', 'families')) if files else '', sha256_basis='SHA-256 over the generator files',
                        section_or_page='spec: bank/SPEC.md')
                hit(sid, g, 'generated questions', qid)
            elif src in ('assignment', 'tutorial', 'pyq'):
                dt = 'exam_paper' if src == 'pyq' else src
                institute(g, dt, qid, 'questions')
            elif src == 'derived':
                institute(g, 'notes', qid, 'questions derived from notes')
            else:
                unsourced[f'{g} question with no source field'] += 1

    # course catalogue rows: external courses resolve to their site, the rest to the institute catalogue
    for g in GRAPHS:
        codes = []
        for c in jload(f'{SEED}/kg/{g}/kg_courses.json', []):
            if c.get('url'):
                external(g, 'course catalogue', None, c['url'], c.get('name'), c.get('licence'), False, '')
            else:
                codes.append(c['course_code'])
        if codes:
            sid = f'SRC-INST-{g}-course-catalogue'
            add(sid, title=f'Institute course catalogue and syllabi ({g} programmes)', kind='institute',
                locator=INST_URL, licence='none stated; public institute document',
                retrieved=INSTITUTE_CHECKED, retrieved_basis='internal catalogue last checked', access='public institute document',
                section_or_page='course code, title, credits, LTPC, semester, syllabus by anonymised course code',
                sha256_basis='SHA-256 of the sorted anonymised course codes')
            for code in codes:
                hit(sid, g, 'course catalogue', code)
    reg = {}
    for r in csv.DictReader(open(os.path.join(ROOT, 'seed', 'rules', 'sources.csv'), encoding='utf-8')):
        if r['registry_id']:
            reg[r['registry_id']] = 'SRC-RULES-' + r['source_key']
    pending_facts = [i for c in jload(f'{SEED}/course_facts.json', []) for i in c.get('registry_source_ids', [])]

    # estimation family reads World Bank figures
    fig = os.path.join(ROOT, 'bank', 'families', 'estimation', 'figures.json')
    if os.path.exists(fig) and 'SRC-GEN-QBANK-estimation' in S:
        add('SRC-EXT-world-bank-wdi', title='World Bank World Development Indicators (figures behind estimation questions)',
            kind='external', locator='https://data.worldbank.org/indicator', licence='CC-BY-4.0',
            access='open licence, redistributable', retrieved=gitdate('bank/families/estimation/figures.json'),
            retrieved_basis='figures file last commit (capture date not stored)', sha256=sha_files([fig]),
            sha256_basis='SHA-256 of bank/families/estimation/figures.json', section_or_page='indicators listed in figures.json')
        S['SRC-EXT-world-bank-wdi']['used_for'].add('generated questions'); S['SRC-EXT-world-bank-wdi']['graphs'].add('common')
        S['SRC-EXT-world-bank-wdi']['rows'] = S['SRC-GEN-QBANK-estimation']['rows']

    # academic rules register (hashes and retrieval dates already recorded there)
    seen = set()
    for r in csv.DictReader(open(os.path.join(ROOT, 'seed', 'rules', 'sources.csv'), encoding='utf-8')):
        k = r['source_key']
        if k in seen:
            continue
        seen.add(k)
        sid = 'SRC-RULES-' + k
        team = 'team' in (r.get('licence') or '').lower() or r.get('sha256') == 'in repo'
        add(sid, title=re.sub(r'\bIIT \w+\b', 'the institute', r['title']), kind='team reference' if team else ('institute' if r['locator'].startswith('<institute-host>') or r['locator'] == 'not on file' else 'external'),
            section_or_page=r['section_or_pages'], retrieved=r['retrieved'], retrieved_basis='rules register',
            sha256=r['sha256'] if re.fullmatch(r'[0-9a-f]{64}', r['sha256']) else 'not on file',
            sha256_basis='SHA-256 of the source file' if re.fullmatch(r'[0-9a-f]{64}', r['sha256']) else 'no local snapshot',
            locator={'NL': 'https://bit.ly/3Rz6UzN', 'NC': 'https://nptel.ac.in/'}.get(k) or institute_locator(r['locator'], team), licence=r.get('licence') or 'not stated',
            access='public institute document' if 'public' in (r.get('licence') or '') else 'see licence')
        S[sid]['used_for'].add('academic rules and course facts'); S[sid]['graphs'].add('rules')
        S[sid]['rows'] = 1 + sum(1 for i in pending_facts if reg.get(i) == sid)

    # The published ordinance is outdated, so these four rows are our own regulations, approved by the
    # competent authority (agreed with Adobe). The hash follows the shipped file: re-run after signing.
    rules_doc = os.path.join(ROOT, 'data', 'knowledge_base', 'academic_rules.md')
    keys = [k for k in 'OGINPR' if 'SRC-RULES-' + k in S]
    if keys:  # one row: the four parts are sections of the same signed document
        o = S['SRC-RULES-O']; o['rows'] = sum(S['SRC-RULES-' + k]['rows'] for k in keys)
        for k in keys:
            if k != 'O':
                del S['SRC-RULES-' + k]
        o.update(title='B.Tech academic regulations (current; compiled for this project, approved by <COMPETENT_AUTHORITY>)',
                 kind='authored', section_or_page='whole document: ordinance rules, online-course credit, 6-month internships, minor application',
                 retrieved='2026-12-06', sha256=sha_files([rules_doc]) if os.path.exists(rules_doc) else 'not on file',
                 locator='data/knowledge_base/academic_rules.md',
                 licence='authored for this project; approved by <COMPETENT_AUTHORITY>', access="shared with the approver's consent")

    # generated graph, skills and embeddings (hash the shipped files themselves)
    kgf = [p for g in GRAPHS for n in ('kg_edges', 'kg_skills', 'kg_nodes', 'kg_topics') for p in [f'{SEED}/kg/{g}/{n}.json'] if os.path.exists(p)]
    add('SRC-GEN-GRAPH', title='Skill graph: skills, topics, nodes and edges (built by kg/build.py)', kind='generated',
        locator=GEN + 'build.py', licence='ours (generated by team code)', access='generated', retrieved=gitdate('kg/build.py'),
        retrieved_basis='build script last commit', sha256=sha_files(kgf, SEED), sha256_basis='SHA-256 over the shipped graph files',
        section_or_page='built by generators/build.py, load_pg.py and release.py; skills from course syllabi, inferred skills tagged by the pipeline')
    S['SRC-GEN-GRAPH'].update(used_for={'skills, topics, edges'}, graphs=set(GRAPHS), rows=len(kgf))
    vec = sorted(glob.glob(f'{SEED}/vectors/**/*.json', recursive=True) + glob.glob(f'{SEED}/part_vectors/**/*.json', recursive=True))
    add('SRC-GEN-VECTORS', title='Embeddings, text-embedding-3-large at 768 dimensions (via LiteLLM)', kind='generated',
        locator=GEN + 'vectors.py', licence='ours (generated by team code)', access='generated', retrieved=gitdate('kb/src/kb/vectors.py'),
        retrieved_basis='export script last commit', sha256=sha_files(vec, SEED), sha256_basis='SHA-256 over the shipped vector files',
        section_or_page='vectors for skills, resources and questions')
    S['SRC-GEN-VECTORS'].update(used_for={'embeddings'}, graphs=set(GRAPHS), rows=len(vec))

    # the student profiles are synthetic (no real student records, guidelines 1.2 data ethics)
    prof = os.path.join(ROOT, 'data', 'student_profiles.json')
    if os.path.exists(prof):
        add('SRC-DATA-student-profiles', title='Synthetic student profiles (no real student records)', kind='generated',
            locator='data/student_profiles.json', licence='ours (generated by team code)', access='generated',
            retrieved=gitdate('data/student_profiles.json'), retrieved_basis='profiles file last commit',
            sha256=sha_files([prof]), sha256_basis='SHA-256 of data/student_profiles.json',
            section_or_page='every profile; personas from the problem statement and survey gaps')
        S['SRC-DATA-student-profiles'].update(used_for={'student profiles'}, graphs={'profiles'},
                                             rows=len(json.load(open(prof, encoding='utf-8'))))

    rows = []
    for sid, s in sorted(S.items()):
        if s['keys'] and not s['sha256']:
            s['sha256'] = manifest_hash(s['keys'])
        if s['kind'] == 'external' and not s['section_or_page']:
            s['section_or_page'] = 'link only; no text in the seed' if s['licence'] == 'link_only' else 'pages and posts from this source used in the seed'
        if s['dates'] and not s['retrieved']:
            ds = sorted(set(s['dates'])); s['retrieved'] = ds[0] if len(ds) == 1 else f'{ds[0]}..{ds[-1]}'
        if not s['retrieved']:
            s['retrieved'] = gitdate('seed_data'); s['retrieved_basis'] = 'seed packaged date (no scrape record)'
        rows.append({**{c: s.get(c, '') for c in COLS if c not in ('used_for', 'graphs', 'rows_in_seed')},
                     'used_for': '; '.join(sorted(s['used_for'])), 'graphs': ' '.join(sorted(s['graphs'])),
                     'rows_in_seed': s['rows']})
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, COLS, lineterminator='\n'); w.writeheader(); w.writerows(rows)
    print(f'{len(rows)} sources -> {os.path.relpath(out, ROOT)}')
    for k, v in unsourced.items():
        print('UNSOURCED', v, k)
    return rows


if __name__ == '__main__':
    main()
