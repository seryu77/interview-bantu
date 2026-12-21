"""Draf maskot v2: gaya designer toy 3D (chibi, matte lembut, aksen krom).
Jalankan: python3 design/mascot-drafts/v2/build.py
Hasil: index.html dan svg/*.svg di folder ini. Semua karakter orisinal."""

from pathlib import Path

SKIN = "#f7dcc6"
SKIN_DARK = "#e9b896"


# ---------- warna ----------
def _hex(c):
    c = c.lstrip("#")
    return [int(c[i:i + 2], 16) for i in (0, 2, 4)]


def mix(a, b, t):
    pa, pb = _hex(a), _hex(b)
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(pa, pb))


def light(c, t=0.35):
    return mix(c, "#ffffff", t)


def dark(c, t=0.18):
    return mix(c, "#2a1a24", t)


class Defs:
    """Mengumpulkan gradien per karakter supaya id unik."""

    def __init__(self, prefix):
        self.p = prefix
        self.items = []
        self.n = 0

    def rg(self, color, cx="38%", cy="30%", r="75%"):
        self.n += 1
        gid = f"{self.p}g{self.n}"
        self.items.append(
            f'<radialGradient id="{gid}" cx="{cx}" cy="{cy}" r="{r}">'
            f'<stop offset="0" stop-color="{light(color, 0.45)}"/>'
            f'<stop offset="0.55" stop-color="{color}"/>'
            f'<stop offset="1" stop-color="{dark(color, 0.22)}"/></radialGradient>')
        return f"url(#{gid})"

    def chrome(self):
        self.n += 1
        gid = f"{self.p}c{self.n}"
        self.items.append(
            f'<linearGradient id="{gid}" x1="0" y1="0" x2="1" y2="1">'
            '<stop offset="0" stop-color="#ffffff"/><stop offset="0.35" stop-color="#b9bec9"/>'
            '<stop offset="0.6" stop-color="#eef0f4"/><stop offset="1" stop-color="#6f7584"/></linearGradient>')
        return f"url(#{gid})"

    def render(self):
        p = self.p
        base = (f'<filter id="{p}blur" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="6"/></filter>'
                f'<filter id="{p}soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="2.2"/></filter>'
                f'<radialGradient id="{p}iris" cx="50%" cy="78%" r="70%"><stop offset="0" stop-color="#7a3a50"/>'
                f'<stop offset="0.6" stop-color="#3a1626"/><stop offset="1" stop-color="#1c0a12"/></radialGradient>')
        return "<defs>" + base + "".join(self.items) + "</defs>"


# ---------- bagian tubuh ----------
def ground(d):
    return f'<ellipse cx="150" cy="384" rx="74" ry="11" fill="#2a1a24" opacity="0.16" filter="url(#{d.p}blur)"/>'


def legs_and_shoes(d, shoe):
    sk = d.rg(SKIN)
    sh = d.rg(shoe, cy="25%")
    return (f'<rect x="122" y="318" width="24" height="46" rx="11" fill="{sk}"/>'
            f'<rect x="154" y="318" width="24" height="46" rx="11" fill="{sk}"/>'
            f'<ellipse cx="132" cy="366" rx="25" ry="14" fill="{sh}"/>'
            f'<ellipse cx="168" cy="366" rx="25" ry="14" fill="{sh}"/>'
            f'<ellipse cx="126" cy="360" rx="8" ry="3" fill="#fff" opacity="0.45"/>'
            f'<ellipse cx="162" cy="360" rx="8" ry="3" fill="#fff" opacity="0.45"/>')


def body(d, color):
    g = d.rg(color, cx="40%", cy="35%")
    return (f'<path d="M150 226 C206 226 218 300 206 334 C198 354 102 354 94 334 C82 300 94 226 150 226 Z" fill="{g}"/>'
            f'<ellipse cx="128" cy="270" rx="16" ry="26" fill="#fff" opacity="0.18" filter="url(#{d.p}soft)"/>')


def arm_down_left(d, sleeve):
    g = d.rg(sleeve)
    sk = d.rg(SKIN)
    return (f'<ellipse cx="98" cy="272" rx="15" ry="32" transform="rotate(28 98 272)" fill="{g}"/>'
            f'<circle cx="82" cy="300" r="13" fill="{sk}"/>')


