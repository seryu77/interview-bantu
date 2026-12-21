"""Draf maskot v4: kucing gendut bantet, versi netral untuk cowok dan cewek.
Jalankan: python3 design/mascot-drafts/v4-kucing-netral/build.py
Hasil: index.html dan svg/*.svg. Semua karakter orisinal."""

import math
from pathlib import Path

INK = "#2a1a24"
PINK = "#e9b39a"
BEAN = "#c98272"


def _hex(c):
    c = c.lstrip("#")
    return [int(c[i:i + 2], 16) for i in (0, 2, 4)]


def mix(a, b, t):
    pa, pb = _hex(a), _hex(b)
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(pa, pb))


def light(c, t=0.35):
    return mix(c, "#ffffff", t)


def dark(c, t=0.18):
    return mix(c, INK, t)


class Defs:
    def __init__(self, p):
        self.p, self.items, self.n = p, [], 0

    def _id(self, k):
        self.n += 1
        return f"{self.p}{k}{self.n}"

    def rg(self, color, cx="38%", cy="30%", r="75%"):
        gid = self._id("g")
        self.items.append(f'<radialGradient id="{gid}" cx="{cx}" cy="{cy}" r="{r}"><stop offset="0" stop-color="{light(color, 0.45)}"/>'
                          f'<stop offset="0.55" stop-color="{color}"/><stop offset="1" stop-color="{dark(color, 0.22)}"/></radialGradient>')
        return f"url(#{gid})"

    def fur(self, color):
        """Gradien di koordinat kanvas, jadi kepala dan kelopak mata memakai warna yang persis sama."""
        gid = self._id("f")
        self.items.append(f'<radialGradient id="{gid}" gradientUnits="userSpaceOnUse" cx="120" cy="96" r="190">'
                          f'<stop offset="0" stop-color="{light(color, 0.42)}"/><stop offset="0.5" stop-color="{color}"/>'
                          f'<stop offset="1" stop-color="{dark(color, 0.25)}"/></radialGradient>')
        return f"url(#{gid})"

    def chrome(self):
        gid = self._id("c")
        self.items.append(f'<linearGradient id="{gid}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffffff"/>'
                          '<stop offset="0.35" stop-color="#b6bcc8"/><stop offset="0.6" stop-color="#f0f2f6"/><stop offset="1" stop-color="#6c7282"/></linearGradient>')
        return f"url(#{gid})"

    def iris(self, color):
        gid = self._id("i")
        self.items.append(f'<radialGradient id="{gid}" cx="50%" cy="80%" r="75%"><stop offset="0" stop-color="{light(color, 0.25)}"/>'
                          f'<stop offset="0.55" stop-color="{dark(color, 0.35)}"/><stop offset="1" stop-color="#140a10"/></radialGradient>')
        return f"url(#{gid})"

    def render(self):
        p = self.p
        return ("<defs>"
                f'<filter id="{p}blur" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="6"/></filter>'
                f'<filter id="{p}soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="2.4"/></filter>'
                f'<clipPath id="{p}head"><ellipse cx="150" cy="128" rx="102" ry="80"/></clipPath>'
                f'<clipPath id="{p}body"><path d="{BODY}"/></clipPath>'
                + "".join(self.items) + "</defs>")


BODY = "M56 248 C44 186 82 150 150 150 C218 150 256 186 244 248 C240 280 60 280 56 248 Z"


# ---------- rig ----------
def ground(d):
    return f'<ellipse cx="150" cy="284" rx="104" ry="11" fill="{INK}" opacity="0.16" filter="url(#{d.p}blur)"/>'


def tail(d, fur, stripes=None):
    out = f'<path d="M232 246 C296 244 298 168 266 156 C282 186 270 226 228 226 Z" fill="{fur}"/>'
    if stripes:
        out += f'<path d="M268 196 l14 -4 M266 214 l14 2 M256 230 l10 8" stroke="{stripes}" stroke-width="6" stroke-linecap="round"/>'
    return out


