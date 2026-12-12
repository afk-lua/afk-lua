import base64, math, random
from html import escape
from pathlib import Path

HERE = Path(__file__).parent
P, T = 15, 14
COLS, ROWS = 110, 68
W, H = COLS * P + 10, ROWS * P + 10
rnd = random.Random(7)

CODE = {
    "lua": "local moon=setmetatable({},{__index=night})function moon:rise()self.phase=self.phase%8+1;return self end;",
    "hill": "for(let y=0;y<peaks.length;y++){snow.fall(peaks[y]);}const wind=await north.blow();",
    "pine": "<ul><li><ul><li>pine</li></ul></li></ul>",
    "tree": "class Tree extends Node{grow(){this.leaves.push(new Leaf(this.branch));}}",
    "wood": "#!/bin/sh;set-e;make fence;",
    "grass": "while(sun.up()){grass.grow(1);rain?.water(grass);}if(wind>3)blades.forEach(b=>b.sway(wind));",
    "pond": "SELECT*FROM pond WHERE fish>0 ORDER BY depth;INSERT INTO pond(drop)VALUES('rain');COMMIT;",
    "path": "cd../meadow&&ls-la;pwd;",
    "cloud": "kind:Cloud;spec:{replicas:3,rain:false}",
    "git": "git commit -m;push origin main;git rebase;git stash pop;",
    "python": "def main():import self;yield None;print(tail);",
    "linux": "sudo ./run.sh|grep -v root&&cd ~/;chmod +x fish;",
    "php": "<?php echo $this->foreach($a as $b);array_push($trunk,$water);",
    "rust": "fn main(){let mut x=&self;match claw{Ok(c)=>c.snap(),_=>()}}",
    "go": "func main(){go dig(ch);defer close(ch);if err!=nil{return}}",
    "docker": "FROM sea:latest;RUN swim;COPY . /hold;EXPOSE 80;CMD[whale]",
    "swift": "let bird=Swift();bird.fly()",
    "css": ".a{color:red}",
}

SPRITES = {
    "git": """
L...L......
LL.LL......
LLLLL......
LKLKL.....L
LWNWL....LL
.LWL.....D.
LLLLL....L.
LLWLLL..LL.
LLWLLDL.D..
LLWLLLDL...
LDLLDLLL...
WDLWDLLLL..""",
    "python": """
....LLLLL.....
...LLKLKLL....
...LLLLLLL....
....LLGLL.....
.....LLLG.....
.....LLL......
...LLLLLLLL...
..LGGGGGGGGL..
.LLLLLLLLLLLL.
.LGGGGGGGGGGLL
LLLLLLLLLLLLLL""",
    "linux": """
...DDDD...
..DDDDDD..
..DKWWKD..
..DWGGWD..
..DWGGWD..
.DDWWWWDD.
DDDWWWWDDD
D.DWWWWD.D
..DWWWWD..
..DWWWWD..
...DDDD...
..GG..GG..""",
    "php": """
........LLLLLLL...
..LLLLL.LLLLLLLL..
.LLLLLDDLLLLLLLLL.
.LKLLLDDDLLLLLLLLL
.LLLLLDDDLLLLLLLL.
LLLLLLDDDLLLLLLLL.
LL.WLLLDLLLLLLLLL.
LL.WLLLLLLLLLLLLL.
LL...LLLLLLLLLLL..
LL...LLL....LLLL..
LL...LLL....LLLL..
.LL..DDD....DDDD..""",
    "rust": """
L.L..........L.L
LLL..........LLL
.LL..K....K..LL.
..L..L....L..L..
..LLLLLLLLLLLL..
...LLLLLLLLLL...
..LLLDDDDDDLLL..
.L.L.LLLLLL.L.L.
L.L..........L.L""",
    "go": """
.LL....LL.
LLLLLLLLLL
.LWWLLWWL.
.LWKLLWKL.
.LLLNNLLL.
.LLLWWLLL.
.LLLLLLLL.
TLLLLLLLLT
.LLLLLLLL.
.LLLLLLLL.
.DLLLLLLD.
..TT..TT..""",
    "docker": """
........C.C...........
....C.C.C.C.C......L.L
....C.C.C.C.C.....LLLL
..LLLLLLLLLLLLLL...LL.
.LLLLLLLLLLLLLLLLLLLL.
.LKLLLLLLLLLLLLLLLLL..
.LLLLLLLLLLLLLLLLLL...
..WWWWWWWWWWWWWWW.....""",
    "swift": """
L........
.LL...LL.
..LLLLLKG
...LLLL..
..LLLL...
.LL......""",
}
COLORS = {
    "git": dict(L="#e8743b", D="#b9501f", W="#f6e3c8", N="#5b2a1a"),
    "python": dict(L="#4f94cf", G="#f2cc4d"),
    "linux": dict(D="#222a38", W="#efe9dc", G="#f0ad3a"),
    "php": dict(L="#a3a1dc", D="#7f7cc0", W="#f5efe0"),
    "rust": dict(L="#d9573f", D="#b23f2c"),
    "go": dict(L="#62cbe0", W="#f7f5ee", N="#4a3426", T="#e6bd92", D="#42a9c0"),
    "docker": dict(L="#4ba3f0", C="#a9defa", W="#d9ecf7"),
    "swift": dict(L="#f58a4b", G="#f2cc4d"),
}