def arm_thumbs_up(d, sleeve, spark="#ffd84a"):
    g = d.rg(sleeve)
    sk = d.rg(SKIN)
    return (f'<ellipse cx="204" cy="262" rx="15" ry="30" transform="rotate(-34 204 262)" fill="{g}"/>'
            f'<rect x="207" y="222" width="30" height="28" rx="13" fill="{sk}"/>'
            f'<rect x="214" y="198" width="12" height="30" rx="6" fill="{sk}"/>'
            f'<path d="M212 232 H232 M212 240 H230" stroke="{SKIN_DARK}" stroke-width="2" stroke-linecap="round" opacity="0.7"/>'
            f'<path d="M244 196 l10 -8 M248 210 l13 -2 M238 186 l3 -12" stroke="{spark}" stroke-width="4" stroke-linecap="round"/>')


def arm_wave(d, sleeve):
    g = d.rg(sleeve)
    sk = d.rg(SKIN)
    return (f'<ellipse cx="210" cy="236" rx="14" ry="32" transform="rotate(-28 210 236)" fill="{g}"/>'
            f'<circle cx="226" cy="198" r="16" fill="{sk}"/>'
            f'<circle cx="216" cy="182" r="6" fill="{sk}"/><circle cx="227" cy="178" r="6" fill="{sk}"/>'
            f'<circle cx="238" cy="183" r="6" fill="{sk}"/>'
            f'<path d="M250 170 q8 6 4 16 M258 162 q12 10 6 26" stroke="#2a1a24" stroke-width="3" fill="none" stroke-linecap="round" opacity="0.35"/>')


def arm_hold(d, sleeve):
    """Tangan kanan di depan badan untuk memegang benda."""
    g = d.rg(sleeve)
    sk = d.rg(SKIN)
    return (f'<ellipse cx="196" cy="272" rx="15" ry="30" transform="rotate(40 196 272)" fill="{g}"/>'
            f'<circle cx="180" cy="294" r="13" fill="{sk}"/>')


def ears(d):
    sk = d.rg(SKIN)
    return (f'<ellipse cx="62" cy="172" rx="14" ry="18" fill="{sk}"/>'
            f'<ellipse cx="238" cy="172" rx="14" ry="18" fill="{sk}"/>')


def head(d, rx=94, ry=84, cy=152):
    sk = d.rg(SKIN, cx="42%", cy="35%")
    return (f'<ellipse cx="150" cy="238" rx="58" ry="10" fill="#2a1a24" opacity="0.18" filter="url(#{d.p}blur)"/>'
            f'<ellipse cx="150" cy="{cy}" rx="{rx}" ry="{ry}" fill="{sk}"/>')


def eye(d, ex, ey, rx=21, ry=23, lid=0.35, tilt=0, lash_side=-1):
    """Mata besar gelap setengah terpejam. tilt > 0 membuat kelopak turun ke arah luar (ekspresi santai)."""
    top = ey - ry - 6
    y_in = ey - ry * (1 - lid * 2) - tilt * lash_side
    y_out = ey - ry * (1 - lid * 2) + tilt * lash_side
    x_in, x_out = (ex + rx + 4, ex - rx - 4) if lash_side < 0 else (ex - rx - 4, ex + rx + 4)
    lid_path = (f'M{x_out} {top} L{x_in} {top} L{x_in} {y_in:.1f} '
                f'Q{ex} {min(y_in, y_out) - ry * 0.18:.1f} {x_out} {y_out:.1f} Z')
    lash_line = f'M{x_in - 2 * (-lash_side):.1f} {y_in + 1:.1f} Q{ex} {min(y_in, y_out) - ry * 0.18 + 1:.1f} {x_out} {y_out + 1:.1f}'
    lx = x_out
    lashes = (f'M{lx} {y_out:.1f} l{8 * lash_side} -4 M{lx + 5 * -lash_side} {y_out - 3:.1f} l{6 * lash_side} -7 '
              f'M{lx + 11 * -lash_side} {y_out - 5:.1f} l{3 * lash_side} -8')
    return (f'<ellipse cx="{ex}" cy="{ey}" rx="{rx}" ry="{ry}" fill="url(#{d.p}iris)"/>'
            f'<path d="{lid_path}" fill="{SKIN}"/>'
            f'<path d="{lash_line}" stroke="#2a1420" stroke-width="3.6" fill="none" stroke-linecap="round"/>'
            f'<path d="{lashes}" stroke="#2a1420" stroke-width="2.6" fill="none" stroke-linecap="round"/>'
            f'<ellipse cx="{ex + rx * 0.35 * lash_side:.1f}" cy="{ey + ry * 0.12:.1f}" rx="4.2" ry="5.5" fill="#fff" opacity="0.92"/>'
            f'<circle cx="{ex - rx * 0.25 * lash_side:.1f}" cy="{ey + ry * 0.5:.1f}" r="2.2" fill="#fff" opacity="0.7"/>')