def body(d, fur, belly):
    return (f'<path d="{BODY}" fill="{fur}"/>'
            f'<ellipse cx="150" cy="230" rx="56" ry="40" fill="{belly}" opacity="0.95"/>'
            f'<ellipse cx="124" cy="206" rx="18" ry="10" fill="#fff" opacity="0.25" filter="url(#{d.p}soft)"/>')


def feet(d, fur, paw):
    out = ""
    for x in (100, 200):
        out += f'<ellipse cx="{x}" cy="272" rx="28" ry="13" fill="{fur}"/>'
    for x in (122, 178):
        out += (f'<ellipse cx="{x}" cy="262" rx="20" ry="14" fill="{paw}"/>'
                f'<path d="M{x - 6} 258 v7 M{x + 6} 258 v7" stroke="{dark(paw, 0.3)}" stroke-width="2" stroke-linecap="round" opacity="0.6"/>')
    return out


def ears(d, fur, inner=PINK, tips=None):
    left = "M60 100 C52 54 66 26 82 24 C100 30 120 52 128 70 Z"
    right = "M240 100 C248 54 234 26 218 24 C200 30 180 52 172 70 Z"
    li = "M74 88 C70 60 78 44 86 42 C98 48 108 60 112 70 Z"
    ri = "M226 88 C230 60 222 44 214 42 C202 48 192 60 188 70 Z"
    out = f'<path d="{left}" fill="{tips or fur}"/><path d="{right}" fill="{tips or fur}"/>'
    out += f'<path d="{li}" fill="{inner}" opacity="0.85"/><path d="{ri}" fill="{inner}" opacity="0.85"/>'
    return out


def head(d, fur):
    return (f'<ellipse cx="150" cy="206" rx="80" ry="12" fill="{INK}" opacity="0.18" filter="url(#{d.p}blur)"/>'
            f'<path d="M50 150 l-10 6 l12 4 l-8 8 l14 0" fill="{fur}"/>'
            f'<path d="M250 150 l10 6 l-12 4 l8 8 l-14 0" fill="{fur}"/>'
            f'<ellipse cx="150" cy="128" rx="102" ry="80" fill="{fur}"/>')


def eye(d, ex, ey, lid_fill, iris, rx=21, ry=23, lid=0.36, side=-1, rim=None):
    """side=-1 mata kiri (bulu mata ke kiri), side=1 mata kanan."""
    top = ey - ry - 8
    y_in = ey - ry * (1 - lid * 2) - 3 * side * -1
    y_out = ey - ry * (1 - lid * 2) + 3
    x_in = ex + (rx + 4) * -side
    x_out = ex + (rx + 4) * side
    ctrl = min(y_in, y_out) - ry * 0.2
    out = ""
    if rim:
        out += f'<ellipse cx="{ex}" cy="{ey + 1}" rx="{rx + 4}" ry="{ry + 4}" fill="{rim}"/>'
    out += (f'<ellipse cx="{ex}" cy="{ey}" rx="{rx}" ry="{ry}" fill="{iris}"/>'
            f'<path d="M{x_out} {top} L{x_in} {top} L{x_in} {y_in:.1f} Q{ex} {ctrl:.1f} {x_out} {y_out:.1f} Z" fill="{lid_fill}"/>'
            f'<path d="M{x_in + 2 * side:.1f} {y_in + 1:.1f} Q{ex} {ctrl + 1:.1f} {x_out} {y_out + 1:.1f}" stroke="{INK}" stroke-width="2.6" fill="none" stroke-linecap="round" opacity="0.8"/>'
            f'<ellipse cx="{ex - rx * 0.32 * side:.1f}" cy="{ey + ry * 0.1:.1f}" rx="4.4" ry="5.8" fill="#fff" opacity="0.95"/>'
            f'<circle cx="{ex + rx * 0.3 * side:.1f}" cy="{ey + ry * 0.5:.1f}" r="2.3" fill="#fff" opacity="0.75"/>')
    return out