def rgb(c): return [int(c[i:i + 2], 16) for i in (1, 3, 5)]
def mix(a, b, t): return "#%02x%02x%02x" % tuple(round(x + (y - x) * t) for x, y in zip(rgb(a), rgb(b)))
def ink(c, soft=False):
    r, g, b = rgb(c)
    if soft: return mix(c, "#0c1f18", .30) if .3 * r + .59 * g + .11 * b > 95 else mix(c, "#f3ead2", .16)
    return mix(c, "#0a1012", .68) if .3 * r + .59 * g + .11 * b > 95 else mix(c, "#f3ead2", .42)


class Layer:
    def __init__(self, soft=False, outline=None, width=9):
        self.cells, self.soft, self.outline, self.width = {}, soft, outline, width

    def put(self, x, y, color, lang, char=None, text=None):
        self.cells[x, y] = [color, lang, char, text]

    def svg(self):
        feeds, tiles, glyphs = {}, {}, {}
        for (x, y), (color, lang, char, text) in sorted(self.cells.items(), key=lambda i: (i[0][1], i[0][0])):
            if char is None:
                src = CODE[lang].replace(" ", "")
                i = feeds.get(lang, 0)
                char, feeds[lang] = src[i % len(src)], i + 1
            px, py = round(5 + x * P), round(5 + y * P)
            tiles.setdefault(color, []).append((px, py))
            if char.strip():
                glyphs.setdefault(text or ink(color, self.soft), {}).setdefault(py, []).append((px, char))
        out = []
        if self.outline:
            d = "".join(f"M{5 + x * P} {5 + y * P}h{P}v{P}h-{P}z" for x, y in self.cells)
            out.append(f'<path d="{d}" fill="{self.outline}" stroke="{self.outline}" stroke-width="{self.width}" stroke-linejoin="round"/>')
        for color, at in tiles.items():
            d, cx, cy = "", 0, 0
            for i, (px, py) in enumerate(at):
                d += (f"M{px} {py}" if i == 0 else f"m{px - cx} {py - cy}") + f"h{T}v{T}h-{T}z"
                cx, cy = px, py
            out.append(f'<path fill="{color}" d="{d}"/>')
        for color, rows in glyphs.items():
            out.append(f'<g class="k" fill="{color}">' + "".join(
                f'<text y="{py + 11}" x="{" ".join(str(px + 7) for px, _ in r)}">{escape("".join(c for _, c in r))}</text>'
                for py, r in rows.items()) + "</g>")
        return "".join(out)


