import sys, math
import numpy as np, moderngl
from scipy.ndimage import gaussian_filter, zoom
from scipy.interpolate import PchipInterpolator, CubicSpline
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path

HERE = Path(__file__).parent
W, H, FPS, DUR = 1280, 640, 24, 10.0
N = int(FPS * DUR)
CAM, FOC = 15.0, 972.
rng = np.random.default_rng(4)
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
unit = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)


class Mesh:
    def __init__(self): self.v, self.f, self.n = [], [], 0

    def grid(self, p, mat, uv=None, flip=False):
        a, b = p.shape[:2]
        du, dv = np.gradient(p, axis=0), np.gradient(p, axis=1)
        nrm = unit(np.cross(du, dv)) * (-1 if flip else 1)
        if uv is None:
            uv = np.stack(np.meshgrid(np.linspace(0, 1, a), np.linspace(0, 1, b), indexing="ij"), -1)
        self.v.append(np.concatenate([p, nrm, uv, np.full((a, b, 1), mat)], -1).reshape(-1, 9))
        i = np.arange((a - 1) * b).reshape(a - 1, b)[:, :-1].ravel() + self.n
        self.f.append(np.stack([i, i + 1, i + b, i + 1, i + b + 1, i + b], -1).reshape(-1, 3))
        self.n += a * b

    def tube(self, c, rw, rh=None, mat=0., seg=18, up=(0, 0, 1), vscale=1.):
        rh = rw if rh is None else rh
        c = np.asarray(c, float); t = unit(np.gradient(c, axis=0))
        side = unit(np.cross(np.array(up, float), t)); u = np.cross(t, side)
        a = np.linspace(0, 2 * np.pi, seg + 1)
        p = c[:, None] + side[:, None] * (np.asarray(rw)[:, None] * np.cos(a))[..., None] + u[:, None] * (np.asarray(rh)[:, None] * np.sin(a))[..., None]
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]) * vscale
        self.grid(p, mat, np.stack([np.repeat(s[:, None], seg + 1, 1), np.repeat(a[None] / 2 / np.pi, len(c), 0)], -1), True)

    def cone(self, pts, r, mat=1., seg=8, n=10):
        pts = np.asarray(pts, float)
        c = CubicSpline(np.linspace(0, 1, len(pts)), pts)(np.linspace(0, 1, n)) if len(pts) > 2 else np.linspace(*pts, n)
        self.tube(c, r * np.linspace(1, .03, n), mat=mat, seg=seg, up=(.13, .9, .4))

    def arrays(self): return np.concatenate(self.v).astype("f4"), np.concatenate(self.f).astype("i4")