def face(d, cy=166, spread=38, scale=1.0, mood="smug", lid=0.36):
    ex1, ex2 = 150 - spread, 150 + spread
    rx, ry = 21 * scale, 23 * scale
    parts = [
        f'<ellipse cx="{ex1 - 6}" cy="{cy + 30}" rx="20" ry="11" fill="#ff8fa3" opacity="0.5" filter="url(#{d.p}soft)"/>',
        f'<ellipse cx="{ex2 + 6}" cy="{cy + 30}" rx="20" ry="11" fill="#ff8fa3" opacity="0.5" filter="url(#{d.p}soft)"/>',
        eye(d, ex1, cy, rx, ry, lid, tilt=3, lash_side=-1),
        eye(d, ex2, cy, rx, ry, lid, tilt=3, lash_side=1),
        f'<ellipse cx="{ex1 + 10}" cy="{cy - ry - 16}" rx="6.5" ry="4" fill="#3a1626" transform="rotate(-12 {ex1 + 10} {cy - ry - 16})"/>',
        f'<ellipse cx="{ex2 - 10}" cy="{cy - ry - 16}" rx="6.5" ry="4" fill="#3a1626" transform="rotate(12 {ex2 - 10} {cy - ry - 16})"/>',
        f'<ellipse cx="150" cy="{cy + 22}" rx="5" ry="3.6" fill="{SKIN_DARK}" opacity="0.8"/>',
    ]
    my = cy + 36
    if mood == "smug":
        parts.append(f'<path d="M140 {my} Q151 {my + 7} 162 {my - 3}" stroke="#c4566b" stroke-width="3.2" fill="none" stroke-linecap="round"/>')
    elif mood == "open":
        parts.append(f'<path d="M140 {my - 2} Q150 {my + 14} 160 {my - 2} Z" fill="#7a2a3a"/>'
                     f'<ellipse cx="150" cy="{my + 5}" rx="5" ry="2.6" fill="#e57a8a"/>')
    else:  # calm
        parts.append(f'<path d="M142 {my} Q150 {my + 5} 158 {my}" stroke="#c4566b" stroke-width="3" fill="none" stroke-linecap="round"/>')
    return "".join(parts)


def hood(d, color, rx=112, ry=104, cy=154):
    """Tudung di belakang kepala + bingkai wajah. Wajah digambar di atasnya."""
    g = d.rg(color, cx="40%", cy="28%")
    return f'<ellipse cx="150" cy="{cy}" rx="{rx}" ry="{ry}" fill="{g}"/>'


def hood_rim(d, color, cy=166, rx=80, ry=70):
    return (f'<ellipse cx="150" cy="{cy}" rx="{rx}" ry="{ry}" fill="none" stroke="{light(color, 0.25)}" stroke-width="12"/>'
            f'<ellipse cx="150" cy="{cy}" rx="{rx + 6}" ry="{ry + 6}" fill="none" stroke="{dark(color, 0.1)}" stroke-width="2" opacity="0.4"/>')


def hood_face(d, cy=166, rx=80, ry=70):
    sk = d.rg(SKIN, cx="45%", cy="40%")
    return f'<ellipse cx="150" cy="{cy}" rx="{rx}" ry="{ry}" fill="{sk}"/>'


def mic(d, x, y):
    ch = d.chrome()
    return (f'<rect x="{x - 5}" y="{y}" width="10" height="40" rx="5" fill="#2f2a3a"/>'
            f'<circle cx="{x}" cy="{y - 6}" r="15" fill="{ch}"/>'
            f'<path d="M{x - 10} {y - 10} H{x + 10} M{x - 12} {y - 4} H{x + 12}" stroke="#7d8291" stroke-width="1.5" opacity="0.6"/>'
            f'<ellipse cx="{x - 5}" cy="{y - 13}" rx="4" ry="2.5" fill="#fff" opacity="0.9"/>')


