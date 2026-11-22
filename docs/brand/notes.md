# Plux brand assets: notes

Open `index.html` to see every asset on its surface. To rebuild, run `tools/trace_cap.py`, `tools/build.py`, `tools/checks.py` and `tools/index.py`, from inside `tools/`.

## The tassel: cause and fix

**Cause.** In `avatar_logotype_v4.svg` the cap is a 680 px bitmap, and the amber was painted onto it by a flat horizontal cut at source y = 170 (the amber pixels span x 568–598, y 170–278). The thread does not leave the cap at a flat line. It leaves along the brim's slanted lower edge, which is y = −0.757x + 601.3 (fitted on both sides of the thread, max residual 0.16 px). At the thread, that edge sits at y ≈ 159 on the right and y ≈ 168 on the left. So rows 159–169 of the thread stayed cream: a cream wedge about 10 px tall (5.5 px in the 1600 px file) on top of the amber. The amber also starts with a hard, unsmoothed horizontal edge. A pixel check finds 181 cream samples inside the tassel in the v4 render.

**Fix.** The cap is now vector. I traced it from `avatar_cap_raw.png` with a sub-pixel 0.5 iso-contour (contourpy). Straight runs became exact lines and curves were fitted with Schneider's method. Against the raw bitmap the mean error is 0.13 of 255 per pixel, and 153 of 462,400 pixels differ by more than 100, all single anti-aliasing pixels. The old trace had 2,031. The mascot is now three parts:
- **Body**: the cap and head, cut straight along the brim's lower edge, so it has no tassel in it.
- **Tassel**: one closed shape (thread and pill together) that runs 3 px up under the brim, following the thread's measured lean of 0.065 px per row. It is drawn first, in amber.
- **Eyes**, and the face window (knocked out).

Because the brim sits on top, the brim's own edge covers the join. That leaves no seam, no cream sliver and no hairline. Mono versions use the one-piece silhouette, which has no join at all. `tools/checks.py` samples every rendered mascot inside the visible tassel and finds 0 body-coloured pixels in all 21 renders (the v4 reference gives 181).

## Spacing rules