def rot(axis, a):
    c, s = math.cos(a), math.sin(a)
    return np.array({"x": [[1, 0, 0], [0, c, -s], [0, s, c]], "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[axis])


def dragon(phase, amp, look, jaw, tailp):
    m = Mesh()
    flap = math.sin(phase)
    bob = -.10 * flap * amp
    k = np.array([2.95, 2.62, 2.2, 1.75, 1.3, .8, .2, -.5, -1.1, -1.9, -2.8, -3.8, -4.9, -6.0])
    z = np.array([.62 - .42 * look, .66 - .22 * look, .50 - .06 * look, .28, .12, .02, -.03, .0, .05, .06, .02, -.05, -.10, -.08])
    r = np.array([.155, .165, .19, .235, .33, .45, .46, .37, .29, .205, .14, .09, .05, .014])
    s = np.linspace(0, 13, 150); idx = np.arange(14)
    x, zz, rr = CubicSpline(idx, k)(s), CubicSpline(idx, z)(s), PchipInterpolator(idx, r)(s)
    fall = np.clip((s - 7) / 6, 0, 1) ** 1.3
    zz = zz + .42 * fall * np.sin(tailp - s * .62) + bob * np.exp(-((s - 6) / 3) ** 2)
    yy = .34 * fall * np.sin(tailp * .6 - s * .5)
    spine = np.stack([x, yy, zz], -1)
    m.tube(spine, rr * .88, rr * 1.06, 0., 28, vscale=1.)

    for q in np.linspace(4, 141, 46):
        i = int(q); t = unit(spine[i - 1] - spine[min(i + 1, 149)])
        size = (.10 + .20 * math.exp(-((s[i] - 3.2) / 2.2) ** 2) + .10 * math.exp(-((s[i] - 8.5) / 2.5) ** 2)) * (1 - .55 * s[i] / 13)
        base = spine[i] + [0, 0, rr[i] * 1.0]
        m.cone([base + t * .05, base + [-.05, 0, size * .6], base - t * size * .9 + [0, 0, size * 1.05]], size * .26, 1., 6, 6)
    tip = spine[-1]
    for a in (-1, 1): m.cone([spine[-9], spine[-5] + [-.05, a * .16, .02], tip + [-.25, a * .10, 0]], .05, 1., 6, 8)

    hd = rot("y", .12 + .62 * look); hp = spine[0] + np.array([-.04, 0, .02])
    to = lambda p: (np.asarray(p, float) @ hd.T) + hp
    u = np.linspace(0, 1, 34)
    prof = lambda v: PchipInterpolator(np.linspace(0, 1, len(v)), v)(u)
    m.tube(to(np.stack([u * 1.02, 0 * u, prof([.02, .07, .07, .035, .02, .005, -.02])], -1)), prof([.14, .19, .185, .125, .10, .095, .02]), prof([.15, .155, .145, .095, .075, .07, .02]), 0., 22, vscale=1.6)
    jr = rot("y", .10 + .62 * jaw)
    jt = lambda p: to((np.asarray(p, float) @ jr.T) + [.10, 0, -.09])
    m.tube(jt(np.stack([u * .84, 0 * u, prof([0, -.015, -.01, 0, .02])], -1)), prof([.13, .13, .09, .07, .015]), prof([.07, .06, .045, .04, .012]), 0., 16, vscale=1.6)
    m.tube(jt(np.stack([.1 + u * .62, 0 * u, prof([.06, .07, .07, .09])], -1)), prof([.05, .05, .035, .006]), prof([.02, .02, .015, .004]), 4., 8)
    for a in (-1, 1):
        for i, q in enumerate(np.linspace(.42, .96, 7)):
            w = np.interp(q, [.4, .7, 1], [.115, .088, .05])
            m.cone([to([q, a * w, -.035]), to([q + .015, a * w, -.035 - (.115 if i in (2, 5) else .07)])], .017, 2., 5, 4)
            m.cone([jt([q * .82, a * w * .72, .03]), jt([q * .82 + .01, a * w * .72, .03 + (.10 if i in (4,) else .06)])], .014, 2., 5, 4)
        m.cone([to([.10, a * .11, .12]), to([-.22, a * .20, .27]), to([-.62, a * .25, .30]), to([-.98, a * .20, .46])], .062, 1., 10, 18)
        m.cone([to([.04, a * .15, .04]), to([-.22, a * .28, .06]), to([-.52, a * .32, .10])], .042, 1., 8, 10)
        m.cone([to([.06, a * .14, -.05]), to([-.12, a * .25, -.10]), to([-.32, a * .28, -.12])], .034, 1., 8, 8)
        m.cone([to([.46, a * .10, .115]), to([.32, a * .155, .165]), to([.14, a * .18, .21])], .042, 1., 8, 8)
        m.cone([to([.90, a * .045, .05]), to([.84, a * .06, .11])], .03, 1., 6, 5)
        m.tube(to(np.stack([np.linspace(.33, .43, 8), np.full(8, a * .135), np.linspace(.085, .075, 8)], -1)), .028 * np.sin(np.linspace(.2, 2.9, 8)), mat=3., seg=8)

        hip = np.array([-.95, a * .22, -.10 + bob * .3])
        knee, ank, foot = hip + [-.35, a * .16, -.42], hip + [-1.05, a * .14, -.30], hip + [-1.42, a * .14, -.42]
        c = CubicSpline([0, 1, 2, 3], np.array([hip, knee, ank, foot]))(np.linspace(0, 3, 26))
        m.tube(c, np.interp(np.linspace(0, 3, 26), [0, .6, 1, 2, 3], [.20, .21, .13, .062, .055]), mat=0., seg=14)
        for d in (-1, 0, 1): m.cone([foot, foot + [-.18, d * .08, -.02], foot + [-.34, d * .11, -.12]], .035, 1., 6, 7)

        up = max(0., math.cos(phase)) * amp
        a1 = .16 + .62 * amp * flap
        a2 = -.06 + .80 * amp * math.sin(phase - .95)
        span = 1 - .20 * up
        root = np.array([.98, a * .30, .24 + bob])

        def wing(px, pu, sag=0.):
            px, pu = np.asarray(px, float), np.asarray(pu, float)
            inner, outer = np.minimum(pu, 2.0), np.maximum(pu - 2.0, 0)
            curl = a2 - .07 * outer
            yv = inner * math.cos(a1) + outer * np.cos(curl)
            zv = inner * math.sin(a1) + outer * np.sin(curl)
            return np.stack([root[0] + px - .10 * up * pu, root[1] + a * yv * span, root[2] + zv - sag], -1)
        E, WR = (-.62, 1.05), (.42, 2.15)
        tips = [(-.35, 5.75), (-2.05, 5.05), (-3.05, 3.85), (-3.25, 2.45)]
        bulge = [.42, .30, .16, .02]

        def finger(i, q):
            (tx, tu), b = tips[i], bulge[i]
            return WR[0] + (tx - WR[0]) * q + b * np.sin(np.pi * q), WR[1] + (tu - WR[1]) * q + b * .35 * np.sin(np.pi * q)
        q = np.linspace(0, 1, 26)
        arm = wing(*CubicSpline([0, 1, 2], np.array([[0, 0], E, WR]))(np.linspace(0, 2, 30)).T)
        m.tube(arm, np.interp(np.linspace(0, 2, 30), [0, .4, 1, 1.4, 2], [.20, .17, .10, .115, .075]), mat=0., seg=14)
        for i in range(4):
            m.tube(wing(*finger(i, q)), np.linspace(.062, .012, 26), mat=0., seg=8)
            m.cone([wing(*finger(i, np.array(.97))), wing(*finger(i, np.array(1.05)))], .022, 1., 5, 4)
        m.cone([wing(*WR), wing(WR[0] + .22, WR[1] + .10) + [0, 0, .06], wing(WR[0] + .36, WR[1] + .02) + [0, 0, -.05]], .055, 1., 8, 8)
        b = np.linspace(0, 1, 18)
        for i in range(3):
            (ax, au), (bx, bu) = finger(i, q), finger(i + 1, q)
            cut = 1 - .20 * np.sin(np.pi * b) ** .8
            g = np.zeros((26, 18, 2))
            for j in range(18):
                qq = q * cut[j]
                (ax, au), (bx, bu) = finger(i, qq), finger(i + 1, qq)
                g[:, j, 0], g[:, j, 1] = ax * (1 - b[j]) + bx * b[j], au * (1 - b[j]) + bu * b[j]
            m.grid(wing(g[..., 0], g[..., 1], .20 * np.sin(np.pi * b)[None] * np.sin(np.pi * q * .8)[:, None] * (.6 + .5 * flap * amp)), 5.)
        top = CubicSpline([0, 1, 2], np.array([[0, 0], E, WR]))(np.linspace(0, 2, 30))
        fx, fu = finger(3, np.linspace(0, 1, 30))
        g = np.zeros((30, 26, 2)); body = np.stack([np.linspace(0, -2.25, 30), np.zeros(30)], -1)
        edge_b = np.linspace(0, 1, 26)
        for j, bb in enumerate(edge_b):
            t0 = np.array([np.interp(bb, np.linspace(0, 1, 30), top[:, 0]), np.interp(bb, np.linspace(0, 1, 30), top[:, 1])])
            lo = np.array([-2.25, 0]) * (1 - bb) + np.array(tips[3]) * bb + np.array([.62, 0]) * math.sin(math.pi * bb)
            ql = np.linspace(0, 1, 30)[:, None]
            g[:, j] = t0 * (1 - ql) + lo * ql
            if bb > .6:
                w = ((bb - .6) / .4) ** 2
                g[:, j] = g[:, j] * (1 - w) + np.stack([fx, fu], -1) * w
        m.grid(wing(g[..., 0], g[..., 1], .16 * np.sin(np.pi * np.linspace(0, 1, 30))[:, None] * np.sin(np.pi * edge_b)[None]), 5.)
    v, f = m.arrays()
    return v, f, to([1.0, 0, -.12]), unit(to([1.6, 0, -.30]) - to([.6, 0, -.06]))


VS = """#version 330
in vec3 p; in vec3 n; in vec2 uv; in float mat;
uniform mat3 R; uniform vec3 T; uniform vec3 cam;
out vec3 wp; out vec3 wn; out vec2 t; out vec3 lp; flat out float mt;
void main(){ wp=R*p+T; wn=R*n; t=uv; lp=p; mt=mat; float d=cam.x-wp.z;
 gl_Position=vec4(wp.x*cam.y, wp.y*cam.z, (d-11.)*.06*d-0.*d, d); gl_Position.z=((d-2.)/40.*2.-1.)*d; }"""
FS = """#version 330
in vec3 wp; in vec3 wn; in vec2 t; in vec3 lp; flat in float mt;
uniform vec3 fpos; uniform float fpow; uniform vec3 gpos; uniform float gpow; uniform vec3 cam; out vec4 o;
float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float ns(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
void main(){
 vec3 V=normalize(vec3(0,0,cam.x)-wp); vec3 N=normalize(wn); if(dot(N,V)<0.) N=-N;
 int m=int(mt+.5); vec3 alb=vec3(.20,.195,.20); float spec=.5, trans=0.; float ao=1.;
 if(m==0){ vec2 g=vec2(t.x*17.,t.y*34.); g.x+=.5*mod(floor(g.y),2.); vec2 c=fract(g)-.5; float e=1.-smoothstep(.22,.55,length(c*vec2(1.,.9)));
   alb*=.50+.75*e; alb*=.75+.5*ns(lp.xz*5.+lp.y*3.); N=normalize(N+.45*(dFdx(e)*normalize(dFdx(wp))+dFdy(e)*normalize(dFdy(wp)))*-1.); float belly=smoothstep(.62,.75,t.y)*(1.-smoothstep(.75,.88,t.y)); alb=mix(alb,vec3(.30,.26,.23)*(.65+.35*step(.22,fract(t.x*9.))),belly*.8); }
 if(m==1){alb=vec3(.20,.18,.165);spec=.8;}
 if(m==2){alb=vec3(.75,.68,.55);}
 if(m==4){alb=vec3(.35,.07,.05);}
 if(m==5){ float v=ns(t*vec2(7.,16.)); float r=abs(sin(t.y*18.+v*2.5)); alb=mix(vec3(.17,.085,.075),vec3(.10,.055,.055),v)*(.75+.35*smoothstep(0.,.25,r)); trans=.75; spec=.18; }
 if(m==3){o=vec4(2.2,.95,.15,1.);return;}
 vec3 L=normalize(vec3(.45,.95,-.35)); vec3 K=normalize(vec3(-.35,.75,.62));
 float d=max(dot(N,L),0.)+trans*.55*max(dot(-N,L),0.); float k=max(dot(N,K),0.);
 float rim=pow(1.-max(dot(N,V),0.),2.6);
 vec3 c=alb*(vec3(.055,.06,.07)+d*vec3(1.05,1.12,1.25)*1.1+k*vec3(.62,.66,.75));
 c+=rim*vec3(.22,.25,.30)*(m==5?.35:1.)*(.35+.65*smoothstep(-.4,.8,N.y));
 c+=spec*pow(max(dot(N,normalize(K+V)),0.),30.)*vec3(.30,.33,.38);
 vec3 F=fpos-wp; float q=dot(F,F); F=normalize(F);
 c+=alb*fpow*vec3(5.,1.9,.45)*(max(dot(N,F),0.)+trans*.9*max(dot(-N,F),0.)+.05)/(.5+q*.5);
 c+=spec*fpow*vec3(3.,1.1,.25)*pow(max(dot(N,normalize(F+V)),0.),16.)/(1.+q*.6);
 vec3 G=gpos-wp; q=dot(G,G); G=normalize(G);
 c+=alb*gpow*vec3(4.2,1.35,.28)*(max(dot(N,G),0.)+trans*.8*max(dot(-N,G),0.))/(2.+q*.22);
 o=vec4(c,1.); }"""

ctx = moderngl.create_standalone_context()
prog = ctx.program(VS, FS)
ms = ctx.framebuffer([ctx.renderbuffer((W * 2, H * 2), 4, samples=4, dtype="f2")], ctx.depth_renderbuffer((W * 2, H * 2), samples=4))
out = ctx.framebuffer([ctx.texture((W * 2, H * 2), 4, dtype="f2")])


def draw(v, f, R, T, fpos, fpow, gpos, gpow):
    ms.use(); ms.clear(0, 0, 0, 0); ctx.enable(moderngl.DEPTH_TEST)
    vb, ib = ctx.buffer(v.tobytes()), ctx.buffer(f.tobytes())
    va = ctx.vertex_array(prog, [(vb, "3f 3f 2f 1f", "p", "n", "uv", "mat")], ib)
    prog["R"].write(R.T.astype("f4").tobytes()); prog["T"] = tuple(T); prog["cam"] = (CAM, 2 * FOC / W, 2 * FOC / H)
    prog["fpos"], prog["fpow"], prog["gpos"], prog["gpow"] = tuple(fpos), fpow, tuple(gpos), gpow
    va.render(); ctx.copy_framebuffer(out, ms)
    a = np.frombuffer(out.read(components=4, dtype="f2"), "f2").reshape(H * 2, W * 2, 4)[::-1].astype("f4")
    for b in (va, vb, ib): b.release()
    return a.reshape(H, 2, W, 2, 4).mean((1, 3))


def project(p):
    d = np.maximum(CAM - p[:, 2], .5)
    return W / 2 + p[:, 0] * FOC / d, H / 2 - p[:, 1] * FOC / d, FOC / d


KT = np.array([0, 1.4, 2.6, 3.6, 4.7, 5.8, 6.8, 7.8, 10])
KP = np.array([[15, 5.6, -22], [11.5, 4.2, -13], [8.4, 2.5, -5], [5.9, 1.55, -1.2], [2.7, 1.30, 0], [-.9, 1.55, .6], [-5.2, 2.7, 1.8], [-11.5, 5.3, 3.4], [-24, 11, 6]])
path = CubicSpline(KT, KP)


def pose(t):
    p, v, acc = path(t), path(t, 1), path(t, 2)
    d = unit(v * np.array([1, .75, 1]))
    yaw = math.atan2(-d[2], d[0]) ; pitch = math.asin(d[1])
    base = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)
    bank = np.clip(.10 + .10 * acc[2], -.5, .5) + .22
    R = rot("y", yaw) @ rot("z", pitch + .05) @ rot("x", bank) @ base
    return p, R, v


grid_w, grid_h = W // 2, H // 2
title_font = ImageFont.truetype(str(HERE / "title.ttf"), 176)
sub_font = ImageFont.truetype(str(HERE / "title.ttf"), 29)
def text_mask(txt, font, y, track=0):
    im = Image.new("L", (W, H)); d = ImageDraw.Draw(im)
    w = sum(font.getlength(c) + track for c in txt) - track; x = (W - w) / 2
    for c in txt: d.text((x, y), c, 255, font, anchor="ls"); x += font.getlength(c) + track
    return np.asarray(im, "f4") / 255
title = text_mask("AFK.LUA", title_font, 530, 6)
sub = text_mask("Interfaces and scripts for roleplay servers", sub_font, 586, 1)
ty, tx = np.nonzero(title > .6)

LUA = "local dragon=setmetatable({},{__index=fire})function dragon:fly(sky)while sky.dark do self.wings:beat()self:breathe(title)coroutine.yield()end end "
CW, CH = 7, 12
mono = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 12)
gl = Image.new("L", (W, H)); gd = ImageDraw.Draw(gl); src = LUA.replace(" ", ""); n = 0
for y in range(0, H, CH):
    for x in range(0, W, CW):
        gd.text((x + CW / 2, y + CH / 2), src[n % len(src)], 255, mono, anchor="mm"); n += 1
