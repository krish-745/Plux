/**
 * Composed figures for the mock server, one per layout template (chain and compare sit in mockLessons.ts). The layouts
 * were produced by the server's own `layout()` (prototype/api/board/blocks.py), so they are what the Board really gets.
 */
import type { Script } from './mockLessons'

export const DNS_TREE = {
  data: {"component": "compose", "template": "tree", "blocks": [{"type": "node", "id": "ip", "label": "Your browser", "variant": "start", "side": null}, {"type": "node", "id": "rs", "label": "Resolver", "variant": "accent", "side": null}, {"type": "node", "id": "rt", "label": "Root server", "variant": "plain", "side": null}, {"type": "node", "id": "tld", "label": ".com server", "variant": "plain", "side": null}, {"type": "node", "id": "auth", "label": "Site's server", "variant": "end", "side": null}, {"type": "node", "id": "ca", "label": "Saved answer", "variant": "muted", "side": null}, {"type": "edge", "id": "e1", "from": "ip", "to": "rs", "variant": "arrow", "label": null}, {"type": "edge", "id": "e2", "from": "rs", "to": "rt", "variant": "arrow", "label": null}, {"type": "edge", "id": "e3", "from": "rs", "to": "tld", "variant": "arrow", "label": null}, {"type": "edge", "id": "e4", "from": "rs", "to": "ca", "variant": "dashed", "label": null}, {"type": "edge", "id": "e5", "from": "tld", "to": "auth", "variant": "arrow", "label": null}, {"type": "label", "id": "t", "text": "Who asks whom", "variant": "title", "near": null, "side": null}]},
  layout: {"w": 640, "h": 380, "template": "tree", "boxes": [{"id": "t", "type": "label", "x": 0, "y": 0.0, "w": 640, "h": 36, "lines": ["Who asks whom"]}, {"id": "rt", "type": "node", "x": 83.0, "y": 194.0, "w": 150.0, "h": 36, "lines": ["Root server"]}, {"id": "auth", "type": "node", "x": 245.0, "y": 270.0, "w": 150.0, "h": 36, "lines": ["Site's server"]}, {"id": "ca", "type": "node", "x": 407.0, "y": 194.0, "w": 150.0, "h": 36, "lines": ["Saved answer"]}, {"id": "tld", "type": "node", "x": 245.0, "y": 194.0, "w": 150.0, "h": 36, "lines": [".com server"]}, {"id": "rs", "type": "node", "x": 245.0, "y": 118.0, "w": 150.0, "h": 36, "lines": ["Resolver"]}, {"id": "ip", "type": "node", "x": 245.0, "y": 42.0, "w": 150.0, "h": 36, "lines": ["Your browser"]}], "links": [{"id": "e1", "from": "ip", "to": "rs", "variant": "arrow", "label": null}, {"id": "e2", "from": "rs", "to": "rt", "variant": "arrow", "label": null}, {"id": "e3", "from": "rs", "to": "tld", "variant": "arrow", "label": null}, {"id": "e4", "from": "rs", "to": "ca", "variant": "dashed", "label": null}, {"id": "e5", "from": "tld", "to": "auth", "variant": "arrow", "label": null}]}
}

