"""
Weaves the profile artwork: banner.svg and one motif-*.svg per project.
Everything sits on a thread grid, like jamdani cloth.

    python assets/weave.py mypic.png

Needs Pillow and numpy. The photo should have a transparent background.
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

OUT = Path(__file__).parent
CLOTH = "#201F54"
THREAD = {"w": "#F4F1FF", "m": "#F5B72E", "p": "#EC4E8A", "g": "#35B796", "i": "#3A398A"}

# Left half of each motif; the right half is mirrored.
MOTIFS = {
    "shelfsense": """
.......g
.....ggg
...ggg.g
..gg..gg
...ppppg
..pppppp
.ppwpppp
.ppppppw
.ppppwpp
.ppwpppp
..pppppw
..pppwpp
...ppppp
....pppp
.....ppp
.......p""",
    "opsagent": """
........
........
mmmmmmmm
mmwwwwww
mwmwwwww
mwwmwwww
mwwwmwww
mwwwwmww
mwwwwwmp
mwwwwmpp
mwwwmwwp
mwwmwwww
mwmwwwww
mmmmmmmm
........
........""",
    "jhunus-craft": """
.....mmm
....mm..
...mm...
...mm...
...mm...
.mmmmmmm
.mwmwmwm
.mmmmmmm
.mmmmmmp
.mmmmmpp
.mmmmppw
.mmmmmpp
.mmmmmmp
.mmmmmmm
.mwmwmwm
.mmmmmmm""",
    "fuel-ops": """
.......p
.......p
......pp
......pp
.....ppp
....pppp
....pppp
...ppppp
..pppppp
..pppppm
.pppppmm
.ppppmmm
.ppppmmw
..pppmmw
...ppppm
.....ppp""",
    "ai5k": """
.wwwwwww
.wwwwwww
.wwggggg
.wwwwwww
.wwwwwww
.wwggggg
.wwwwwww
.wwwwwww
.wwwwwwm
.wwwwwmm
.wwwwmmm
.wwwmmmp
.wwwwmmm
.wwwwwmm
.wwwwwwm
.wwwwwww""",
    "hb-imis": """
.......p
.......p
......mm
.....mmm
....mmmm
...mmmmm
..mmmmmm
.mmmmmmm
..wwwwww
..wggwww
..wggwww
..wwwwww
..wwwwgg
..wggwgg
..wggwgg
gggggggg""",
    "hush": """
