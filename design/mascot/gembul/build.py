"""Lembar karakter Gembul, maskot InterviewBantu (K-38).
Memakai rig kucing dari design/mascot-drafts/v4-kucing-netral/build.py.
Jalankan: python3 design/mascot/gembul/build.py
Hasil: index.html, svg/*.svg, dan png/ (ikon aplikasi)."""

import importlib.util
from pathlib import Path

HERE = Path(__file__).parent
RIG_PATH = HERE.parent.parent / "mascot-drafts" / "v4-kucing-netral" / "build.py"
spec = importlib.util.spec_from_file_location("rig", RIG_PATH)
rig = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rig)

INK = rig.INK
FUR = "#f5b06a"
STRIPE = "#e08a3c"
CREAM = "#fff8ef"
BROW = "#c0702c"
IRIS = "#7a3a1a"
BODY = "M40 250 C30 170 80 140 150 140 C220 140 270 170 260 250 C256 284 44 284 40 250 Z"


# ---------- wajah Gembul ----------
def brows(kind):
    y = 98
    if kind == "raised":
        y -= 8
    if kind == "worried":
        return (f'<path d="M94 {y} Q108 {y - 2} 124 {y - 12}" stroke="{BROW}" stroke-width="7" fill="none" stroke-linecap="round"/>'
                f'<path d="M206 {y} Q192 {y - 2} 176 {y - 12}" stroke="{BROW}" stroke-width="7" fill="none" stroke-linecap="round"/>')
    if kind == "focus":
        return (f'<path d="M94 {y - 6} Q108 {y - 4} 124 {y + 2}" stroke="{BROW}" stroke-width="7" fill="none" stroke-linecap="round"/>'
                f'<path d="M206 {y - 10} Q192 {y - 16} 176 {y - 12}" stroke="{BROW}" stroke-width="7" fill="none" stroke-linecap="round"/>')
    return (f'<path d="M92 {y} Q108 {y - 8} 124 {y - 2}" stroke="{BROW}" stroke-width="7" fill="none" stroke-linecap="round"/>'
            f'<path d="M208 {y} Q192 {y - 8} 176 {y - 2}" stroke="{BROW}" stroke-width="7" fill="none" stroke-linecap="round"/>')


def eyes(d, fur, kind="open", lid=0.2, look=(0, 0)):
    if kind == "closed":
        return (f'<path d="M94 136 Q110 120 126 136" stroke="{INK}" stroke-width="5.5" fill="none" stroke-linecap="round"/>'
                f'<path d="M174 136 Q190 120 206 136" stroke="{INK}" stroke-width="5.5" fill="none" stroke-linecap="round"/>')
    iris = d.iris(IRIS)
    dx, dy = look
    left = rig.eye(d, 110, 132, fur, iris, lid=lid, side=-1)
    right = rig.eye(d, 190, 132, fur, iris, lid=lid, side=1)
    if look != (0, 0):
        # Geser seluruh mata (termasuk kilau) sedikit untuk kesan melirik.
        left = f'<g transform="translate({dx} {dy})">{left}</g>'
        right = f'<g transform="translate({dx} {dy})">{right}</g>'
    return left + right


def mouth(kind):
    w = f'<path d="M136 165 Q143 172 150 163 Q157 172 164 165" stroke="{INK}" stroke-width="3" fill="none" stroke-linecap="round"/>'
    if kind == "grin":
        return (f'<path d="M134 166 Q150 190 166 166 Z" fill="#6a2430"/><ellipse cx="150" cy="178" rx="6" ry="3" fill="#d8786a"/>'
                f'<path d="M155 166 L159 175 L162 166 Z" fill="#fff"/>' + w)
    if kind == "o":
        return f'<ellipse cx="150" cy="174" rx="8" ry="10" fill="#6a2430"/><ellipse cx="150" cy="179" rx="5" ry="3" fill="#d8786a"/>'
    if kind == "flat":
        return f'<path d="M140 170 Q150 167 160 171" stroke="{INK}" stroke-width="3" fill="none" stroke-linecap="round"/>'
    if kind == "frown":
        return f'<path d="M138 175 Q150 165 162 175" stroke="{INK}" stroke-width="3" fill="none" stroke-linecap="round"/>'
    return w