export const DNS_RECORDS = {
  data: {"component": "compose", "template": "grid", "blocks": [{"type": "cell", "id": "c00", "row": 0, "col": 0, "text": "Record", "variant": "head"}, {"type": "cell", "id": "c01", "row": 0, "col": 1, "text": "Holds", "variant": "head"}, {"type": "cell", "id": "c02", "row": 0, "col": 2, "text": "Example", "variant": "head"}, {"type": "cell", "id": "c10", "row": 1, "col": 0, "text": "A", "variant": "key"}, {"type": "cell", "id": "c11", "row": 1, "col": 1, "text": "An IPv4 address", "variant": "body"}, {"type": "cell", "id": "c12", "row": 1, "col": 2, "text": "93.184.216.34", "variant": "body"}, {"type": "cell", "id": "c20", "row": 2, "col": 0, "text": "AAAA", "variant": "key"}, {"type": "cell", "id": "c21", "row": 2, "col": 1, "text": "An IPv6 address", "variant": "body"}, {"type": "cell", "id": "c22", "row": 2, "col": 2, "text": "2606:2800::1", "variant": "body"}, {"type": "cell", "id": "c30", "row": 3, "col": 0, "text": "MX", "variant": "key"}, {"type": "cell", "id": "c31", "row": 3, "col": 1, "text": "A mail server", "variant": "body"}, {"type": "cell", "id": "c32", "row": 3, "col": 2, "text": "mail.example.com", "variant": "body"}]},
  layout: {"w": 640, "h": 380, "template": "grid", "boxes": [{"id": "c00", "type": "cell", "x": 0.0, "y": 0.0, "w": 213.3, "h": 36, "lines": ["Record"]}, {"id": "c01", "type": "cell", "x": 213.3, "y": 0.0, "w": 213.3, "h": 36, "lines": ["Holds"]}, {"id": "c02", "type": "cell", "x": 426.7, "y": 0.0, "w": 213.3, "h": 36, "lines": ["Example"]}, {"id": "c10", "type": "cell", "x": 0.0, "y": 36.0, "w": 213.3, "h": 36, "lines": ["A"]}, {"id": "c11", "type": "cell", "x": 213.3, "y": 36.0, "w": 213.3, "h": 36, "lines": ["An IPv4 address"]}, {"id": "c12", "type": "cell", "x": 426.7, "y": 36.0, "w": 213.3, "h": 36, "lines": ["93.184.216.34"]}, {"id": "c20", "type": "cell", "x": 0.0, "y": 72.0, "w": 213.3, "h": 36, "lines": ["AAAA"]}, {"id": "c21", "type": "cell", "x": 213.3, "y": 72.0, "w": 213.3, "h": 36, "lines": ["An IPv6 address"]}, {"id": "c22", "type": "cell", "x": 426.7, "y": 72.0, "w": 213.3, "h": 36, "lines": ["2606:2800::1"]}, {"id": "c30", "type": "cell", "x": 0.0, "y": 108.0, "w": 213.3, "h": 36, "lines": ["MX"]}, {"id": "c31", "type": "cell", "x": 213.3, "y": 108.0, "w": 213.3, "h": 36, "lines": ["A mail server"]}, {"id": "c32", "type": "cell", "x": 426.7, "y": 108.0, "w": 213.3, "h": 36, "lines": ["mail.example.com"]}], "links": []}
}

export const DNS_SPEED = {
  data: {"component": "compose", "template": "axis", "blocks": [{"type": "axis", "id": "ax", "label": "Time in ms"}, {"type": "bar", "id": "b1", "label": "Walk", "value": 120, "tone": "warn"}, {"type": "bar", "id": "b2", "label": "Resolver", "value": 40, "tone": "neutral"}, {"type": "bar", "id": "b3", "label": "Cached", "value": 2, "tone": "good"}, {"type": "label", "id": "t", "text": "Why the saved answer wins", "variant": "title", "near": null, "side": null}]},
  layout: {"w": 640, "h": 380, "template": "axis", "boxes": [{"id": "t", "type": "label", "x": 0, "y": 0.0, "w": 640, "h": 36, "lines": ["Why the saved answer wins"]}, {"id": "ax", "type": "axis", "x": 0, "y": 344, "w": 640, "h": 36, "lines": ["Time in ms"]}, {"id": "b1", "type": "bar", "x": 0.0, "y": 304, "w": 213.3, "h": 36, "lines": ["Walk"], "bar": {"x": 42.7, "w": 128.0, "h": 226.0, "base": 304, "value": 120}}, {"id": "b2", "type": "bar", "x": 213.3, "y": 304, "w": 213.3, "h": 36, "lines": ["Resolver"], "bar": {"x": 256.0, "w": 128.0, "h": 75.3, "base": 304, "value": 40}}, {"id": "b3", "type": "bar", "x": 426.7, "y": 304, "w": 213.3, "h": 36, "lines": ["Cached"], "bar": {"x": 469.3, "w": 128.0, "h": 3.8, "base": 304, "value": 2}}], "links": []}
}