def face(d, lid_fill, iris_color="#5a2a3c", mood="smug", lid=0.2, muzzle="#fff6ec", rim=None, eye_y=132, brow=INK):
    iris = d.iris(iris_color)
    out = (f'<ellipse cx="96" cy="164" rx="15" ry="8" fill="#e9967a" opacity="0.22" filter="url(#{d.p}soft)"/>'
           f'<ellipse cx="204" cy="164" rx="15" ry="8" fill="#e9967a" opacity="0.22" filter="url(#{d.p}soft)"/>'
           f'<path d="M92 {eye_y - 34} Q108 {eye_y - 42} 124 {eye_y - 36}" stroke="{brow}" stroke-width="7" fill="none" stroke-linecap="round" opacity="0.85"/>'
           f'<path d="M208 {eye_y - 34} Q192 {eye_y - 42} 176 {eye_y - 36}" stroke="{brow}" stroke-width="7" fill="none" stroke-linecap="round" opacity="0.85"/>'
           + eye(d, 110, eye_y, lid_fill, iris, lid=lid, side=-1, rim=rim)
           + eye(d, 190, eye_y, lid_fill, iris, lid=lid, side=1, rim=rim))
    if muzzle:
        out += (f'<ellipse cx="137" cy="168" rx="17" ry="13" fill="{muzzle}"/><ellipse cx="163" cy="168" rx="17" ry="13" fill="{muzzle}"/>')
    out += f'<path d="M143 152 Q150 148 157 152 Q154 160 150 161 Q146 160 143 152 Z" fill="#8a5446"/>'
    out += f'<ellipse cx="148" cy="152" rx="2.5" ry="1.4" fill="#fff" opacity="0.8"/>'
    if mood == "open":
        out += f'<path d="M142 166 Q150 182 158 166 Z" fill="#7a2a3a"/><ellipse cx="150" cy="173" rx="4.5" ry="2.4" fill="#ef7f92"/>'
    if mood == "grin":
        out += (f'<path d="M136 166 Q150 186 164 166 Z" fill="#6a2430"/>'
                f'<path d="M154 166 L158 174 L161 166 Z" fill="#fff"/>')
    out += f'<path d="M136 165 Q143 172 150 163 Q157 172 164 165" stroke="{INK}" stroke-width="3" fill="none" stroke-linecap="round"/>'
    out += (f'<path d="M118 166 L86 160 M118 172 L88 176 M182 166 L214 160 M182 172 L212 176" stroke="{INK}" stroke-width="1.8" '
            f'stroke-linecap="round" opacity="0.35"/>')
    return out


def paw_wave(d, fur, paw):
    return (f'<ellipse cx="226" cy="196" rx="20" ry="36" transform="rotate(-28 226 196)" fill="{fur}"/>'
            f'<circle cx="242" cy="160" r="21" fill="{paw}"/>'
            f'<ellipse cx="242" cy="166" rx="8" ry="6.5" fill="{BEAN}"/>'
            + "".join(f'<circle cx="{242 + dx}" cy="{152 + dy}" r="3.6" fill="{BEAN}"/>' for dx, dy in ((-9, 0), (0, -4), (9, 0)))
            + f'<path d="M264 132 q8 6 4 16 M272 122 q13 10 7 28" stroke="{INK}" stroke-width="3" fill="none" stroke-linecap="round" opacity="0.3"/>')


def paw_hold(d, fur, paw, x=150, y=222):
    """Dua kaki depan memeluk benda di depan perut."""
    return (f'<ellipse cx="{x - 34}" cy="{y + 4}" rx="15" ry="12" fill="{paw}"/>'
            f'<ellipse cx="{x + 34}" cy="{y + 4}" rx="15" ry="12" fill="{paw}"/>')


# ---------- aksesori ----------
def collar(d, color, bell=True):
    out = f'<path d="M80 196 Q150 226 220 196" stroke="{d.rg(color)}" stroke-width="11" fill="none" stroke-linecap="round"/>'
    if bell:
        ch = d.chrome()
        out += (f'<circle cx="150" cy="222" r="12" fill="{ch}"/>'
                f'<path d="M140 224 H160" stroke="#6c7282" stroke-width="2"/><circle cx="150" cy="229" r="2.4" fill="#4a4f5c"/>'
                f'<ellipse cx="146" cy="216" rx="4" ry="2.4" fill="#fff" opacity="0.9"/>')
    return out