def face(d, fur, eye_kind="open", lid=0.2, mouth_kind="w", brow_kind="normal", look=(0, 0), blush=0.22):
    return (f'<ellipse cx="96" cy="164" rx="15" ry="8" fill="#e9967a" opacity="{blush}" filter="url(#{d.p}soft)"/>'
            f'<ellipse cx="204" cy="164" rx="15" ry="8" fill="#e9967a" opacity="{blush}" filter="url(#{d.p}soft)"/>'
            + brows(brow_kind) + eyes(d, fur, eye_kind, lid, look)
            + f'<ellipse cx="137" cy="168" rx="17" ry="13" fill="{CREAM}"/><ellipse cx="163" cy="168" rx="17" ry="13" fill="{CREAM}"/>'
            + '<path d="M143 152 Q150 148 157 152 Q154 160 150 161 Q146 160 143 152 Z" fill="#8a5446"/>'
            + '<ellipse cx="148" cy="152" rx="2.5" ry="1.4" fill="#fff" opacity="0.8"/>'
            + mouth(mouth_kind)
            + f'<path d="M118 166 L86 160 M118 172 L88 176 M182 166 L214 160 M182 172 L212 176" stroke="{INK}" stroke-width="1.8" stroke-linecap="round" opacity="0.35"/>')


def head_only(d, f, **face_kw):
    face_w = f'<g clip-path="url(#{d.p}head)"><ellipse cx="150" cy="176" rx="70" ry="44" fill="{CREAM}"/></g>'
    return rig.ears(d, f) + rig.head(d, f) + face_w + rig.tabby(d, STRIPE) + face(d, f, **face_kw)


def gembul(d, front="", after="", **face_kw):
    f = d.fur(FUR)
    return (rig.ground(d)
            + f'<path d="{BODY}" fill="{f}"/>'
            + f'<ellipse cx="150" cy="236" rx="66" ry="40" fill="{CREAM}"/>'
            + f'<g clip-path="url(#{d.p}body)" stroke="{STRIPE}" stroke-linecap="round" fill="none" stroke-width="8">'
            + '<path d="M44 214 Q58 216 66 228 M256 214 Q242 216 234 228"/></g>'
            + rig.feet(d, f, CREAM) + head_only(d, f, **face_kw) + front + after)


def paws(d, x1=116, x2=184, y=226):
    return f'<ellipse cx="{x1}" cy="{y}" rx="15" ry="12" fill="{CREAM}"/><ellipse cx="{x2}" cy="{y}" rx="15" ry="12" fill="{CREAM}"/>'


def zz():
    return ('<text x="232" y="66" font-family="system-ui,sans-serif" font-weight="800" font-size="18" fill="#9aa3b5">z</text>'
            '<text x="246" y="50" font-family="system-ui,sans-serif" font-weight="800" font-size="13" fill="#9aa3b5">z</text>')


def thought():
    return ('<circle cx="236" cy="70" r="5" fill="#c9d1ff"/><circle cx="250" cy="54" r="7" fill="#c9d1ff"/>'
            '<circle cx="268" cy="34" r="10" fill="#c9d1ff"/>')


def sweat():
    return '<path d="M232 84 Q222 100 230 106 Q240 106 238 96 Z" fill="#9fd3ff"/>'


def shock_lines():
    return (f'<path d="M58 40 l10 14 M44 64 l16 6 M242 40 l-10 14 M256 64 l-16 6" stroke="{INK}" stroke-width="4" stroke-linecap="round" opacity="0.6"/>')


# ---------- isi lembar ----------
EXPRESSIONS = [
    ("santai", "Santai", "Default. Mata mengantuk, senyum yakin.", "Landing page, halaman kosong, maskot diam",
     lambda d: gembul(d, paws(d), zz(), lid=0.46)),
    ("semangat", "Semangat", "Alis naik, nyengir, mata terbuka lebar.", "Mulai sesi, tombol CTA, onboarding",
     lambda d: gembul(d, paws(d), rig.sparkle(52, 70, "#ffd84a", 0.9), lid=0.08, mouth_kind="grin", brow_kind="raised")),
    ("mikir", "Mikir", "Melirik ke atas, alis berkerut, gelembung pikiran.", "Saat interviewer berpikir, laporan sedang disusun",
     lambda d: gembul(d, paws(d), thought(), lid=0.25, mouth_kind="flat", brow_kind="focus", look=(-4, -5))),
    ("kaget", "Kaget", "Mata bulat penuh, mulut huruf O.", "Halaman 404, error koneksi, mikrofon ditolak",
     lambda d: gembul(d, paws(d), shock_lines(), lid=0.0, mouth_kind="o", brow_kind="raised")),
    ("bangga", "Bangga", "Mata terpejam bahagia, nyengir, berkilau.", "Skor tinggi, sesi selesai, pencapaian",
     lambda d: gembul(d, paws(d), rig.sparkle(50, 70, "#ffd84a", 1) + rig.sparkle(252, 64, "#cdea5c", 0.8),
                      eye_kind="closed", mouth_kind="grin", blush=0.4)),
    ("lesu", "Lesu", "Alis turun, cemberut kecil, keringat dingin.", "Skor rendah, sesi diakhiri lebih awal",
     lambda d: gembul(d, paws(d), sweat(), lid=0.3, mouth_kind="frown", brow_kind="worried")),
]