def sprite(name, x, y):
    layer, eyes = Layer(outline="#0e1a1c"), []
    rows = SPRITES[name].strip("\n").split("\n")
    for j, row in enumerate(rows):
        for i, c in enumerate(row):
            if c == ".": continue
            if c == "K":
                layer.put(x + i, y + j, "#10141c", name, " ")
                eyes.append((x + i, y + j))
                continue
            base = COLORS[name][c]
            shade = mix(base, "#1a1030", .16 * j / len(rows) + rnd.choice((0, 0, .05)))
            layer.put(x + i, y + j, shade, name)
    lid = COLORS[name].get("L", COLORS[name].get("D"))
    shine = "".join(f'<rect x="{5 + a * P + 3}" y="{5 + b * P + 3}" width="4" height="4" fill="#fff"/>' for a, b in eyes)
    lids = "".join(f'<rect x="{5 + a * P}" y="{5 + b * P}" width="{T}" height="{T}" fill="{lid}"/>' for a, b in eyes)
    delay = rnd.uniform(0, 6)
    return layer.svg() + shine + f'<g class="lid" style="animation-delay:-{delay:.1f}s">{lids}</g>'


def sign(layer, x, y, word):
    for i in range(len(word) + 2):
        c = word[i - 1] if 0 < i <= len(word) else " "
        layer.put(x + i, y, "#8a5f38", "wood", c, "#fff1cf")
    mid = x + (len(word) + 1) // 2
    for j in (1, 2): layer.put(mid, y + j, "#6b4728", "wood")


def ridge(x, base, amps): return base + sum(a * math.sin(x / f + p) for a, f, p in amps)


def pine(layer, cx, foot, size, tone):
    y = foot
    layer.put(cx, y, "#4a3526", "wood")
    for k in range(size):
        half = max(0, round((size - k) * .55) - (k % 2))
        for i in range(-half, half + 1):
            layer.put(cx + i, y - 1 - k, mix(tone, "#9fd08a", .10 * (i < 0) + rnd.random() * .07), "pine")
    layer.put(cx, y - 1 - size, mix(tone, "#9fd08a", .2), "pine")


def oak(layer, cx, foot):
    for j in range(8):
        for i in (0, 1, 2) if j else (-1, 0, 1, 2, 3):
            layer.put(cx + i, foot - j, mix("#6b4728", "#2c1a10", .25 * i / 2 if i > 0 else 0), "wood")
    for dx, dy, r in ((1, -14, 5.2), (-4, -11, 4.1), (6, -11, 4.2), (1, -9, 4.4)):
        for j in range(-7, 8):
            for i in range(-7, 8):
                if (i / 1.12) ** 2 + j * j <= r * r:
                    x, y = round(cx + dx + i), round(foot + dy + j)
                    light = max(0, min(1, (foot - 8 - y) / 12))
                    layer.put(x, y, mix("#2f6b35", "#86b94e", .75 * light + rnd.random() * .16), "tree")
    for i, j in ((-5, -11), (0, -16), (4, -12), (8, -10), (-1, -8), (3, -8)):
        layer.put(cx + i, foot + j, "#e0533f", "css", "o")


moon = Layer()
for j in range(-7, 8):
    for i in range(-7, 8):
        if i * i + j * j <= 45:
            crater = (i + 2) ** 2 + (j + 2) ** 2 <= 2 or (i - 3) ** 2 + (j - 1) ** 2 <= 3 or (i + 1) ** 2 + (j - 4) ** 2 <= 1
            moon.put(96 + i, 10 + j, mix("#f5e7bd", "#b99a63", .42 if crater else max(0, (i + j) / 30)), "lua")


def cloud(x, y, shape, tone):
    l = Layer()
    for j, row in enumerate(shape):
        for i, c in enumerate(row):
            if c != ".": l.put(x + i, y + j, mix(tone, "#e9b98c", .22 * j), "cloud")
    return l.svg()


far = Layer(True, "#46596b", 1)
for x in range(COLS):
    top = round(ridge(x, 26, ((4.2, 9.5, .6), (2.2, 4.1, 2), (.8, 1.7, 0))))
    for y in range(top, 36):
        snow = y - top < 2 and top < 25
        far.put(x, y, "#c3cfd6" if snow else mix("#4b6479", "#7c7f80", (y - 20) / 16 + rnd.random() * .06), "hill")
