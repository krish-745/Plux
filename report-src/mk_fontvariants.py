# Makes main-fv-<k>.tex: Allo kept; spacing, weight pairing, roundness and colour varied.
# Then: tectonic --outdir build/fv main-fv-<k>.tex
import re
src = open("main.tex", encoding="utf8").read()


def fam(reg, bold, extra=""):
    f = (r"[Path=fonts/,Extension=.ttf,UprightFont=%s,BoldFont=%s,ItalicFont=%s,ItalicFeatures={FakeSlant=0.2},"
         r"BoldItalicFont=%s,BoldItalicFeatures={FakeSlant=0.2}%s]{%s}") % (reg, bold, reg, bold, extra, reg)
    return "\\setmainfont" + f + "\n\\setsansfont" + f + "\n"


T, L, W = "Allo-Text-14-420-40", "Allo-Label-14-640-60", "Allo-Wordmark-14-760-75"
THEME = (r"\definecolor{ink}{HTML}{2A2016}\definecolor{amb}{HTML}{8A5A1C}\AtBeginDocument{\color{ink}}"
         r"\titleformat{\section}{\large\bfseries\color{amb}}{\thesection}{0.6em}{}"
         r"\titleformat{\subsection}{\normalsize\bfseries\color{amb}}{\thesubsection}{0.5em}{}")
V = {
    "A": ("Current: Text 420 + Label 640, default spacing", fam(T, L), ""),
    "B": ("Airy: +2% tracking, wider word space, looser lines", fam(T, L, ",LetterSpace=2,WordSpace=1.12"), r"\linespread{1.06}"),
    "C": ("Tight: -1% tracking, snug word space", fam(T, L, ",LetterSpace=-1,WordSpace=0.94"), ""),
    "D": ("Rounder bold: Wordmark 760 (roundness 75) for bold", fam(T, W), ""),
    "E": ("Rounder + airy: Wordmark bold, +1.5% tracking", fam(T, W, ",LetterSpace=1.5,WordSpace=1.08"), r"\linespread{1.04}"),
    "F": ("Heavier body: Label 640 regular, Wordmark 760 bold", fam(L, W), ""),
    "G": ("Themed: Allo + amber headings, ink body text", fam(T, L, ",LetterSpace=0.8"), THEME),
}
pat = re.compile(r"\\setmainfont\[.*?\n\\setsansfont\[.*?\n", re.S)
for k, (d, f, x) in V.items():
    s = pat.sub(lambda m: f, src, 1)
    s = s.replace(r"\usepackage{titlesec}", "\\usepackage{titlesec}\n" + x, 1)
    s = s.replace(r"\input{sections/9-fonts}", "")
    open("main-fv-%s.tex" % k, "w", encoding="utf8").write(s)
    print(k, d)