def headset(d, color):
    g = d.rg(color)
    ch = d.chrome()
    return (f'<path d="M58 118 Q150 -8 242 118" stroke="{g}" stroke-width="11" fill="none" stroke-linecap="round"/>'
            f'<rect x="40" y="112" width="28" height="44" rx="14" fill="{g}"/><rect x="232" y="112" width="28" height="44" rx="14" fill="{g}"/>'
            f'<path d="M54 152 Q60 190 104 190" stroke="#2f2a3a" stroke-width="4" fill="none" stroke-linecap="round"/>'
            f'<circle cx="108" cy="190" r="7" fill="{ch}"/>')


def tie(d, color, y=204):
    g = d.rg(color, cy="20%")
    return f'<path d="M144 {y} H156 L153 {y + 10} H147 Z M147 {y + 10} H153 L160 {y + 44} L150 {y + 54} L140 {y + 44} Z" fill="{g}"/>'


def bowtie(d, color, y=208):
    g = d.rg(color)
    return (f'<path d="M150 {y} L124 {y - 12} Q118 {y} 124 {y + 12} Z M150 {y} L176 {y - 12} Q182 {y} 176 {y + 12} Z" fill="{g}"/>'
            f'<circle cx="150" cy="{y}" r="6" fill="{dark(color, 0.1)}"/>')


def glasses(d):
    ch = d.chrome()
    return (f'<circle cx="110" cy="134" r="30" fill="#ffffff" opacity="0.12"/><circle cx="190" cy="134" r="30" fill="#ffffff" opacity="0.12"/>'
            f'<circle cx="110" cy="134" r="30" fill="none" stroke="{ch}" stroke-width="6"/>'
            f'<circle cx="190" cy="134" r="30" fill="none" stroke="{ch}" stroke-width="6"/>'
            f'<path d="M140 130 Q150 122 160 130" stroke="{ch}" stroke-width="5" fill="none"/>')


def clipboard(d, x=150, y=196):
    ch = d.chrome()
    return (f'<g transform="rotate(-6 {x} {y + 36})"><rect x="{x - 30}" y="{y}" width="60" height="72" rx="7" fill="{d.rg("#9a6a44")}"/>'
            f'<rect x="{x - 24}" y="{y + 9}" width="48" height="56" rx="4" fill="#fff"/>'
            f'<rect x="{x - 11}" y="{y - 6}" width="22" height="12" rx="4" fill="{ch}"/>'
            f'<path d="M{x - 18} {y + 26} l5 5 l9 -9 M{x - 18} {y + 46} l5 5 l9 -9" stroke="#5a72ff" stroke-width="3.4" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="M{x + 2} {y + 28} H{x + 18} M{x + 2} {y + 48} H{x + 16}" stroke="#c9d1ff" stroke-width="3.4" stroke-linecap="round"/></g>')


def cv(d, x=150, y=194):
    return (f'<g transform="rotate(5 {x} {y + 36})"><rect x="{x - 30}" y="{y}" width="60" height="76" rx="6" fill="#fff"/>'
            f'<path d="M{x + 16} {y} H{x + 30} V{y + 14} Z" fill="#e7ebff"/>'
            f'<rect x="{x - 22}" y="{y + 10}" width="16" height="19" rx="3" fill="#cdea5c"/>'
            f'<rect x="{x - 2}" y="{y + 12}" width="22" height="5" rx="2.5" fill="#5a72ff"/><rect x="{x - 2}" y="{y + 22}" width="16" height="5" rx="2.5" fill="#c9d1ff"/>'
            f'<rect x="{x - 22}" y="{y + 40}" width="44" height="5" rx="2.5" fill="#c9d1ff"/><rect x="{x - 22}" y="{y + 52}" width="34" height="5" rx="2.5" fill="#c9d1ff"/></g>')