POSES = [
    ("melambai", "Melambai", "Menyapa dengan bantalan kaki terangkat.", "Sapaan di hero dan layar menghubungkan",
     lambda d: gembul(d, "", rig.paw_wave(d, d.fur(FUR), CREAM), lid=0.2, mouth_kind="grin")),
    ("mic", "Pegang mikrofon", "Pose asli dari draf. Siap bicara.", "Ruang interview, cek perangkat",
     lambda d: gembul(d, rig.mic(d, 196, 210) + paws(d, 116, 196, 236), zz(), lid=0.46)),
    ("cv", "Pegang CV", "Memeluk lembar CV di depan perut.", "Wizard persiapan, input lowongan",
     lambda d: gembul(d, rig.cv(d) + paws(d, 116, 184, 236), "", lid=0.2)),
    ("papan", "Pegang papan nilai", "Memeriksa papan centang.", "Halaman laporan dan tips",
     lambda d: gembul(d, rig.clipboard(d) + paws(d, 116, 184, 232), "", lid=0.3, brow_kind="focus", mouth_kind="flat")),
]


# ---------- versi interviewer: businessman ----------
SUITS = {
    "ramah": {"suit": "#2b3a78", "tie": "#ff6b4a", "square": "#d4f25a"},
    "tegas": {"suit": "#3a3d48", "tie": "#3a55f5", "square": "#e9ecf2"},
}


def suit_body(d, suit, tie, square):
    s = d.rg(suit, cx="40%", cy="30%")
    lapel = d.rg(rig.dark(suit, 0.18))
    ch = d.chrome()
    return (f'<path d="{BODY}" fill="{s}"/>'
            # kemeja dan kerah
            + '<path d="M114 194 L150 266 L186 194 Z" fill="#fbfbfd"/>'
            + '<path d="M118 196 L136 222 L146 202 Z M182 196 L164 222 L154 202 Z" fill="#eef0f6"/>'
            # kerah jas (lapel)
            + f'<path d="M106 196 L150 268 L92 236 Q96 210 106 196 Z" fill="{lapel}"/>'
            + f'<path d="M194 196 L150 268 L208 236 Q204 210 194 196 Z" fill="{lapel}"/>'
            + rig.tie(d, tie, y=204)
            + f'<rect x="141" y="232" width="18" height="4" rx="2" fill="{ch}"/>'
            # saputangan saku dan kancing
            + f'<path d="M200 220 L216 212 L221 225 Z" fill="{square}"/><path d="M196 225 H226" stroke="{rig.dark(suit, 0.3)}" stroke-width="3" stroke-linecap="round"/>'
            + f'<circle cx="150" cy="272" r="3.5" fill="{rig.dark(suit, 0.35)}"/>')


def shoes(d):
    sh = d.rg("#2a2a33", cy="20%")
    return (f'<ellipse cx="104" cy="274" rx="30" ry="12" fill="{sh}"/><ellipse cx="196" cy="274" rx="30" ry="12" fill="{sh}"/>'
            '<ellipse cx="96" cy="269" rx="9" ry="3" fill="#fff" opacity="0.5"/><ellipse cx="188" cy="269" rx="9" ry="3" fill="#fff" opacity="0.5"/>')


def cuffs_paws(d, left=(96, 244), right=(204, 244)):
    out = ""
    for x, y in (left, right):
        out += (f'<ellipse cx="{x}" cy="{y - 8}" rx="15" ry="6" fill="#fbfbfd"/>'
                f'<ellipse cx="{x}" cy="{y}" rx="15" ry="12" fill="{CREAM}"/>')
    return out