def headset(d, color, cy=150):
    g = d.rg(color)
    ch = d.chrome()
    return (f'<path d="M58 {cy + 6} Q150 {cy - 150} 242 {cy + 6}" stroke="{g}" stroke-width="11" fill="none" stroke-linecap="round"/>'
            f'<rect x="44" y="{cy}" width="26" height="42" rx="13" fill="{g}"/>'
            f'<rect x="230" y="{cy}" width="26" height="42" rx="13" fill="{g}"/>'
            f'<path d="M58 {cy + 38} Q66 {cy + 76} 110 {cy + 76}" stroke="#2f2a3a" stroke-width="4" fill="none" stroke-linecap="round"/>'
            f'<circle cx="114" cy="{cy + 76}" r="7" fill="{ch}"/>')


def chrome_star(d, x, y, s=1.0):
    ch = d.chrome()
    pts = []
    import math
    for i in range(10):
        r = (16 if i % 2 == 0 else 8) * s
        a = -math.pi / 2 + i * math.pi / 5
        pts.append(f"{x + r * math.cos(a):.1f},{y + r * math.sin(a):.1f}")
    return f'<polygon points="{" ".join(pts)}" fill="{ch}" stroke="{ch}" stroke-width="5" stroke-linejoin="round"/>'


def sparkle(x, y, c="#ffd84a", s=1.0):
    return (f'<path d="M{x} {y - 9 * s} Q{x + 1.5 * s} {y - 1.5 * s} {x + 9 * s} {y} Q{x + 1.5 * s} {y + 1.5 * s} {x} {y + 9 * s} '
            f'Q{x - 1.5 * s} {y + 1.5 * s} {x - 9 * s} {y} Q{x - 1.5 * s} {y - 1.5 * s} {x} {y - 9 * s} Z" fill="{c}"/>')


# ---------- karakter ----------
CHARS = []


def character(name, role, concept, why, traits, bg):
    def wrap(fn):
        CHARS.append(dict(name=name, role=role, concept=concept, why=why, traits=traits, bg=bg, fn=fn))
        return fn
    return wrap


@character("Nara", "Si Paling Siap",
           "Anak berambut biru periwinkle dengan jepit mikrofon krom dan kerah kemeja lime. Jempol ke atas dengan senyum miring.",
           "Paling dekat dengan nuansa referensi, tapi warnanya mengikuti brand InterviewBantu (biru dan lime). Cocok sebagai wajah utama.",
           ["percaya diri", "brand color", "wajah utama"], "#e9ecff")
def nara(d):
    hair = "#9aa8ff"
    g = d.rg(hair, cx="40%", cy="25%")
    return (ground(d) + legs_and_shoes(d, "#9aa8ff") + body(d, "#d6f07a")
            + f'<path d="M108 230 Q150 262 192 230 L182 222 Q150 244 118 222 Z" fill="#fff"/>'
            + f'<path d="M120 226 L150 254 L135 228 Z M180 226 L150 254 L165 228 Z" fill="#eef7cf"/>'
            + arm_down_left(d, "#d6f07a")
            + f'<ellipse cx="150" cy="150" rx="104" ry="96" fill="{g}"/>'
            + f'<ellipse cx="66" cy="214" rx="26" ry="34" fill="{g}"/><ellipse cx="234" cy="214" rx="26" ry="34" fill="{g}"/>'
            + ears(d) + head(d)
            + f'<path d="M56 152 C52 78 108 54 150 56 C196 54 250 80 244 152 C234 118 208 98 182 96 C176 116 154 122 132 112 C112 122 82 128 56 152 Z" fill="{g}"/>'
            + f'<path d="M150 58 C146 76 150 92 164 98" stroke="{light(hair, 0.4)}" stroke-width="6" fill="none" stroke-linecap="round" opacity="0.8"/>'
            + f'<path d="M92 82 Q120 66 146 66" stroke="#fff" stroke-width="5" fill="none" stroke-linecap="round" opacity="0.45"/>'
            + face(d) + mic(d, 88, 106).replace('height="40"', 'height="0"')
            + sparkle(258, 120, "#d6f07a", 0.9) + arm_thumbs_up(d, "#d6f07a"))