near = Layer(True, "#1d3f33", 1)
for x in range(COLS):
    top = round(ridge(x, 32, ((1.7, 13, 2.2), (.8, 5, .4))))
    for y in range(top, 40): near.put(x, y, mix("#3b7355", "#4d8a4e", rnd.random() * .5 + (y - 31) / 16), "grass")
for cx, foot, size in ((3, 37, 9), (9, 36, 7), (34, 36, 8), (40, 37, 10), (46, 36, 6), (60, 36, 7), (79, 36, 8), (85, 37, 11), (92, 36, 8), (107, 37, 10)):
    pine(near, cx, foot, size, "#1b4436")

ground = Layer(True)
for y in range(37, ROWS):
    t = (y - 37) / (ROWS - 37)
    mid = 63 + 9 * math.sin(t * 3.4 + .5) - 14 * t
    half = 1 + 4.2 * t
    for x in range(COLS):
        wave = math.sin(x / 7 + y / 3) * .09
        c = mix("#6fa648", "#2f6d35", min(1, max(0, t * .95 + wave + rnd.random() * .16)))
        pond = ((x - 89) / 21.5) ** 2 + ((y - 55) / 7.2) ** 2
        if pond < 1:
            ground.put(x, y, mix("#1d4f72", "#2b7390", max(0, min(1, .5 + .4 * math.sin(x / 3 + y * 1.7) + rnd.random() * .2))), "pond")
        elif pond < 1.17:
            ground.put(x, y, mix("#d3b47c", "#a98a56", rnd.random() * .6), "path")
        elif abs(x - mid) < half + rnd.random() * .5:
            ground.put(x, y, mix("#cda872", "#a27d4c", rnd.random() * .5 + t * .3), "path")
        else:
            ground.put(x, y, c, "grass", None if rnd.random() < .45 else " ")

fence = Layer(True, "#16281f")
for x in range(COLS):
    if 61 <= x <= 72: continue
    for y in (36, 37, 38, 39, 40) if x % 6 == 0 else (37, 39): fence.put(x, y, "#b98a58" if x % 6 == 0 else "#96693f", "wood")
tree = Layer(outline="#14261c")
oak(tree, 41, 46)
props = Layer(outline="#1b130c")
for x, y, word in ((7, 45, "php"), (54, 49, "go"), (91, 43, "linux"), (18, 57, "git"), (39, 57, "python"), (68, 59, "rust"), (100, 54, "docker")):
    sign(props, x, y, word)

water = Layer()
for x, y in ((74, 57), (75, 57), (104, 53), (103, 53), (84, 60), (85, 60)): water.put(x, y, "#5aa84f", "css")
water.put(75, 56, "#f3a6c0", "css", "*"); water.put(104, 52, "#f3a6c0", "css", "*")
ripples = "".join(f'<rect class="rip" style="animation-delay:-{rnd.uniform(0, 5):.1f}s" x="{5 + x * P}" y="{5 + y * P + 6}" width="{w * P}" height="3" fill="#bfe6ee"/>'
                  for x, y, w in ((73, 54, 3), (82, 51, 4), (101, 56, 4), (92, 59, 5), (79, 59, 3), (95, 50, 3), (76, 60, 2)))
surface = Layer()
for x in range(79, 100):
    if x % 5 != 3: surface.put(x, 57, mix("#4da3bd", "#8fd3df", rnd.random() * .6), "pond")

flowers = []
def flower(x, y, petal):
    l = Layer(outline="#14301f", width=12)
    for j in range(4): l.put(0, -j, "#4a9a40", "grass", " ")
    l.put(1, -1, "#62b34e", "grass", " "); l.put(-1, -2, "#62b34e", "grass", " ")
    for i in range(-2, 3):
        for j in range(-2, 3):
            if abs(i) == abs(j) == 2: continue
            core = abs(i) + abs(j) <= 1
            tone = mix("#f7d154", "#c98a2a", .4 * (j > 0)) if core else mix(petal, "#40204a", .06 * (j + 2))
            l.put(i, j - 6, tone, "css", " ")
    flowers.append((x, y, f'<g transform="translate({x * P + 5} {(y + 1) * P - 4}) scale(.58)">{l.svg()}</g>'))