def businessman(d, persona="ramah", front="", after="", glasses=False, paws=True, **face_kw):
    c = SUITS[persona]
    f = d.fur(FUR)
    out = (rig.ground(d) + shoes(d) + suit_body(d, c["suit"], c["tie"], c["square"])
           + head_only(d, f, **face_kw))
    if glasses:
        out += rig.glasses(d)
    if paws:
        out += cuffs_paws(d)
    return out + front + after


def tablet(d, x=150, y=212):
    ch = d.chrome()
    return (f'<g transform="rotate(-4 {x} {y + 30})"><rect x="{x - 34}" y="{y}" width="68" height="52" rx="8" fill="#22222b"/>'
            f'<rect x="{x - 29}" y="{y + 5}" width="58" height="42" rx="4" fill="#e7ebff"/>'
            f'<rect x="{x - 24}" y="{y + 11}" width="22" height="5" rx="2.5" fill="#3a55f5"/>'
            f'<rect x="{x - 24}" y="{y + 21}" width="40" height="4" rx="2" fill="#c9d1ff"/><rect x="{x - 24}" y="{y + 29}" width="32" height="4" rx="2" fill="#c9d1ff"/>'
            f'<rect x="{x + 6}" y="{y + 9}" width="18" height="10" rx="3" fill="#d4f25a"/>'
            f'<rect x="{x - 34}" y="{y}" width="68" height="52" rx="8" fill="none" stroke="{ch}" stroke-width="2"/></g>')


def suit_wave(d, persona="ramah"):
    """Lengan jas terangkat untuk melambai, dengan manset kemeja dan bantalan kaki."""
    sleeve = d.rg(SUITS[persona]["suit"])
    return (f'<ellipse cx="226" cy="196" rx="20" ry="36" transform="rotate(-28 226 196)" fill="{sleeve}"/>'
            f'<ellipse cx="238" cy="170" rx="17" ry="7" fill="#fbfbfd" transform="rotate(-28 238 170)"/>'
            f'<circle cx="244" cy="152" r="20" fill="{CREAM}"/>'
            f'<ellipse cx="244" cy="158" rx="8" ry="6.5" fill="{rig.BEAN}"/>'
            + "".join(f'<circle cx="{244 + dx}" cy="{144 + dy}" r="3.6" fill="{rig.BEAN}"/>' for dx, dy in ((-9, 0), (0, -4), (9, 0)))
            + f'<path d="M266 124 q8 6 4 16 M274 114 q13 10 7 28" stroke="{INK}" stroke-width="3" fill="none" stroke-linecap="round" opacity="0.3"/>')


def fix_tie_paw(d):
    return (f'<ellipse cx="160" cy="218" rx="15" ry="12" fill="{CREAM}"/>'
            f'<ellipse cx="164" cy="210" rx="14" ry="5.5" fill="#fbfbfd" transform="rotate(-20 164 210)"/>')


BUSINESS = [
    ("pro-ramah", "Interviewer Ramah", "Jas navy, dasi coral dengan jepit krom, saputangan lime. Senyum tipis yang menenangkan.",
     "Persona Ramah di ruang interview",
     lambda d: businessman(d, "ramah", lid=0.22)),
    ("pro-tegas", "Interviewer Tegas", "Jas abu arang, dasi biru, kacamata krom. Alis fokus dan mulut datar.",
     "Persona Tegas di ruang interview",
     lambda d: businessman(d, "tegas", glasses=True, lid=0.3, brow_kind="focus", mouth_kind="flat")),
    ("pro-bicara", "Sedang bertanya", "Mulut terbuka seperti sedang mengajukan pertanyaan.",
     "Acuan bentuk mulut saat interviewer bicara",
     lambda d: businessman(d, "ramah", lid=0.15, mouth_kind="o", brow_kind="raised")),
    ("pro-dasi", "Merapikan dasi", "Satu kaki merapikan dasi, siap memulai sesi.",
     "Layar menghubungkan, awal sesi",
     lambda d: businessman(d, "ramah", paws=False, after=cuffs_paws(d, left=(96, 244), right=(400, 0)) + fix_tie_paw(d),
                           lid=0.2, mouth_kind="grin")),
    ("pro-tablet", "Membaca jawaban", "Memegang tablet berisi catatan jawaban kandidat.",
     "Saat interviewer berpikir, halaman laporan",
     lambda d: businessman(d, "tegas", glasses=True, paws=False, front=tablet(d) + cuffs_paws(d, (112, 250), (188, 250)),
                           lid=0.3, brow_kind="focus", look=(0, 4))),
    ("pro-salam", "Menyapa kandidat", "Melambai dengan jas rapi, senyum lebar.",
     "Sapaan pembuka interview",
     lambda d: businessman(d, "ramah", paws=False, after=cuffs_paws(d, left=(96, 244), right=(400, 0)) + suit_wave(d, "ramah"),
                           lid=0.15, mouth_kind="grin")),
]