@character("Beo", "Si Cerewet",
           "Anak bertudung burung beo: tudung ungu tua, bercak kuning di pipi tudung, paruh oranye di atas kepala. Memegang mikrofon krom.",
           "Membawa konsep burung beo dari draf pertama ke gaya figur koleksi. Cerita lokalnya kuat: burung Indonesia yang pandai bicara.",
           ["khas Indonesia", "lucu", "cocok untuk suara"], "#ecebff")
def beo(d):
    c = "#4b4380"
    return (ground(d) + legs_and_shoes(d, "#ff9a4a") + body(d, c)
            + f'<ellipse cx="150" cy="300" rx="34" ry="30" fill="{d.rg("#7b72c4")}"/>'
            + arm_down_left(d, c) + arm_hold(d, c) + mic(d, 186, 262)
            + hood(d, c)
            + f'<ellipse cx="54" cy="176" rx="16" ry="26" fill="{d.rg("#ffd24a")}"/><ellipse cx="246" cy="176" rx="16" ry="26" fill="{d.rg("#ffd24a")}"/>'
            + f'<path d="M134 54 Q140 30 152 46 Q160 26 168 50" fill="{d.rg(c)}"/>'
            + hood_face(d) + hood_rim(d, c)
            + f'<path d="M126 88 Q150 74 174 88 L150 116 Z" fill="{d.rg("#ff9a4a", cy="20%")}"/>'
            + f'<path d="M134 90 Q150 82 166 90" stroke="#fff" stroke-width="3" opacity="0.5" fill="none" stroke-linecap="round"/>'
            + face(d, cy=176, spread=34, scale=0.92, mood="open")
            + f'<g transform="translate(218 44)"><rect width="56" height="34" rx="17" fill="#fff"/>'
            + '<path d="M14 30 L8 44 L24 32 Z" fill="#fff"/>'
            + '<text x="28" y="23" text-anchor="middle" font-family="system-ui,sans-serif" font-weight="800" font-size="16" fill="#4b4380">Hi!</text></g>')


@character("Utan", "Si Sabar",
           "Anak bertudung orangutan berbulu jingga dengan headset biru. Melambai ramah.",
           "Satwa khas Indonesia yang hangat. Headset membuatnya terbaca sebagai pendengar dan pelatih.",
           ["hangat", "pendengar", "khas Indonesia"], "#fff0e3")
def utan(d):
    c = "#e07a3c"
    fur = "".join(f'<circle cx="{150 + 108 * __import__("math").cos(a / 10):.1f}" cy="{154 + 100 * __import__("math").sin(a / 10):.1f}" r="13" fill="{d.rg(c)}"/>'
                  for a in range(-31, 1, 3))
    return (ground(d) + legs_and_shoes(d, "#c9612a") + body(d, "#f0a46c")
            + arm_down_left(d, "#f0a46c")
            + hood(d, c) + fur
            + f'<circle cx="48" cy="170" r="20" fill="{d.rg("#f3c49b")}"/><circle cx="252" cy="170" r="20" fill="{d.rg("#f3c49b")}"/>'
            + hood_face(d) + hood_rim(d, c)
            + headset(d, "#5a72ff", cy=146)
            + face(d, cy=176, spread=34, scale=0.92, mood="smug", lid=0.3) + arm_wave(d, "#f0a46c"))


@character("Bubu", "Si Ramah",
           "Anak dengan topi berbentuk gelembung chat lime, lengkap dengan tiga titik mengetik. Melambai.",
           "Versi figur dari logo InterviewBantu. Paling mudah dikenali di ikon aplikasi dan stiker.",
           ["dekat dengan logo", "ceria", "mudah jadi ikon"], "#f3fbd9")