def mic(d, x=150, y=204):
    ch = d.chrome()
    return (f'<rect x="{x - 6}" y="{y}" width="12" height="52" rx="6" fill="#2f2a3a"/>'
            f'<circle cx="{x}" cy="{y - 8}" r="18" fill="{ch}"/>'
            f'<path d="M{x - 12} {y - 13} H{x + 12} M{x - 14} {y - 6} H{x + 14} M{x - 12} {y + 1} H{x + 12}" stroke="#7d8291" stroke-width="1.5" opacity="0.6"/>'
            f'<ellipse cx="{x - 6}" cy="{y - 17}" rx="5" ry="3" fill="#fff" opacity="0.9"/>')


def lanyard(d, color="#5a72ff"):
    return (f'<path d="M112 196 L142 236 M188 196 L158 236" stroke="{color}" stroke-width="5" stroke-linecap="round"/>'
            f'<rect x="124" y="232" width="52" height="38" rx="7" fill="#fff"/>'
            f'<rect x="124" y="232" width="52" height="11" rx="5" fill="#d4f25a"/>'
            f'<circle cx="138" cy="255" r="7" fill="#ffd9a8"/>'
            f'<rect x="149" y="250" width="20" height="4" rx="2" fill="#5a72ff"/><rect x="149" y="258" width="14" height="4" rx="2" fill="#c9d1ff"/>')


def sparkle(x, y, c="#ffd84a", s=1.0):
    return (f'<path d="M{x} {y - 9 * s} Q{x + 1.5 * s} {y - 1.5 * s} {x + 9 * s} {y} Q{x + 1.5 * s} {y + 1.5 * s} {x} {y + 9 * s} '
            f'Q{x - 1.5 * s} {y + 1.5 * s} {x - 9 * s} {y} Q{x - 1.5 * s} {y - 1.5 * s} {x} {y - 9 * s} Z" fill="{c}"/>')


def tabby(d, stripe):
    return (f'<g clip-path="url(#{d.p}head)" stroke="{stripe}" stroke-linecap="round" fill="none">'
            f'<path d="M150 50 V76 M128 54 L134 78 M172 54 L166 78" stroke-width="8"/>'
            f'<path d="M48 120 L72 124 M48 138 L70 138 M252 120 L228 124 M252 138 L230 138" stroke-width="6"/></g>')


def body_stripes(d, stripe):
    return (f'<g clip-path="url(#{d.p}body)" stroke="{stripe}" stroke-linecap="round" fill="none" stroke-width="8">'
            f'<path d="M60 206 Q72 210 80 222 M240 206 Q228 210 220 222 M62 236 Q74 238 84 248 M238 236 Q226 238 216 248"/></g>')


# ---------- karakter ----------
CATS = []


def cat(name, role, concept, why, traits, bg):
    def wrap(fn):
        CATS.append(dict(name=name, role=role, concept=concept, why=why, traits=traits, bg=bg, fn=fn))
        return fn
    return wrap


@cat("Oyen", "Si Kucing Oren",
     "Kucing oren gendut dengan garis-garis di dahi, kalung lime, dan lonceng krom. Melambai dengan bantalan kaki pink, senyum miring penuh percaya diri.",
     "Kucing oren sudah jadi meme yang dikenal hampir semua anak muda Indonesia. Gampang diingat, gampang viral, dan ekspresinya cocok untuk konten media sosial.",
     ["meme lokal", "percaya diri", "wajah utama"], "#fff0e0")
def oyen(d):
    f = d.fur("#f29a4a")
    s = "#d9732a"
    return (ground(d) + tail(d, f, s) + body(d, f, "#ffe9d2") + body_stripes(d, s) + feet(d, f, "#ffe9d2")
            + ears(d, f) + head(d, f) + tabby(d, s) + collar(d, "#cdea5c")
            + face(d, f, "#7a3a1a", mood="grin", brow="#b85a1e") + paw_wave(d, f, "#ffe9d2") + sparkle(40, 70, "#ffd84a", 0.8))