# Bingkai animasi untuk ruang interview: identik dengan pose dasar kecuali mulut atau pose tangan.
FRAMES = [
    ("pro-ramah-mulut", lambda d: businessman(d, "ramah", lid=0.22, mouth_kind="o")),
    ("pro-tegas-mulut", lambda d: businessman(d, "tegas", glasses=True, lid=0.3, brow_kind="focus", mouth_kind="o")),
    ("pro-ramah-tablet", lambda d: businessman(d, "ramah", paws=False, front=tablet(d) + cuffs_paws(d, (112, 250), (188, 250)),
                                               lid=0.25, brow_kind="focus", look=(0, 4))),
]


def app_icon_pro(d):
    f = d.fur(FUR)
    c = SUITS["ramah"]
    return (f'<rect x="0" y="0" width="300" height="300" rx="68" fill="{d.rg("#3a55f5", cx="35%", cy="25%")}"/>'
            f'<g transform="translate(15 40) scale(0.9)">{suit_body(d, c["suit"], c["tie"], c["square"])}{head_only(d, f, lid=0.22)}</g>')


def app_icon(d):
    f = d.fur(FUR)
    return (f'<rect x="0" y="0" width="300" height="300" rx="68" fill="{d.rg("#3a55f5", cx="35%", cy="25%")}"/>'
            f'<g transform="translate(15 62) scale(0.9)">{head_only(d, f, lid=0.3, mouth_kind="grin")}</g>')


def app_icon_mono(d):
    f = d.fur(FUR)
    return (f'<rect x="0" y="0" width="300" height="300" rx="68" fill="#d4f25a"/>'
            f'<g transform="translate(15 62) scale(0.9)">{head_only(d, f, lid=0.46)}</g>')


ICONS = [
    ("ikon-biru", "Ikon aplikasi", "Kepala Gembul nyengir di latar biru brand.", "Ikon PWA, favicon besar, avatar media sosial", app_icon),
    ("ikon-lime", "Ikon alternatif", "Versi santai di latar lime.", "Stiker, avatar komunitas", app_icon_mono),
    ("ikon-pro", "Ikon interviewer", "Gembul berjas di latar biru brand.", "Avatar interviewer di daftar sesi dan notifikasi", app_icon_pro),
]


def svg(fn, idx):
    d = rig.Defs(f"gb{idx}")
    inner = fn(d)
    # Rig v4 punya clipPath badan bawaan; Gembul memakai badan yang lebih lebar.
    defs = d.render().replace(rig.BODY, BODY)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 300" role="img">{defs}{inner}</svg>'


def section(title, lead, items, start):
    cards = []
    out = []
    for i, (slug, name, desc, use, fn) in enumerate(items):
        markup = svg(fn, start + i)
        (HERE / "svg" / f"{slug}.svg").write_text(markup, encoding="utf-8")
        out.append((slug, markup))
        cards.append(f"""
      <article class="card">
        <div class="art">{markup}</div>
        <div class="meta"><h3>{name}</h3><p>{desc}</p><p class="use"><b>Dipakai di:</b> {use}</p></div>
      </article>""")
    return f"""
  <section><h2>{title}</h2><p class="lead">{lead}</p><div class="grid">{''.join(cards)}</div></section>""", out