def bubu(d):
    lime = "#cdea5c"
    g = d.rg(lime, cx="40%", cy="25%")
    return (ground(d) + legs_and_shoes(d, "#7b8cff") + body(d, "#7b8cff")
            + arm_down_left(d, "#7b8cff")
            + ears(d) + head(d, cy=160)
            + f'<path d="M68 128 C60 60 110 34 150 34 C196 34 244 60 232 128 C224 112 196 100 150 100 C104 100 78 112 68 128 Z" fill="{g}"/>'
            + f'<path d="M196 92 L226 120 L206 90 Z" fill="{g}"/>'
            + "".join(f'<circle cx="{x}" cy="68" r="8" fill="{d.rg("#5a72ff")}"/>' for x in (122, 150, 178))
            + f'<path d="M98 56 Q124 42 150 42" stroke="#fff" stroke-width="6" opacity="0.5" fill="none" stroke-linecap="round"/>'
            + face(d, cy=172, mood="open", lid=0.3)
            + sparkle(252, 90, "#ff8fa3", 0.8) + sparkle(46, 110, "#ffd84a", 0.6) + arm_wave(d, "#7b8cff"))


@character("Raka", "Si Profesional",
           "Anak berambut cokelat dengan blazer navy kebesaran, dasi coral, dan lembar CV di tangan. Ekspresi santai dan yakin.",
           "Menggambarkan target utama: fresh graduate yang siap interview. Cocok untuk halaman laporan dan konten tips.",
           ["rapi", "yakin", "fresh graduate"], "#e7ecf7")
def raka(d):
    hair = "#6b4434"
    g = d.rg(hair, cx="40%", cy="22%")
    paper = (f'<g transform="rotate(-8 186 286)"><rect x="160" y="250" width="52" height="66" rx="6" fill="#fff"/>'
             f'<rect x="168" y="260" width="14" height="16" rx="3" fill="#cdea5c"/>'
             f'<rect x="186" y="262" width="18" height="4" rx="2" fill="#5a72ff"/><rect x="186" y="270" width="14" height="4" rx="2" fill="#c9d1ff"/>'
             f'<rect x="168" y="284" width="36" height="4" rx="2" fill="#c9d1ff"/><rect x="168" y="294" width="28" height="4" rx="2" fill="#c9d1ff"/></g>')
    return (ground(d) + legs_and_shoes(d, "#3b3f5c") + body(d, "#2f3d7a")
            + f'<path d="M122 230 L150 290 L178 230 Z" fill="#fff"/>'
            + f'<path d="M145 236 H155 L153 246 H147 Z M147 246 H153 L158 278 L150 288 L142 278 Z" fill="{d.rg("#ff7a5c")}"/>'
            + f'<path d="M118 230 L150 292 L112 262 Z M182 230 L150 292 L188 262 Z" fill="{d.rg("#26326a")}"/>'
            + arm_down_left(d, "#2f3d7a") + arm_hold(d, "#2f3d7a") + paper
            + ears(d) + head(d)
            + f'<path d="M58 144 C50 76 104 48 152 50 C204 50 252 82 242 144 C230 112 214 100 196 96 C186 108 168 112 150 104 C130 112 100 116 82 112 C70 120 62 130 58 144 Z" fill="{g}"/>'
            + f'<path d="M140 52 Q170 40 196 58" stroke="{light(hair, 0.35)}" stroke-width="7" fill="none" stroke-linecap="round" opacity="0.7"/>'
            + face(d, mood="smug", lid=0.4))


@character("Komo", "Si Pemberani",
           "Anak bertudung komodo hijau zaitun dengan duri lembut di atas tudung dan lidah bercabang dari kain. Jempol ke atas.",
           "Identitas Indonesia yang beda dari maskot startup lain. Kesan berani menghadapi interview.",
           ["berani", "unik", "khas Indonesia"], "#eef3df")
def komo(d):
    c = "#8fa35a"
    spikes = "".join(f'<path d="M{x - 12} {y + 8} L{x} {y - 14} L{x + 12} {y + 8} Z" fill="{d.rg("#c9d77a")}"/>'
                     for x, y in ((96, 72), (124, 56), (150, 50), (176, 56), (204, 72)))
    return (ground(d) + legs_and_shoes(d, "#6f8045") + body(d, c)
            + f'<ellipse cx="150" cy="300" rx="34" ry="30" fill="{d.rg("#e6ebc4")}"/>'
            + f'<path d="M206 320 Q262 330 258 290 Q248 316 210 306 Z" fill="{d.rg(c)}"/>'
            + arm_down_left(d, c)
            + spikes + hood(d, c)
            + f'<circle cx="96" cy="88" r="16" fill="{d.rg(c)}"/><circle cx="204" cy="88" r="16" fill="{d.rg(c)}"/>'
            + f'<circle cx="96" cy="86" r="8" fill="#fff"/><circle cx="204" cy="86" r="8" fill="#fff"/>'
            + f'<circle cx="97" cy="87" r="4.5" fill="#2a1a24"/><circle cx="205" cy="87" r="4.5" fill="#2a1a24"/>'
            + hood_face(d) + hood_rim(d, c)
            + face(d, cy=176, spread=34, scale=0.92, mood="smug")
            + f'<path d="M150 232 V250 L142 260 M150 250 L158 260" stroke="#ff6f7d" stroke-width="5" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
            + arm_thumbs_up(d, c, "#cdea5c"))