for x, y, p in ((2, 61, "#f3a6c0"), (21, 64, "#f6f0df"), (43, 63, "#e0533f"), (48, 47, "#f6f0df"), (4, 46, "#e0533f"), (76, 45, "#f3a6c0"), (48, 63, "#b59be8"), (105, 46, "#f6f0df"), (88, 65, "#f2a24d"), (32, 48, "#b59be8"), (34, 47, "#f3a6c0"), (77, 47, "#f6f0df"), (49, 61, "#f2a24d"), (103, 47, "#b59be8"), (24, 63, "#f3a6c0"), (1, 48, "#f6f0df"), (21, 53, "#f2a24d"), (101, 65, "#f3a6c0")):
    flower(x, y, p)

blades = []
x = 0
while x < COLS:
    l, n = Layer(outline="#15331f", width=3), rnd.choice((3, 4, 5))
    for i in range(n):
        if x + i >= COLS: break
        h = rnd.choice((2, 3, 3, 4, 5, 6)) if i % 2 == 0 else rnd.choice((0, 0, 1, 2))
        for j in range(h):
            l.put(x + i, ROWS - 3 - j, mix("#1f5a2e", "#a8d95f", j / 6 + rnd.random() * .12), "grass")
    blades.append((x + n / 2, l.svg())); x += n
floor = Layer()
for x in range(COLS):
    for y in range(ROWS - 2, ROWS): floor.put(x, y, mix("#1d4a2b", "#163a24", rnd.random()), "grass")

stars = "".join(
    f'<text class="s" style="animation-delay:-{rnd.uniform(0, 5):.1f}s" x="{x}" y="{y}" font-size="{rnd.choice((13, 15, 20))}">{rnd.choice("*.;+·*")}</text>'
    for x, y in ((rnd.randint(30, W - 30), rnd.randint(24, 330)) for _ in range(95))
    if not (430 < x < 1230 and 60 < y < 270) and (x - 1452) ** 2 + (y - 162) ** 2 > 125 ** 2)
flies = "".join(
    f'<g class="f" style="animation-delay:-{rnd.uniform(0, 9):.1f}s;animation-duration:{rnd.uniform(7, 12):.1f}s"><circle cx="{x}" cy="{y}" r="11" fill="#ffe58a" opacity=".22"/><circle cx="{x}" cy="{y}" r="3.5" fill="#fff2b0"/></g>'
    for x, y in ((rnd.randint(60, W - 60), rnd.randint(560, 960)) for _ in range(18)))


def torn():
    pts = []
    def edge(n, f):
        for i in range(n):
            pts.append(f(i / n, rnd.choice((0, 2, 4, 7, 11)) * rnd.random() + 2))
    edge(90, lambda t, d: (t * W, d)); edge(56, lambda t, d: (W - d, t * H))
    edge(90, lambda t, d: (W - t * W, H - d)); edge(56, lambda t, d: (d, H - t * H))
    return " ".join(f"{a:.0f},{b:.0f}" for a, b in pts)