def main():
    (HERE / "svg").mkdir(exist_ok=True)
    s1, _ = section("Ekspresi", "Setiap ekspresi punya momen di aplikasi, jadi maskot ikut bereaksi dengan alur interview.", EXPRESSIONS, 0)
    s2, _ = section("Pose", "Pose dengan benda yang berhubungan dengan interview.", POSES, 20)
    s4, _ = section("Versi interviewer", "Gembul berjas untuk ruang interview. Dua persona mengikuti pilihan gaya interviewer (K-11): Ramah dan Tegas.", BUSINESS, 60)
    s3, _ = section("Ikon", "Versi kepala saja untuk ukuran kecil.", ICONS, 40)
    page = f"""<!doctype html>
<html lang="id">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Gembul: lembar karakter maskot InterviewBantu</title>
<style>
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font-family:system-ui,-apple-system,"Segoe UI",sans-serif; background:#fbf8f3; color:#15132b; }}
  header, section {{ max-width:1200px; margin:0 auto; padding:0 32px; }}
  header {{ padding-top:40px; display:grid; grid-template-columns:minmax(0,1fr) 320px; gap:32px; align-items:center; }}
  header svg {{ width:100%; height:auto; }}
  h1 {{ margin:0; font-size:48px; letter-spacing:-0.02em; }}
  .kicker {{ font-weight:800; color:#3a55f5; margin:0 0 6px; }}
  header p, .lead {{ color:#4d4a66; font-size:17px; line-height:1.6; max-width:640px; }}
  dl {{ display:grid; grid-template-columns:auto 1fr; gap:6px 16px; margin:18px 0 0; font-size:15px; }}
  dt {{ font-weight:800; }} dd {{ margin:0; color:#4d4a66; }}
  .swatches {{ display:flex; gap:8px; margin-top:16px; }}
  .swatches span {{ width:40px; height:40px; border-radius:12px; border:1px solid rgba(0,0,0,.08); }}
  h2 {{ font-size:30px; margin:48px 0 0; }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(220px,1fr)); gap:18px; padding:18px 0 8px; }}
  .card {{ background:#fff; border-radius:24px; overflow:hidden; box-shadow:0 1px 2px rgba(21,19,43,.06),0 12px 28px rgba(21,19,43,.07); }}
  .art {{ background:radial-gradient(circle at 50% 42%, #fff 0%, #fff3e2 75%); padding:10px; }}
  .art svg {{ display:block; width:100%; height:auto; }}
  .meta {{ padding:12px 18px 18px; }}
  h3 {{ margin:0 0 4px; font-size:20px; }}
  .meta p {{ margin:4px 0; font-size:14px; line-height:1.5; }}
  .use {{ color:#4d4a66; }}
  footer {{ max-width:1200px; margin:40px auto 56px; padding:0 32px; color:#6b6880; font-size:14px; }}
  @media (max-width: 760px) {{ header {{ grid-template-columns:1fr; }} }}
</style>
</head>
<body>
<header>
  <div>
    <p class="kicker">Maskot InterviewBantu</p>
    <h1>Gembul</h1>
    <p>Kucing oren putih paling bulat yang duduk seperti roti tawar. Kelihatan santai dan sedikit mengantuk, tapi selalu yakin. Gembul menemani user latihan: ikut semangat saat sesi dimulai, ikut mikir saat interviewer berpikir, dan ikut bangga saat skornya naik.</p>
    <dl>
      <dt>Sifat</dt><dd>santai, yakin, jahil, setia menemani</dd>
      <dt>Peran</dt><dd>interviewer berjas di ruang interview, sekaligus teman latihan di bagian lain aplikasi</dd>
      <dt>Gaya</dt><dd>figur koleksi: matte lembut, tanpa garis tepi, aksen krom kecil</dd>
    </dl>
    <div class="swatches" aria-label="Palet">
      <span style="background:{FUR}" title="Bulu {FUR}"></span><span style="background:{STRIPE}" title="Belang {STRIPE}"></span>
      <span style="background:{CREAM}" title="Krem {CREAM}"></span><span style="background:{BROW}" title="Alis {BROW}"></span>
      <span style="background:#3a55f5" title="Biru brand"></span><span style="background:#d4f25a" title="Lime brand"></span>
    </div>
  </div>
  {svg(EXPRESSIONS[0][4], 90)}
</header>
{s4}{s1}{s2}{s3}
<footer>Dibuat dari rig SVG di design/mascot/gembul/build.py. Untuk render 3D asli, gunakan lembar ini sebagai acuan modeling.</footer>
</body>
</html>
"""
    for i, (slug, fn) in enumerate(FRAMES):
        (HERE / "svg" / f"{slug}.svg").write_text(svg(fn, 80 + i), encoding="utf-8")
    (HERE / "index.html").write_text(page, encoding="utf-8")
    print("lembar karakter Gembul ditulis ke", HERE)


if __name__ == "__main__":
    main()