glyph = np.asarray(gl, "f4") / 255


def turb(p, t):
    x, y, z = p.T
    return np.stack([np.sin(y * 2.3 + t * 5) + .6 * np.sin(y * 5.1 - t * 7 + z * 3), np.sin(x * 2.1 - t * 4 + z) + .6 * np.sin(x * 4.7 + t * 8), np.cos(x * 1.9 + y * 2.2 + t * 3)], -1)


class Fire:
    def __init__(self): self.p, self.v, self.a, self.l, self.s = np.zeros((0, 3)), np.zeros((0, 3)), np.zeros(0), np.zeros(0), np.zeros(0)

    def add(self, p, v, l, s):
        self.p, self.v = np.concatenate([self.p, p]), np.concatenate([self.v, v])
        self.a, self.l, self.s = np.concatenate([self.a, np.zeros(len(p))]), np.concatenate([self.l, l]), np.concatenate([self.s, s])

    def step(self, dt, t):
        q = self.a / self.l
        self.v += (turb(self.p, t) * (4 + 17 * q[:, None]) + np.array([0, 1, 0]) * (1 + 7 * q[:, None]) - self.v * 1.3) * dt
        hit = (self.p[:, 1] < -2.45) & (self.v[:, 1] < 0)
        self.v[hit, 1] *= -.12; self.v[hit, 0] *= 1.25
        self.p += self.v * dt; self.a += dt
        k = self.a < self.l
        self.p, self.v, self.a, self.l, self.s = self.p[k], self.v[k], self.a[k], self.l[k], self.s[k]

    def render(self):
        acc = np.zeros((grid_h, grid_w), "f4")
        if len(self.p) == 0: return acc
        x, y, sc = project(self.p); q = self.a / self.l
        rad = self.s * (.35 + 1.5 * q) * sc / 2
        inten = (1 - q) ** 1.5 * np.minimum(1, q * 14 + .4)
        for lo, hi in ((0, 2.5), (2.5, 4.5), (4.5, 8), (8, 14), (14, 60)):
            k = (rad >= lo) & (rad < hi) & (x > 0) & (x < W - 1) & (y > 0) & (y < H - 1)
            if k.any():
                b = np.zeros_like(acc); np.add.at(b, ((y[k] / 2).astype(int).clip(0, grid_h - 1), (x[k] / 2).astype(int).clip(0, grid_w - 1)), inten[k] * self.s[k] ** 2 * sc[k] ** 2 * .05)
                acc += gaussian_filter(b, float(np.median(rad[k])) * .62 + .4)
        return acc