font = base64.b64encode((HERE / "cinzel.ttf").read_bytes()).decode()
sway = lambda items, cls: "".join(
    f'<g class="{cls}" style="transform-origin:{5 + a * P:.0f}px {b}px;animation-delay:-{rnd.uniform(0, 4):.1f}s">{s}</g>' for a, b, s in items)

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="AFK.LUA. A zoo drawn in code: a git cat, a Python snake, the Linux penguin, a PHP elephant, a Rust crab, a Go gopher and a Docker whale in a meadow under a Lua moon.">
<style>
@font-face{{font-family:C;src:url(data:font/ttf;base64,{font})}}
.k{{font:700 12px Consolas,Menlo,"DejaVu Sans Mono",monospace;text-anchor:middle}}
.s{{font-family:Consolas,Menlo,monospace;fill:#f4e9c8;animation:tw 4s ease-in-out infinite}}
.b{{animation:sw 4.5s ease-in-out infinite alternate}}
.w{{animation:sw 3.6s ease-in-out infinite alternate}}
.f{{animation:fl 9s ease-in-out infinite}}
.lid{{opacity:0;animation:bl 6s step-end infinite}}
.rip{{animation:rp 5s ease-in-out infinite}}
.c1{{animation:dr 46s ease-in-out infinite alternate}}
.c2{{animation:dr 64s ease-in-out infinite alternate-reverse}}
.bird{{animation:bd 7s ease-in-out infinite alternate}}
.whale{{animation:wh 5s ease-in-out infinite alternate}}
@keyframes tw{{50%{{opacity:.2}}}}
@keyframes sw{{from{{transform:skewX(-5deg)}}to{{transform:skewX(6deg)}}}}
@keyframes fl{{0%,100%{{opacity:0;transform:none}}25%{{opacity:1}}50%{{opacity:.35;transform:translate(26px,-30px)}}75%{{opacity:1}}}}
@keyframes bl{{0%,94%{{opacity:0}}95%{{opacity:1}}98%{{opacity:0}}}}
@keyframes rp{{0%,100%{{opacity:0;transform:translateX(-12px)}}50%{{opacity:.75;transform:translateX(12px)}}}}
@keyframes dr{{to{{transform:translateX(150px)}}}}
@keyframes bd{{to{{transform:translate(70px,-16px)}}}}
@keyframes wh{{to{{transform:translateY(6px)}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
<defs>
<linearGradient id="sky" x2="0" y2="1"><stop offset="0" stop-color="#0c1226"/><stop offset=".2" stop-color="#1d2c4c"/><stop offset=".36" stop-color="#5a5a78"/><stop offset=".48" stop-color="#e0a070"/></linearGradient>
<radialGradient id="glow"><stop offset=".35" stop-color="#f5e7bd" stop-opacity=".38"/><stop offset="1" stop-color="#f5e7bd" stop-opacity="0"/></radialGradient>
<clipPath id="torn"><polygon points="{torn()}"/></clipPath>
</defs>
<g clip-path="url(#torn)">
<rect width="{W}" height="{H}" fill="url(#sky)"/>
{stars}
<circle cx="1452" cy="162" r="210" fill="url(#glow)"/>
{moon.svg()}
<g class="c1">{cloud(5, 6, ["....XXXX.....", "..XXXXXXXX...", "XXXXXXXXXXXXX"], "#8b93ac")}</g>
<g class="c2">{cloud(74, 18, ["...XXXX....", "XXXXXXXXXXX"], "#9a94a6")}{cloud(34, 19, ["..XXX...", "XXXXXXXX"], "#9a94a6")}</g>
{far.svg()}
<rect y="{5 + 37 * P}" width="{W}" height="{H}" fill="#234f30"/>
{near.svg()}
{ground.svg()}
{fence.svg()}
{tree.svg()}
{props.svg()}
<g class="bird">{sprite("swift", 14, 13)}</g>
{sprite("php", 12, 36)}
{sprite("go", 53, 36)}
{sprite("linux", 81, 35)}
{water.svg()}
<g class="whale">{sprite("docker", 78, 50)}</g>
{surface.svg()}{ripples}
{sprite("git", 6, 50)}
{sprite("python", 25, 51)}
{sprite("rust", 52, 54)}
{sway([(a + .5, 5 + (b + 1) * P, s) for a, b, s in flowers], "w")}
{sway([(a, 5 + (ROWS - 2) * P, s) for a, s in blades], "b")}
{floor.svg()}
{flies}
<g text-anchor="middle" font-family="C,Cinzel,Georgia,serif" fill="#f6ecd2"><text x="830" y="185" font-size="158">AFK.LUA</text><text x="830" y="246" font-size="33" fill="#e7d3a6">Interfaces and scripts for roleplay servers</text></g>
</g>
</svg>
'''
(HERE.parent / "banner.svg").write_text(svg, encoding="utf-8", newline="\n")
print(len(svg) // 1024, "KB")