@character("Mochi", "Si Kalem",
           "Anak dengan beanie telinga kucing krem dan pita krom kecil, memakai cardigan biru muda. Tenang menghadapi pertanyaan sulit.",
           "Kucing populer di media sosial Indonesia, jadi gampang dibagikan. Paling lembut dari semua draf.",
           ["kalem", "menggemaskan", "mudah viral"], "#fff6e8")
def mochi(d):
    cream = "#f6e6c8"
    g = d.rg(cream, cx="40%", cy="25%")
    return (ground(d) + legs_and_shoes(d, "#9ab0ff") + body(d, "#a9bcff")
            + "".join(f'<circle cx="150" cy="{y}" r="4" fill="#fff"/>' for y in (262, 284, 306))
            + arm_down_left(d, "#a9bcff") + arm_hold(d, "#a9bcff")
            + ears(d) + head(d, cy=158)
            + f'<path d="M66 96 L62 30 L118 70 Z M234 96 L238 30 L182 70 Z" fill="{g}"/>'
            + f'<path d="M74 82 L72 46 L104 70 Z M226 82 L228 46 L196 70 Z" fill="#ffc2cc"/>'
            + f'<path d="M58 140 C54 80 100 58 150 58 C200 58 246 80 242 140 C230 128 200 120 150 120 C100 120 70 128 58 140 Z" fill="{g}"/>'
            + f'<path d="M62 132 C100 118 200 118 238 132" stroke="{dark(cream, 0.12)}" stroke-width="10" fill="none" stroke-linecap="round"/>'
            + chrome_star(d, 204, 104, 0.8)
            + face(d, cy=176, mood="calm", lid=0.42)
            + '<path d="M118 206 L96 202 M118 212 L96 214 M182 206 L204 202 M182 212 L204 214" stroke="#c7a58f" stroke-width="2" stroke-linecap="round"/>')


@character("Pak Kuku", "Si Mentor",
           "Anak bertudung burung hantu cokelat karamel dengan kacamata bulat krom dan papan catatan. Senyum bijak.",
           "Cocok sebagai sosok penilai di halaman laporan: teliti tapi tidak menakutkan.",
           ["bijak", "teliti", "mentor"], "#f7ede2")
def kuku(d):
    c = "#b9824e"
    ch = d.chrome()
    board = (f'<g transform="rotate(6 186 286)"><rect x="162" y="250" width="50" height="64" rx="6" fill="{d.rg("#8a5a34")}"/>'
             f'<rect x="168" y="258" width="38" height="50" rx="3" fill="#fff"/>'
             f'<rect x="178" y="244" width="18" height="10" rx="3" fill="{ch}"/>'
             f'<path d="M174 270 l4 4 l8 -8 M174 286 l4 4 l8 -8" stroke="#5a72ff" stroke-width="3" fill="none" stroke-linecap="round"/>'
             f'<path d="M190 272 H200 M190 288 H200" stroke="#c9d1ff" stroke-width="3" stroke-linecap="round"/></g>')
    return (ground(d) + legs_and_shoes(d, "#ffcf5a") + body(d, c)
            + f'<ellipse cx="150" cy="296" rx="36" ry="34" fill="{d.rg("#f6e2c4")}"/>'
            + "".join(f'<path d="M{x - 8} {y} l8 7 l8 -7" stroke="{c}" stroke-width="3" fill="none" stroke-linecap="round"/>'
                      for x, y in ((138, 282), (162, 282), (150, 300), (138, 316), (162, 316)))
            + arm_down_left(d, c) + arm_hold(d, c) + board
            + f'<path d="M54 120 L58 56 L102 96 Z M246 120 L242 56 L198 96 Z" fill="{d.rg(dark(c, 0.15))}"/>'
            + hood(d, c) + hood_face(d) + hood_rim(d, c)
            + face(d, cy=176, spread=34, scale=0.92, mood="calm", lid=0.3)
            + f'<circle cx="116" cy="176" r="29" fill="none" stroke="{ch}" stroke-width="6"/>'
            + f'<circle cx="184" cy="176" r="29" fill="none" stroke="{ch}" stroke-width="6"/>'
            + f'<path d="M145 172 Q150 166 155 172" stroke="{ch}" stroke-width="5" fill="none"/>'
            + f'<path d="M142 104 L158 104 L150 120 Z" fill="{d.rg("#ffcf5a")}"/>')