def ramp(i):
    i = np.clip(i, 0, None)
    return np.stack([1 - np.exp(-i * 3.4), 1 - np.exp(-i * i * 1.15), 1 - np.exp(-i ** 3 * .16)], -1)


def torn():
    r = np.random.default_rng(9); im = Image.new("L", (W * 2, H * 2)); pts = []
    def e(n, f):
        for i in range(n): pts.append(tuple(2 * c for c in f(i / n, 1 + r.random() * r.choice([2, 4, 7, 10]))))
    e(80, lambda t, d: (t * W, d)); e(40, lambda t, d: (W - d, t * H)); e(80, lambda t, d: (W - t * W, H - d)); e(40, lambda t, d: (d, H - t * H))
    ImageDraw.Draw(im).polygon(pts, 255)
    return np.asarray(im.resize((W, H), Image.LANCZOS))
alpha = torn()
yy, xx = np.mgrid[0:H, 0:W].astype("f4")
haze = np.exp(-(((xx - 700) / 560) ** 2 + ((yy - 210) / 230) ** 2))[..., None] * np.array([.020, .022, .027])
ash = rng.random((70, 4))


def simulate(want):
    fire, heat = Fire(), np.zeros(W)
    for n in range(N):
        t = n / FPS
        breath = float(ss(3.0, 3.35, t) * (1 - ss(5.35, 5.75, t)))
        look = float(ss(2.3, 3.2, t) * (1 - ss(5.5, 6.3, t)))
        amp = float(.95 - .55 * ss(2.8, 3.4, t) * (1 - ss(5.4, 6.0, t)))
        phase = 2 * math.pi * (t * .95 + .1)
        p, R, v = pose(t)
        vs, fs, mouth, mdir = dragon(phase, amp, look, max(breath, .12 * look), t * 3.2)
        S = .77
        mw, dw = R @ (mouth * S) + p, unit(R @ mdir)
        aim = unit(dw * .55 + unit(np.array([mw[0] - 2.6, -2.2, 0]) - mw) * .75)
        for k in range(4):
            dt = 1 / FPS / 4; tt = t + k * dt
            if breath > .02:
                gust = .55 + .45 * math.sin(tt * 37) * math.sin(tt * 23 + 1) + .5 * rng.random()
                c = int(210 * breath * gust); jit = rng.normal(0, 1, (c, 3))
                f = rng.random((c, 1))
                fire.add(mw + v * dt * (k - 3) + aim * f * .22 + jit * .035, aim * (rng.uniform(6, 11.5, (c, 1)) * (.8 + .3 * gust)) + v * .55 + jit * .70 + rng.normal(0, .55, 3), rng.uniform(.35, 1.2, c) ** 1.2, rng.uniform(.05, .19, c))
            h = heat[tx]
            c = int(60 * heat.mean() * 4)
            if c:
                i = rng.integers(0, len(tx), c * 3); i = i[rng.random(len(i)) < heat[tx[i]]][:c]
                sc = FOC / CAM
                pos = np.stack([(tx[i] - W / 2) / sc, (H / 2 - ty[i]) / sc, np.zeros(len(i))], -1)
                fire.add(pos, rng.normal(0, .25, (len(i), 3)) + [-.25, 1.1, 0], rng.uniform(.3, .85, len(i)), rng.uniform(.05, .12, len(i)))
            fire.step(dt, tt)
            x, y, _ = project(fire.p); k2 = (y > 390) & (y < 550) & (x > 0) & (x < W - 1) & (fire.s > .121)
            hist = np.bincount(x[k2].astype(int), minlength=W)[:W]
            heat = np.clip(heat + gaussian_filter(hist.astype(float), 14) * dt * 5.0, 0, 1) * math.exp(-dt * (.22 + 1.5 * ss(6.3, 8.2, t)))
        if want is not None and n not in want: continue
        flick = .85 + .15 * math.sin(t * 41) * math.sin(t * 23)
        tsum = heat.mean(); cxh = (heat * np.arange(W)).sum() / (heat.sum() + 1e-6)
        img = draw(vs, fs, R * S, p, mw + aim * .8, breath * 2.0 * flick, [(cxh - W / 2) / FOC * CAM, -1.9, .8], float(tsum * 4 * flick))
        fog = float(np.exp(min(0, p[2]) * .045))
        a = np.clip(img[..., 3:], 0, 1) * ss(0, 1.1, t)
        rgb = haze * (1 + 0) + 0
        rgb = np.repeat(rgb[None] if rgb.ndim == 2 else rgb, 1, 0).copy()
        for ax, ay, az, ap in ash:
            X = (ax * W * 1.2 - t / DUR * W * 1.2 * round(1 + az)) % (W * 1.2) - 40; Y = (ay * H + t / DUR * H * round(1 + ap)) % H
            xi, yi = int(X), int(Y)
            if 1 < xi < W - 3 and 1 < yi < H - 3: rgb[yi:yi + 2, xi:xi + 2] += .05 + .13 * az
        heat2 = np.clip(heat + .0, 0, 1)[None, :, None] * (.82 + .18 * np.sin(yy * .09 + xx * .05 - t * 9))[..., None]
        cold = np.array([.80, .755, .655]) * .78
        hot = np.array([1.5, .62, .12]) + np.clip(heat2 - .55, 0, 1) * np.array([1., 1.6, 1.1])
        tcol = cold * (1 - np.clip(heat2 * 1.6, 0, 1)) + hot * np.clip(heat2 * 1.6, 0, 1)
        rgb = rgb * (1 - title[..., None]) + tcol * title[..., None]
        sc_ = sub[..., None]; rgb = rgb * (1 - sc_) + np.array([.66, .56, .40]) * sc_
        g = glyph[..., None]
        body = img[..., :3] / np.maximum(a, 1e-3) * fog * (.50 + .95 * g)
        rgb = rgb * (1 - a) + body * a
        fi = zoom(fire.render(), 2, order=1)
        lick = np.sin(xx * .031 + 2.1 * np.sin(yy * .021 + t * 7) + t * 5) * np.sin(yy * .038 + 1.7 * np.sin(xx * .027 - t * 6) + t * 17)
        lick2 = np.sin(xx * .083 + 1.9 * np.sin(yy * .055 + t * 11)) * np.sin(yy * .071 + 2 * np.sin(xx * .06) + t * 25)
        fi = np.clip(fi * np.exp(.55 * lick + .42 * lick2) - .035, 0, None)
        fc = ramp(fi ** .85 * .40)
        rgb = rgb * (1 - np.clip(fi * .5, 0, .8))[..., None] + fc * (.80 + .42 * g) * 1.12
        lum = np.clip(rgb - .55, 0, 1.2); small = lum[::4, ::4]
        glow = np.stack([gaussian_filter(small[..., c], 5) * .55 + gaussian_filter(small[..., c], 20) * .75 for c in range(3)], -1)
        rgb = rgb + zoom(glow, (4, 4, 1), order=1)[:H, :W] * np.array([1, .72, .42])
        rgb = 1 - np.exp(-np.clip(rgb, 0, None) * 1.35)
        rgb = np.clip(rgb * 1.12, 0, 1) ** (1 / 1.25)
        rgb = np.clip(.040 + rgb * .97, 0, 1)
        yield n, Image.fromarray(np.dstack([(rgb * 255).astype("u1"), alpha]), "RGBA")


if __name__ == "__main__":
    if sys.argv[1] == "test":
        want = [int(x) for x in sys.argv[2].split(",")]
        fr = [f for _, f in simulate(set(want))]
        sheet = Image.new("RGB", (W * 2, H * ((len(fr) + 1) // 2)), "#0d1117")
        for i, f in enumerate(fr): sheet.paste(f, (i % 2 * W, i // 2 * H), f)
        sheet.resize((sheet.width * 3 // 4, sheet.height * 3 // 4)).save(HERE / "sheet.png")
    else:
        fr = [f for _, f in simulate(None)]
        (HERE / "f").mkdir(exist_ok=True)
        for i, f in enumerate(fr): f.save(HERE / "f" / f"{i:03}.png", compress_level=1)