@cat("Mochi", "Si Pendengar",
     "Kucing putih krem super bulat dengan headset biru brand. Mulut sedikit terbuka seperti sedang menyimak.",
     "Paling dekat dengan peran interviewer yang mendengarkan. Warna netral membuat biru dan lime brand menonjol.",
     ["ramah", "pendengar", "brand color"], "#eef1ff")
def mochi(d):
    f = d.fur("#f6efe4")
    return (ground(d) + tail(d, f) + body(d, f, "#ffffff") + feet(d, f, "#ffffff")
            + ears(d, f) + head(d, f)
            + f'<ellipse cx="96" cy="84" rx="22" ry="16" fill="#f2c79a" opacity="0.75" clip-path="url(#{d.p}head)"/>'
            + headset(d, "#5a72ff") + face(d, f, "#4a3a6a", mood="open", brow="#a8917a")
            + paw_hold(d, f, "#ffffff") + sparkle(262, 80, "#cdea5c", 0.8))


@cat("Telon", "Si Belang Tiga",
     "Kucing belang tiga (putih, oren, hitam) dengan dasi coral, memeluk lembar CV di depan perut.",
     "Kucing belang tiga sangat umum di Indonesia. CV di tangan langsung menjelaskan bahwa ia siap melamar kerja.",
     ["siap kerja", "akrab", "fresh graduate"], "#fff5ec")
def telon(d):
    f = d.fur("#fbf3ea")
    patches = (f'<g clip-path="url(#{d.p}head)"><ellipse cx="78" cy="82" rx="44" ry="40" fill="{d.rg("#f0964a")}"/>'
               f'<ellipse cx="224" cy="74" rx="40" ry="34" fill="{d.rg("#3a3038")}"/></g>'
               f'<g clip-path="url(#{d.p}body)"><ellipse cx="232" cy="228" rx="34" ry="40" fill="{d.rg("#f0964a")}"/>'
               '</g>')
    return (ground(d) + tail(d, d.rg("#f0964a")) + body(d, f, "#ffffff") + patches + feet(d, f, "#ffffff")
            + ears(d, f, tips=None).replace(f'fill="{f}"', f'fill="{d.rg("#f0964a")}"', 1) + head(d, f)
            + patches.split("</g>")[0] + "</g>"
            + tie(d, "#ff7a5c") + face(d, f, "#3a5a2a", brow="#5a4038") + cv(d) + paw_hold(d, f, "#ffffff", y=236))


@cat("Tuxi", "Si Sudah Pakai Jas",
     "Kucing tuxedo hitam putih. Bulunya sudah seperti jas, tinggal ditambah dasi kupu-kupu coral. Mata kuning keemasan.",
     "Lelucon visual yang langsung kena: kucing yang lahir dengan jas formal, selalu siap interview.",
     ["formal", "jenaka", "elegan"], "#eceef6")
def tuxi(d):
    f = d.fur("#34303c")
    white = "#fbf8f3"
    blaze = (f'<g clip-path="url(#{d.p}head)"><path d="M150 96 C140 118 104 140 100 210 H200 C196 140 160 118 150 96 Z" fill="{white}"/></g>')
    chest = f'<g clip-path="url(#{d.p}body)"><path d="M150 150 C118 170 104 210 116 280 H184 C196 210 182 170 150 150 Z" fill="{white}"/></g>'
    return (ground(d) + tail(d, f) + f'<path d="{BODY}" fill="{f}"/>' + chest + feet(d, f, white)
            + ears(d, f) + head(d, f) + blaze
            + face(d, f, "#e0a526", rim="#f6e9c9", muzzle=white, brow="#8a8494")
            + bowtie(d, "#ff6b4a") + paw_wave(d, f, white))


@cat("Abu", "Si Penilai",
     "Kucing abu-abu bulat dengan kacamata krom dan papan catatan berisi centang. Ekspresi teliti tapi tetap manis.",
     "Cocok jadi sosok penilai di halaman laporan dan tips: terlihat pintar tanpa menakutkan.",
     ["teliti", "mentor", "halaman laporan"], "#eef0f4")