export const DNS_STEPS = {
  data: {"component": "compose", "template": "stack", "blocks": [{"type": "step", "id": "s1", "text": "Browser checks its own memory", "state": "done", "side": null}, {"type": "step", "id": "s2", "text": "Then asks the resolver", "state": "now", "side": null}, {"type": "step", "id": "s3", "text": "Resolver walks the servers", "state": "todo", "side": null}, {"type": "code_line", "id": "k1", "code": "dig example.com +short", "lang": "pseudo", "state": "plain"}, {"type": "callout", "id": "cl", "text": "Each hop only knows who to ask next, never the whole answer.", "title": "Why a walk", "tone": "key", "side": null}]},
  layout: {"w": 640, "h": 380, "template": "stack", "boxes": [{"id": "s1", "type": "step", "x": 0, "y": 0.0, "w": 640, "h": 36, "lines": ["Browser checks its own memory"]}, {"id": "s2", "type": "step", "x": 0, "y": 42.0, "w": 640, "h": 36, "lines": ["Then asks the resolver"]}, {"id": "s3", "type": "step", "x": 0, "y": 84.0, "w": 640, "h": 36, "lines": ["Resolver walks the servers"]}, {"id": "k1", "type": "code_line", "x": 0, "y": 126.0, "w": 640, "h": 36, "lines": ["dig example.com +short"]}, {"id": "cl", "type": "callout", "x": 0, "y": 168.0, "w": 640, "h": 36, "lines": ["Each hop only knows who to ask next, never the whole answer."]}], "links": []}
}

/** One-beat explain lessons that show each remaining template. */
export const PATTERN_SCRIPTS: Script[] = [
  {
    v: 1,
    skill_id: 'dns_tree',
    title: 'Who asks whom?',
    beats: [
      {
        name: 'why',
        commands: [
          { command: 'board_layout', template: 'single' },
          { command: 'board_draw', id: 'fig', slot: 'main', data: DNS_TREE.data, layout: DNS_TREE.layout },
          { command: 'board_say', text: 'The resolver asks each server only for the next name to try.' }
        ]
      },
      {
        name: 'build',
        commands: [
          { command: 'board_mark', target: 'fig.rs', style: 'circle' },
          { command: 'board_say', text: 'The <f ref="fig.rs">resolver</f> does the asking.' }
        ]
      },
      {
        name: 'rule',
        commands: [{ command: 'board_say', text: 'Each server only points to the next one.' }]
      }
    ]
  },
  {
    v: 1,
    skill_id: 'dns_records',
    title: 'What does a name hold?',
    beats: [
      {
        name: 'why',
        commands: [
          { command: 'board_layout', template: 'single' },
          { command: 'board_draw', id: 'fig', slot: 'main', data: DNS_RECORDS.data, layout: DNS_RECORDS.layout },
          { command: 'board_say', text: 'A name can hold an address, a mail server and more.' }
        ]
      },
      {
        name: 'build',
        commands: [
          { command: 'board_mark', target: 'fig.c10', style: 'circle' },
          { command: 'board_say', text: 'The <f ref="fig.c10">A record</f> holds the address.' }
        ]
      },
      {
        name: 'rule',
        commands: [{ command: 'board_say', text: 'Other records hold mail servers and more.' }]
      }
    ]
  },
  {
    v: 1,
    skill_id: 'dns_speed',
    title: 'How much does saving help?',
    beats: [
      {
        name: 'why',
        commands: [
          { command: 'board_layout', template: 'single' },
          { command: 'board_draw', id: 'fig', slot: 'main', data: DNS_SPEED.data, layout: DNS_SPEED.layout },
          { command: 'board_say', text: 'Walking the servers costs far more than a saved answer.' }
        ]
      },
      {
        name: 'build',
        commands: [
          { command: 'board_mark', target: 'fig.b3', style: 'circle' },
          { command: 'board_say', text: '<f ref="fig.b3">A saved answer</f> is almost free.' }
        ]
      },
      {
        name: 'rule',
        commands: [{ command: 'board_say', text: 'So the walk only happens once.' }]
      }
    ]
  },
  {
    v: 1,
    skill_id: 'dns_steps',
    title: 'What happens when you type a name?',
    beats: [
      {
        name: 'why',
        commands: [
          { command: 'board_layout', template: 'single' },
          { command: 'board_draw', id: 'fig', slot: 'main', data: DNS_STEPS.data, layout: DNS_STEPS.layout },
          { command: 'board_say', text: 'Your browser checks its memory first, then asks the resolver.' }
        ]
      },
      {
        name: 'build',
        commands: [
          { command: 'board_mark', target: 'fig.s2', style: 'circle' },
          { command: 'board_say', text: 'Now <f ref="fig.s2">the resolver</f> is asked.' }
        ]
      },
      {
        name: 'rule',
        commands: [{ command: 'board_say', text: 'It walks the servers if it must.' }]
      }
    ]
  }
]