def render(c, idx):
    d = Defs(f"m{idx}")
    inner = c["fn"](d)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 400" role="img" aria-label="Maskot {c["name"]}">'
            f'{d.render()}{inner}</svg>')


RECOMMENDED = {"Nara", "Beo", "Raka"}


def main():
    here = Path(__file__).parent
    (here / "svg").mkdir(exist_ok=True)
    cards = []
    for i, c in enumerate(CHARS, 1):
        markup = render(c, i)
        (here / "svg" / f"{i:02d}-{c['name'].lower().replace(' ', '-')}.svg").write_text(markup, encoding="utf-8")
        badge = '<span class="rec">Rekomendasi</span>' if c["name"] in RECOMMENDED else ""
        tags = "".join(f"<li>{t}</li>" for t in c["traits"])
        cards.append(f"""
    <article class="card">
      <div class="art" style="background:radial-gradient(circle at 50% 40%, #ffffff 0%, {c['bg']} 70%)">{markup}</div>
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
<title>Draf maskot InterviewBantu v2</title>
<style>
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font-family:system-ui,-apple-system,"Segoe UI",sans-serif; background:#fbf8f3; color:#15132b; }}
  header {{ max-width:1200px; margin:0 auto; padding:40px 32px 8px; }}
  h1 {{ margin:0; font-size:40px; letter-spacing:-0.02em; }}
  header p {{ max-width:760px; color:#4d4a66; font-size:17px; line-height:1.6; }}
  .grid {{ max-width:1200px; margin:0 auto; padding:24px 32px 56px; display:grid; grid-template-columns:repeat(auto-fill,minmax(270px,1fr)); gap:22px; }}
  .card {{ background:#fff; border-radius:28px; overflow:hidden; box-shadow:0 1px 2px rgba(21,19,43,.06), 0 14px 34px rgba(21,19,43,.08); }}
  .art {{ padding:10px 18px 0; }}
  .art svg {{ display:block; width:100%; height:auto; }}
  .meta {{ padding:14px 22px 22px; }}
  .num {{ margin:0; color:#6b6880; font-weight:700; font-size:13px; display:flex; gap:8px; align-items:center; flex-wrap:wrap; }}
  .rec {{ background:#d4f25a; color:#15132b; border-radius:99px; padding:2px 10px; font-size:12px; }}
  h2 {{ margin:4px 0 6px; font-size:28px; }}
  .meta p {{ margin:6px 0; line-height:1.5; }}
  .why {{ color:#4d4a66; font-size:15px; }}
  ul {{ list-style:none; margin:12px 0 0; padding:0; display:flex; flex-wrap:wrap; gap:6px; }}
  li {{ background:#f1eefa; color:#4b4380; font-weight:700; font-size:12px; border-radius:99px; padding:3px 10px; }}
</style>
</head>
<body>
<header>
  <h1>Draf maskot v2: gaya figur koleksi</h1>
  <p>{len(CHARS)} karakter orisinal dengan gaya yang dipelajari dari referensi: proporsi chibi, bahan matte lembut, mata besar setengah terpejam dengan senyum miring, dan aksen krom kecil. Setiap karakter membawa tema interview. Pilih satu untuk dikembangkan jadi beberapa pose, ekspresi, dan versi 3D.</p>
</header>
<main class="grid">{''.join(cards)}
</main>
</body>
</html>
"""
    (here / "index.html").write_text(page, encoding="utf-8")
    print(f"{len(CHARS)} karakter ditulis ke {here}")


if __name__ == "__main__":
    main()