- **Unit e** = the mascot's eye height = 92 source px = **0.168 of the mascot's width** (549 px).
- **Horizontal gap**: from the brim tip to the opening brace is 2e = **0.335 of the mascot's width**. This is the same as the reference (v4 had 185.5 px, now 184). I kept it because the tassel and brim tip are thin, so the gap reads from the head (2.7e), and that already looks right.
- **Vertical alignment**: the wordmark's x-height band (262 px at size 480) is centred on the face window (y 337). That moves the baseline up 3.7 source px from v4. The braces then centre on the mascot's box within 0.34 % of its height. So the face lines up with the lowercase and the braces line up with the whole mascot.
- **Clear space**: 2e recommended (0.335 of the mascot's width) and 1e minimum, measured from the lockup box (cap top, p descender, brim tip, closing brace). The paper and mono files use 2e as the artboard edge.
- **Stacked**: the wordmark is 62.5 % of the horizontal size and centred on the head (x 340, where the straight sides sit at 125 and 555). The gap from chin to brace top is 1e.
- **Wordmark alone**: clear space is half the height of the "l" (180 px, about 2e).
- **Gradient**: marks stay out of the beige end. Contrast at each mark's lowest point:

  | File | Cream | Amber |
  | --- | --- | --- |
  | 01 | 8.4 | 4.2 |
  | 04 | 7.9 | 4.0 |
  | 09 | 9.6 | 4.8 |
  | 10 (chin) | 5.0 | |

- **Type**: only Allo, from static instances made with fontTools (`fonts/`). The wordmark is opsz 14, wght 760, ROND 75, tracking −52 units. All SVGs are outlines, with no `<text>` and no font-family. `index.html` uses Allo instances with no fallback.

## Assets

Each item gives the layout, then the colour, then the PNG size. SVGs are in `svg/` and PNGs in `png/`.

- **00_spacing_spec**: guides showing the 2e and 1e clear-space boxes, the face, x-height and baseline lines, and the 2e gap. PNG 3200×1220.
- **01_logotype_gradient**: the reference look, 1600×1000. The lockup is 1084 px wide and centred at 50 %/41 %. Cream with amber tassel and braces, and the face shows the gradient. PNG 3200×2000.
- **02_logotype_paper**: same geometry, with 2e clear space. Mascot #21180f, word #2a2016, amber tassel and braces. PNG 3200×1152. (Amber on paper is 2.0:1. It is fine as a logo accent but soft.)
- **03_logotype_mono_dark** and **03_logotype_mono_light**: one colour, one-piece silhouette, 2e clear space. Cream on #181410, and ink #21180f on paper. PNG 3200×1152 each.
- **04_stacked_gradient** and **04_stacked_paper**: stacked as above, on a 1200 px square. The gradient version is 560 px tall at y 33 % so the braces stay on the dark half; the paper version is 760 px tall and centred. PNG 2400×2400.
- **05_wordmark_dark** and **05_wordmark_paper**: "{plux}" alone with amber braces, with clear space of half the "l" height. PNG 2400×1238.
- **06_mascot** and **06_mascot_ink**: the mascot alone on a transparent background, with 0.5e padding in a square. Cream (or ink) with an amber tassel. PNG 1280×1280.
- **07_app_icon**: a paper tile (r 22.4 %) with an ink mascot and amber tassel. The mascot is 70 % of the tile wide and its box is centred at y 49 %. PNG at 1024×1024 and 180×180, rendered at exact size. **07_app_icon_fullbleed** is the same art without corners, for iOS, at 1024×1024.
- **08_favicon_16 / 32 / 48**: paper tile (r 18 %), mascot 92 % of the tile wide. The 16 px version is pixel-fitted: the eyes are 4 px apart on pixel centres, the face is filled ink and the eyes are paper. Also `favicon.ico` (16/32/48) and a scalable `08_favicon.svg`. PNG 16×16, 32×32 and 48×48.
- **09_readme_banner**: 1600×400 with the lockup 180 px tall and centred both ways. The gradient spans 1.5× the height so the braces don't land on beige (with the full span, amber would be 2.3:1). PNG 1600×400 and 3200×800.
- **10_social_avatar**: 512 px. The mascot is 62 % wide and centred at y 45 %, inside the 80 % circle so circle crops are safe. PNG 512×512 and 1024×1024.
- **11a_appbar_compact**: a 360×56 bar on #181410. The mascot is 32 px tall, 16 px from the left edge, followed by "plux" with no braces and a 1.5e gap. PNG 720×112 (2×) and 1080×168 (3×). It's worth having because at 20 px type the braces add 30 % width and read as noise; the mascot carries the identity.
- **11b_braced_mark**: "{mascot}". The braces are drawn at the mascot's height, 0.75e from the brim tips, and the mark is 80 % of the square. Cream, amber and #181410. PNG 1024×1024 and 512×512. It's worth having because it is a square mark that keeps the code idea when the word won't fit (stickers, avatars, loading).
- **11c_tile_lockup**: the app-icon tile next to the wordmark. The word box is 62 % of the tile height, and the gap is 15 % of the tile. PNG 3200×1452. It's worth having for store listings and doc headers, where the icon and name sit together and should look the same as on a phone.

## Still soft

- **16 px favicon**: the cap reads as a dark shape with two eyes, but the tassel is a faint 1 px amber column. A hand-drawn pixel version would be crisper.
- **Amber on paper**: 2.0:1. The palette has no darker amber. If light surfaces matter, add one (for example a #a8732f-like amber) and decide it as a team.
- **Trace detail**: at 4× zoom there are small curvature kinks where a straight run meets a curve, at the face's top notch and its flat bottom. These are invisible at normal sizes.

## Measured clear space per asset

This is the distance from the mark's nearest edge to the artboard (or tile) edge, measured on the rendered PNG. Fractions are of the mascot's width in that file. Mono files and the wordmark have the same geometry as 02, so their 252 px is the same 0.33.

| Asset | Clear space (px at PNG size) | Fraction of mascot width |
| --- | --- | --- |
| 01_logotype_gradient | 516 | 0.85 |
| 02_logotype_paper | 252 | 0.33 |
| 03_logotype_mono_dark | 252 | - |
| 03_logotype_mono_light | 252 | - |
| 04_stacked_gradient | 232 | 0.31 |
| 04_stacked_paper | 440 | 0.44 |
| 05_wordmark_dark | 271 | - |
| 05_wordmark_paper | 271 | - |
| 06_mascot | 92 | 0.08 |
| 06_mascot_ink | 92 | 0.08 |
| 07_app_icon | 153 | 0.21 |
| 07_app_icon_fullbleed | 153 | 0.21 |
| 08_favicon_16 | 1 | 0.07 |
| 08_favicon_32 | 1 | 0.03 |
| 08_favicon_48 | 2 | 0.05 |
| 09_readme_banner | 110 | 0.52 |
| 10_social_avatar | 97 | 0.31 |
| 11a_appbar_compact | 21 | 0.27 |
| 11b_braced_mark | 102 | 0.22 |
| 11c_tile_lockup | 242 | 0.36 |
| 00_spacing_spec | 51 | - |

## Changes from v4 and the earlier 07, stated plainly

- **Lockup**: the baseline is 3.7 source px higher, so the x-height centres on the face. The gap is 184 source px, where it was 185.5. The lockup is re-centred on the 1600 px artboard.
- **Banner**: the gradient spans 1.5× the banner's height, so the beige end does not show.
- **App icon and favicons**: the tassel is amber. The earlier 07 square was all ink.
- **16 px favicon**: this is a different drawing, with a filled ink face and paper eyes.
- **Amber on paper**: 2.0:1.
- **Checked by eye**: 05, 11b, 11c and 00 were checked at contact-sheet and index-page size. The 3200 px banner and the 1024 px avatar are the same SVGs rendered larger, and passed the pixel tassel check.

## Wordmark weight: is it 756 / 71?

**Method.** `tools/fitfont.py` rasterises p, l, u and x from a target and from Allo instances. It sizes the candidate from the "l" height, aligns each glyph by its box centre and scores the mean overlap (IoU). The grid is:
- opsz: 9, 12, 14, 16, 20 and 32
- wght: 700 to 800 in steps of 10, plus 756
- ROND: 50 to 100 in steps of 10, plus 71 and 75

Then a finer grid runs around the best result.

**Against the original logo** (`plux_logo.svg`, the true source): the best fit is **opsz 14 (9–14 give the same score), wght 756, ROND 71**.

| Setting | Mean overlap |
| --- | --- |
| 756 / 71 | **0.9961** |
| 757 / 71 | 0.9958 |
| 756 / 70 | 0.9959 |
| 756 / 72 | 0.9953 |
| 755 / 71 | 0.9940 |
| 760 / 75 (what this set uses) | 0.9873 |

At opsz 756 / 71, the overlap is 0.984 at opsz 16 and 0.897 at opsz 32. The fitted size is 480 px in the 680 frame, so the instance matches at 1:1. **So 756 / 71 is right.**

**Against v07** (as asked): v07 scores best at 760 / 75 (0.9997). That is circular, because `variations3/_work/gen.py` drew v07's letters from Allo at 760 / 75 (its `MATCH` setting). So v07 is a near miss of the original, not a source.

**Variant files** in `wordmark_756_71/`:
- `wordmark_756_71_gradient.svg`: outlined paths, amber braces, cream letters, walnut gradient, 1600×800. PNG at 3200×1600.
- `Allo-14-756-71.ttf`: the static instance.
- `compare_current_vs_756_71.png`: side by side with zooms of the p and x.
- `overlay_letters.png`: red shows only the current, blue only the variant.

The two differ by about one pixel at 3200 px wide. The 756 / 71 version is a hair lighter and its corners slightly tighter, and you can barely see it by eye even at the p and x. The rest of this brand set still uses 760 / 75. Switching it is a one-line change (`fonts/Allo-Wordmark-*`, used by `tools/brand.py`).
