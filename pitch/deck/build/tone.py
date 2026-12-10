"""One ground that drifts across the deck instead of three eras that cut.

Every main slide gets its own palette, interpolated (in OKLab) between a few keyframes, so the colour changes over
two or three slides and never in one cut. The sky shader reads data-sky; the tokens read the inline custom properties.
PALETTE=<name> picks a candidate (for comparison renders); the default is the chosen one."""
import os

# sky: the shader's four stops (deep, low, mid, crest). ground: the slide's own colour. stock / stock_up: card stock.
# mute: neutral marks. crest / th: how bright and how sparse the toner light is.
def K(sky, ground, stock, stock_up, mute, crest=0.72, th=0.4):
    return dict(sky=sky, ground=ground, stock=stock, stock_up=stock_up, mute=mute, crest=crest, th=th)

BOARD = K(['#08130f', '#143128', '#2e6b55', '#aad9bd'], '#101c17', '#22302a', '#2a3832', '#7f9a8b')
BLACK = K(['#0a0c0b', '#111413', '#282d2a', '#e9ece4'], '#0c0e0d', '#1c201e', '#232826', '#747c77', 0.5, 0.5)

PALETTES = {
    # the chalkboard dims: green, then a deep green slate for the product, then night
    'slate': [(5, BOARD),
              (8, K(['#0a100e', '#16221d', '#34483f', '#c4d6cb'], '#121916', '#232c28', '#2b3530', '#7e8c85', 0.66, 0.44)),
              (23, K(['#0a100e', '#16221d', '#34483f', '#c4d6cb'], '#121916', '#232c28', '#2b3530', '#7e8c85', 0.66, 0.44)),
              (26, BLACK)],
    # neutral graphite in the middle
    'graphite': [(5, BOARD),
                 (8, K(['#0c0d0d', '#1b1d1c', '#3b3f3d', '#dcdcd4'], '#141615', '#242625', '#2c2e2d', '#83827d', 0.62, 0.45)),
                 (23, K(['#0c0d0d', '#1b1d1c', '#3b3f3d', '#dcdcd4'], '#141615', '#242625', '#2c2e2d', '#83827d', 0.62, 0.45)),
                 (26, BLACK)],
    # one board the whole way: the green only deepens
    'board': [(5, BOARD),
              (12, K(['#07110d', '#112920', '#275a48', '#9ccbb0'], '#0f1a15', '#202c27', '#27342e', '#7a9387', 0.68, 0.42)),
              (25, K(['#060d0a', '#0d1f18', '#1f4538', '#8fbca2'], '#0c1511', '#1c2722', '#232f29', '#738a7f', 0.6, 0.46)),
              (29, K(['#050a08', '#0a1612', '#183429', '#86ad96'], '#0a110e', '#19221e', '#202a25', '#6f8379', 0.55, 0.5))],
    # night ink: green into a deep blue-teal, then black
    'ink': [(5, BOARD),
            (8, K(['#081014', '#13212a', '#2c4a58', '#bdd3db'], '#111a1f', '#212b31', '#29343a', '#7f8d94', 0.66, 0.44)),
            (23, K(['#081014', '#13212a', '#2c4a58', '#bdd3db'], '#111a1f', '#212b31', '#29343a', '#7f8d94', 0.66, 0.44)),
            (26, BLACK)],
}
DEFAULT = 'slate'


def _lin(c): return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
def _gam(c): return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055

def _to_lab(h):
    r, g, b = (_lin(int(h[i:i + 2], 16) / 255) for i in (1, 3, 5))
    l = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    m = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    s = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s, 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)

def _to_hex(L, a, b):
    l, m, s = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3, (L - 0.1055613458 * a - 0.0638541728 * b) ** 3, (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    rgb = (4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
           -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s)
    return '#' + ''.join(f'{round(max(0, min(1, _gam(max(0, c)))) * 255):02x}' for c in rgb)

def _mix(h1, h2, t):
    a, b = _to_lab(h1), _to_lab(h2)
    return _to_hex(*(x + (y - x) * t for x, y in zip(a, b)))

def _ease(t): return t * t * (3 - 2 * t)

def at(n, name=None):
    """Palette for main slide n (1-based)."""
    kf = PALETTES[name or os.environ.get('PALETTE') or DEFAULT]
    if n <= kf[0][0]: return kf[0][1]
    for (n1, p1), (n2, p2) in zip(kf, kf[1:]):
        if n <= n2:
            t = _ease((n - n1) / (n2 - n1))
            out = {k: _mix(p1[k], p2[k], t) for k in ('ground', 'stock', 'stock_up', 'mute')}
            out['sky'] = [_mix(a, b, t) for a, b in zip(p1['sky'], p2['sky'])]
            out['crest'] = p1['crest'] + (p2['crest'] - p1['crest']) * t
            out['th'] = p1['th'] + (p2['th'] - p1['th']) * t
            return out
    return kf[-1][1]

def attrs(n, name=None):
    p = at(n, name)
    style = (f'--ground:{p["ground"]};--era-ground:{p["ground"]};--stock:{p["stock"]};--stock-up:{p["stock_up"]};'
             f'--mute:{p["mute"]};background:{p["sky"][0]}')
    return f'style="{style}" data-sky="{",".join(p["sky"])},{p["crest"]:.3f},{p["th"]:.3f}"'