.......m
......mm
.....mmm
....mmmm
....mmmm
...mmmmm
...mmmmm
...mmmmm
...mmmmm
..mmmmmm
..mmmmmm
.mmmmmmm
.wwwwwww
........
......pp
.......p""",
}
# One repeat of the border: a stepped diamond between two selvedge lines.
BORDER = """
mmmmmmmmmmmmmmmm
................
p......mm......p
.p....mwwm....p.
..p..mwppwm..p..
...pmwpggpwmp...
...pmwpggpwmp...
..p..mwppwm..p..
.p....mwwm....p.
p......mm......p
................
mmmmmmmmmmmmmmmm"""
BUTI = """
...i...
..iii..
.i.i.i.
iiiiiii
.i.i.i.
..iii..
...i..."""


def grid(art):
    return np.array([list(r) for r in art.strip().splitlines()])


def paths(cells, s):
    """Run-length encode each thread colour into a single path."""
    out = []
    for k, colour in THREAD.items():
        d = []
        for y, row in enumerate(cells == k):
            edges = np.flatnonzero(np.diff(np.r_[0, row.astype(int), 0]))
            d += [f"M{a*s} {y*s}h{(b-a)*s}v{s}h-{(b-a)*s}z" for a, b in zip(edges[::2], edges[1::2])]
        if d:
            out.append(f'<path fill="{colour}" d="{"".join(d)}"/>')
    return "".join(out)


def put(cells, art, y, x):
    h, w = art.shape
    view = cells[y:y + h, x:x + w]
    art = art[:view.shape[0], :view.shape[1]]
    view[art != "."] = art[art != "."]


def portrait(src, rows):
    im = Image.open(src).convert("RGBA")
    im = im.crop(im.getbbox())
    im = im.resize((round(im.width * rows / im.height), rows), Image.LANCZOS)
    alpha = np.asarray(im.split()[3]) / 255
    lum = ImageOps.grayscale(im.convert("RGB")).filter(ImageFilter.UnsharpMask(1.4, 170, 2))
    g = np.asarray(lum) / 255
    lo, hi = np.percentile(g[alpha > .5], [2, 97])
    g = np.clip((g - lo) / (hi - lo), 0, 1) ** 1.1 * alpha
    ink = np.full(g.shape, ".")
    e = g.copy()
    h, w = g.shape
    for y in range(h):                          # Floyd-Steinberg
        for x in range(w):
            on = e[y, x] >= .5
            if on:
                ink[y, x] = "w"
            err = e[y, x] - on
            for dy, dx, k in ((0, 1, 7), (1, -1, 3), (1, 0, 5), (1, 1, 1)):
                if y + dy < h and 0 <= x + dx < w:
                    e[y + dy, x + dx] += err * k / 16
    ink[(ink == ".") & (alpha > .5)] = "i"      # hair and shirt keep a silhouette
    return ink


def banner(src):
    s, W, H = 3, 400, 132
    c = np.full((H, W), ".")
    buti = grid(BUTI)
    for r, y in enumerate(range(18, H - 20, 15)):
        for x in range(6 + (r % 2) * 12, W - 6, 24):
            put(c, buti, y, x)
    face = portrait(src, 104)
    x0 = W - face.shape[1] - 14
    c[14:120, x0 - 8:W] = np.where(c[14:120, x0 - 8:W] == "i", ".", c[14:120, x0 - 8:W])
    put(c, face, 120 - 104, x0)

    font = ImageFont.truetype("georgiab.ttf", 50)
    for text, y in (("Jason", 15), ("Dhaki", 62)):
        im = Image.new("L", (W, H))
        ImageDraw.Draw(im).text((18, y), text, font=font, fill=255)
        on = np.asarray(im) > 120
        halo = np.asarray(im.filter(ImageFilter.MaxFilter(7))) > 120
        c[halo] = "."
        c[on] = "w"
    band = np.tile(grid(BORDER), (1, W // 16 + 1))[:, :W]
    c[:12], c[-12:] = band, band
    (OUT / "banner.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W*s} {H*s}" role="img" '
        f'aria-label="Jason Dhaki, woven in cloth beside a portrait" shape-rendering="crispEdges">'
        # Woven upward from the bottom once, then still.
        f'<style>@keyframes weave{{from{{clip-path:inset(100% 0 0 0)}}to{{clip-path:inset(0)}}}}'
        f'@media(prefers-reduced-motion:no-preference){{g{{animation:weave 2.4s steps({H//2})}}}}</style>'
        f'<rect width="100%" height="100%" fill="{CLOTH}"/><g>{paths(c, s)}</g></svg>', "utf-8")


def motif(name, art):
    half = grid(art)
    assert half.shape == (16, 8), (name, half.shape)
    n = 24
    c = np.full((n, n), ".")
    for i in range(1, n - 1, 2):                # running-stitch frame
        for y, x in ((1, i), (n - 2, n - 1 - i), (i, n - 2), (n - 1 - i, 1)):
            c[y, x] = "i"
    put(c, np.hstack([half, half[:, ::-1]]), 4, 4)
    (OUT / f"motif-{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {n*5} {n*5}" shape-rendering="crispEdges">'
        f'<rect width="100%" height="100%" fill="{CLOTH}"/>{paths(c, 5)}</svg>', "utf-8")


if __name__ == "__main__":
    banner(sys.argv[1])
    for item in MOTIFS.items():
        motif(*item)