def abu(d):
    f = d.fur("#9aa3b5")
    return (ground(d) + tail(d, f) + body(d, f, "#e6e9f0") + feet(d, f, "#e6e9f0")
            + ears(d, f) + head(d, f) + face(d, f, "#c98a1a", mood="smug", lid=0.26, muzzle="#eef0f5", brow="#5d6577")
            + glasses(d) + clipboard(d) + paw_hold(d, f, "#e6e9f0", y=230))


@cat("Gembul", "Si Paling Bantet",
     "Kucing oren putih paling gendut, duduk seperti roti tawar, memegang mikrofon krom. Matanya mengantuk tapi senyumnya yakin.",
     "Versi paling bulat dan paling lucu. Bentuk roti tawar gampang dijadikan stiker dan boneka.",
     ["super bulat", "santai", "cocok jadi merchandise"], "#fff3e2")
def gembul(d):
    f = d.fur("#f5b06a")
    s = "#e08a3c"
    face_w = f'<g clip-path="url(#{d.p}head)"><ellipse cx="150" cy="176" rx="70" ry="44" fill="#fff8ef"/></g>'
    return (ground(d)
            + f'<path d="M40 250 C30 170 80 140 150 140 C220 140 270 170 260 250 C256 284 44 284 40 250 Z" fill="{f}"/>'
            + '<ellipse cx="150" cy="236" rx="66" ry="40" fill="#fff8ef"/>'
            + feet(d, f, "#fff8ef") + ears(d, f) + head(d, f) + face_w + tabby(d, s)
            + face(d, f, "#7a3a1a", mood="smug", lid=0.46, brow="#c0702c") + mic(d, 196, 210)
            + f'<ellipse cx="196" cy="236" rx="15" ry="12" fill="#fff8ef"/>'
            + f'<text x="232" y="66" font-family="system-ui,sans-serif" font-weight="800" font-size="18" fill="#9aa3b5">z</text>'
            + f'<text x="246" y="50" font-family="system-ui,sans-serif" font-weight="800" font-size="13" fill="#9aa3b5">z</text>')


@cat("Sima", "Si Pede",
     "Kucing siam krem dengan topeng cokelat di wajah, mata biru, dan kartu ID peserta interview di lanyard biru.",
     "Kartu ID langsung bercerita soal hari interview. Mata biru dan topeng cokelat membuatnya terlihat paling premium.",
     ["premium", "pede", "hari interview"], "#f4f0ff")
def sima(d):
    f = d.fur("#f1e4cf")
    pt = "#6a4a3a"
    mask = (f'<g clip-path="url(#{d.p}head)"><ellipse cx="150" cy="166" rx="62" ry="46" fill="{d.rg(pt)}" opacity="0.88"/></g>')
    return (ground(d) + tail(d, d.rg(pt)) + body(d, f, "#fbf6ec")
            + "".join(f'<ellipse cx="{x}" cy="272" rx="28" ry="13" fill="{d.rg(pt)}"/>' for x in (100, 200))
            + "".join(f'<ellipse cx="{x}" cy="262" rx="20" ry="14" fill="{d.rg(pt)}"/>' for x in (122, 178))
            + ears(d, f, tips=d.rg(pt)) + head(d, f) + mask
            + face(d, f, "#3e7be0", mood="smug", muzzle=None, brow="#5a3a2a")
            + lanyard(d))


@cat("Bantu", "Si Maskot Brand",
     "Kucing berwarna biru periwinkle khas brand dengan kalung lime dan lonceng krom. Jempol kaki terangkat dengan kilau kuning.",
     "Warna yang tidak ada di kucing sungguhan membuatnya jadi milik InterviewBantu saja. Paling mudah dipadukan dengan web.",
     ["brand color", "unik", "wajah utama"], "#e9ecff")
def bantu(d):
    f = d.fur("#9aa8ff")
    return (ground(d) + tail(d, f) + body(d, f, "#e9ecff") + feet(d, f, "#e9ecff")
            + ears(d, f) + head(d, f) + collar(d, "#cdea5c")
            + face(d, f, "#3a2a6a", mood="grin", muzzle="#f1f3ff", brow="#4a52a8")
            + paw_wave(d, f, "#e9ecff")
            + '<path d="M270 140 l12 -8 M274 158 l14 -2 M262 124 l4 -13" stroke="#ffd84a" stroke-width="4" stroke-linecap="round"/>'
            + sparkle(48, 76, "#cdea5c", 0.9))


RECOMMENDED = {"Oyen", "Tuxi", "Bantu"}


def render(c, i):
    d = Defs(f"k{i}")
    inner = c["fn"](d)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 300" role="img" aria-label="Maskot {c["name"]}">{d.render()}{inner}</svg>'


def main():
    here = Path(__file__).parent
    (here / "svg").mkdir(exist_ok=True)
    cards = []
    for i, c in enumerate(CATS, 1):
        markup = render(c, i)
        (here / "svg" / f"{i:02d}-{c['name'].lower()}.svg").write_text(markup, encoding="utf-8")
        badge = '<span class="rec">Rekomendasi</span>' if c["name"] in RECOMMENDED else ""
        tags = "".join(f"<li>{t}</li>" for t in c["traits"])
        cards.append(f"""
    <article class="card">
      <div class="art" style="background:radial-gradient(circle at 50% 42%, #ffffff 0%, {c['bg']} 72%)">{markup}</div>
      <div class="meta">
        <p class="num">#{i:02d} · {c['role']} {badge}</p>
        <h2>{c['name']}</h2>
        <p>{c['concept']}</p>
        <p class="why">{c['why']}</p>
        <ul>{tags}</ul>
      </div>
    </article>""")
    page = f"""<!doctype html>
<html lang="id">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Draf maskot kucing netral InterviewBantu</title>
<style>
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font-family:system-ui,-apple-system,"Segoe UI",sans-serif; background:#fbf8f3; color:#15132b; }}
  header {{ max-width:1200px; margin:0 auto; padding:40px 32px 8px; }}
  h1 {{ margin:0; font-size:40px; letter-spacing:-0.02em; }}
  header p {{ max-width:760px; color:#4d4a66; font-size:17px; line-height:1.6; }}
  .grid {{ max-width:1200px; margin:0 auto; padding:24px 32px 56px; display:grid; grid-template-columns:repeat(auto-fill,minmax(270px,1fr)); gap:22px; }}
  .card {{ background:#fff; border-radius:28px; overflow:hidden; box-shadow:0 1px 2px rgba(21,19,43,.06),0 14px 34px rgba(21,19,43,.08); }}
  .art {{ padding:14px 14px 0; }}
  .art svg {{ display:block; width:100%; height:auto; }}
  .meta {{ padding:14px 22px 22px; }}
  .num {{ margin:0; color:#6b6880; font-weight:700; font-size:13px; display:flex; gap:8px; align-items:center; flex-wrap:wrap; }}
  .rec {{ background:#d4f25a; color:#15132b; border-radius:99px; padding:2px 10px; font-size:12px; }}
  h2 {{ margin:4px 0 6px; font-size:28px; }}
  .meta p {{ margin:6px 0; line-height:1.5; }}
  .why {{ color:#4d4a66; font-size:15px; }}
  ul {{ list-style:none; margin:12px 0 0; padding:0; display:flex; flex-wrap:wrap; gap:6px; }}
  li {{ background:#fff1e3; color:#a3541d; font-weight:700; font-size:12px; border-radius:99px; padding:3px 10px; }}
</style>
</head>
<body>
<header>
  <h1>Draf maskot kucing, versi netral</h1>
  <p>{len(CATS)} kucing gendut bantet untuk cowok dan cewek: tanpa bulu mata lentik, rona pipi tipis, alis tebal, warna hangat, dan aksen krom kecil. Setiap kucing membawa satu tema interview. Pilih satu untuk dikembangkan jadi beberapa pose, ekspresi, dan animasi di web.</p>
</header>
<main class="grid">{''.join(cards)}
</main>
</body>
</html>
"""
    (here / "index.html").write_text(page, encoding="utf-8")
    print(f"{len(CATS)} kucing ditulis ke {here}")


if __name__ == "__main__":
    main()
