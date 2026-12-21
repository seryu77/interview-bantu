"""Generator draf maskot InterviewBantu. Jalankan: python3 design/mascot-drafts/build.py
Hasil: index.html (galeri) dan satu file SVG per draf di folder svg/.
Palet mengikuti apps/web/src/index.css."""

import math
from pathlib import Path

INK = "#15132b"
BRAND = "#3a55f5"
BRAND_DEEP = "#2639c9"
TINT = "#e7ebff"
LIME = "#d4f25a"
CORAL = "#ff6b4a"
SUN = "#ffc93c"
S = f'stroke="{INK}" stroke-width="4" stroke-linejoin="round" stroke-linecap="round"'


def eye(cx, cy, rx=6.5, ry=8.5):
    return (f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{INK}"/>'
            f'<circle cx="{cx + rx * 0.35:.1f}" cy="{cy - ry * 0.35:.1f}" r="{max(1.6, rx * 0.38):.1f}" fill="#fff"/>')


def eyes(x1, x2, cy, rx=6.5, ry=8.5):
    return eye(x1, cy, rx, ry) + eye(x2, cy, rx, ry)


def blush(x1, x2, y, r=7):
    return "".join(f'<ellipse cx="{x}" cy="{y}" rx="{r}" ry="{r * 0.65:.1f}" fill="#ff8a7a" opacity="0.55"/>' for x in (x1, x2))


def smile(cx, cy, w=10, open_=True):
    if open_:
        return (f'<path d="M{cx - w} {cy} Q{cx} {cy + w * 1.5} {cx + w} {cy} Z" fill="#5a1a26" {S.replace("4", "3.5", 1)}/>'
                f'<path d="M{cx - w * 0.45} {cy + w * 0.75} Q{cx} {cy + w * 0.35} {cx + w * 0.45} {cy + w * 0.75}" fill="#e4737c"/>')
    return f'<path d="M{cx - w} {cy} Q{cx} {cy + w * 0.9} {cx + w} {cy}" fill="none" {S}/>'


def shadow(y=186, rx=52):
    return f'<ellipse cx="100" cy="{y}" rx="{rx}" ry="6" fill="{INK}" opacity="0.12"/>'


def hand(x, y, fill, r=7):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" {S}/>'


def arm(d):
    return f'<path d="{d}" fill="none" {S}/>'


def star_points(cx, cy, ro, ri, n=5):
    pts = []
    for i in range(n * 2):
        r = ro if i % 2 == 0 else ri
        a = -math.pi / 2 + i * math.pi / n
        pts.append(f"{cx + r * math.cos(a):.1f},{cy + r * math.sin(a):.1f}")
    return " ".join(pts)


DRAFTS = []


def draft(name, concept, fit, traits):
    def wrap(fn):
        DRAFTS.append({"name": name, "concept": concept, "fit": fit, "traits": traits, "svg": fn()})
        return fn
    return wrap


@draft("Bubu", "Gelembung chat dari logo InterviewBantu yang hidup dan melambai.",
       "Paling nyambung dengan logo yang sudah ada. Gampang dijadikan ikon aplikasi, stiker, dan favicon.",
       ["ramah", "simpel", "konsisten dengan logo"])
def bubu():
    body = (f'<path d="M80 40 H120 A40 40 0 0 1 160 80 V95 A40 40 0 0 1 120 135 H102 L64 166 L74 134 '
            f'A40 40 0 0 1 40 95 V80 A40 40 0 0 1 80 40 Z" fill="{LIME}" {S}/>')
    return (shadow() + arm("M44 98 Q30 88 28 72") + hand(28, 70, LIME) + body
            + eyes(84, 118, 82) + blush(70, 132, 99) + smile(101, 98, 9)
            + f'<circle cx="150" cy="34" r="5" fill="{BRAND}"/><circle cx="166" cy="26" r="3.5" fill="{CORAL}"/>'
            + f'<circle cx="168" cy="44" r="3" fill="{SUN}"/>')


@draft("Miko", "Mikrofon yang selalu siap mendengar jawabanmu.",
       "Langsung menjelaskan inti produk: latihan interview lewat suara.",
       ["penyimak", "tenang", "fokus ke suara"])
def miko():
    return (shadow()
            + arm("M84 136 Q66 128 58 112") + hand(58, 108, BRAND)
            + arm("M116 136 Q132 146 140 156") + hand(141, 158, BRAND)
            + f'<rect x="82" y="112" width="36" height="58" rx="16" fill="{BRAND}" {S}/>'
            + f'<rect x="66" y="168" width="68" height="12" rx="6" fill="{INK}"/>'
            + f'<rect x="76" y="106" width="48" height="14" rx="7" fill="{INK}"/>'
            + f'<circle cx="100" cy="68" r="44" fill="{TINT}" {S}/>'
            + f'<path d="M64 52 Q100 40 136 52 M60 98 Q100 110 140 98" stroke="{BRAND}" stroke-width="3" opacity="0.35" fill="none"/>'
            + eyes(84, 116, 70) + blush(72, 128, 85) + smile(100, 84, 9))


@draft("Beo", "Burung beo, burung asli Indonesia yang terkenal pandai menirukan ucapan, membawa mikrofon kecil.",
       "Ada cerita lokal yang kuat: latihan bicara sampai lancar. Namanya pendek dan gampang diingat.",
       ["cerewet", "lucu", "khas Indonesia"])
def beo():
    return (shadow()
            + f'<path d="M62 150 L36 170 L54 140 Z" fill="#2a2850" {S}/>'
            + f'<path d="M92 62 Q94 42 104 56 Q110 40 114 62" fill="#2a2850" {S}/>'
            + f'<ellipse cx="100" cy="118" rx="56" ry="60" fill="#2a2850" {S}/>'
            + '<ellipse cx="100" cy="138" rx="34" ry="36" fill="#46428a"/>'
            + f'<ellipse cx="62" cy="106" rx="9" ry="14" fill="{SUN}" {S}/><ellipse cx="138" cy="106" rx="9" ry="14" fill="{SUN}" {S}/>'
            + f'<circle cx="82" cy="92" r="15" fill="#fff" {S}/><circle cx="118" cy="92" r="15" fill="#fff" {S}/>'
            + eyes(84, 120, 93, 6, 7.5)
            + f'<path d="M86 108 Q100 101 114 108 L100 128 Z" fill="#ff8a2a" {S}/>'
            + blush(70, 130, 120, 6)
            + f'<path d="M146 112 Q170 120 162 150 Q148 146 142 128 Z" fill="#2a2850" {S}/>'
            + arm("M56 120 Q44 112 44 102")
            + f'<rect x="41" y="96" width="6" height="16" rx="3" fill="{INK}"/><circle cx="44" cy="92" r="9" fill="{LIME}" {S}/>'
            + f'<path d="M88 176 V184 M82 186 H94 M112 176 V184 M106 186 H118" stroke="#ff8a2a" stroke-width="4" stroke-linecap="round"/>'
            + f'<rect x="136" y="22" width="50" height="28" rx="14" fill="#fff" {S}/>'
            + f'<text x="161" y="42" text-anchor="middle" font-family="system-ui,sans-serif" font-weight="800" font-size="15" fill="{INK}">Hi!</text>')


@draft("Tasya", "Tas kerja yang semangat berangkat ke interview pertamanya.",
       "Pas untuk fresh graduate yang baru mau masuk dunia kerja.",
       ["semangat", "siap kerja", "ceria"])
def tasya():
    return (shadow()
            + f'<path d="M72 164 V180 M128 164 V180" {S.replace("4", "5", 1)}/>'
            + f'<ellipse cx="68" cy="182" rx="10" ry="5" fill="{INK}"/><ellipse cx="132" cy="182" rx="10" ry="5" fill="{INK}"/>'
            + f'<path d="M78 70 V56 Q78 46 88 46 H112 Q122 46 122 56 V70" fill="none" stroke="{INK}" stroke-width="7" stroke-linecap="round"/>'
            + arm("M38 120 Q22 110 22 94") + hand(22, 90, CORAL)
            + f'<rect x="38" y="68" width="124" height="96" rx="20" fill="{CORAL}" {S}/>'
            + f'<path d="M38 100 H162" {S}/>'
            + f'<rect x="90" y="93" width="20" height="15" rx="4" fill="{SUN}" {S}/>'
            + eyes(78, 122, 126) + blush(64, 136, 142) + smile(100, 138, 10))


@draft("Dasi", "Dasi yang sedikit gugup tapi berusaha tampil rapi.",
       "Lucu untuk konten media sosial tentang persiapan interview dan rasa gugup.",
       ["gugup", "rapi", "relatable"])
def dasi():
    blade = "M92 66 H108 L132 146 L100 178 L68 146 Z"
    return (shadow()
            + f'<defs><clipPath id="dasi-clip"><path d="{blade}"/></clipPath></defs>'
            + arm("M76 108 Q56 100 50 84") + hand(50, 80, BRAND)
            + arm("M124 108 Q144 118 150 132") + hand(151, 136, BRAND)
            + f'<path d="{blade}" fill="{BRAND}"/>'
            + f'<g clip-path="url(#dasi-clip)" stroke="{LIME}" stroke-width="7"><path d="M60 100 L140 76 M60 160 L140 136"/></g>'
            + f'<path d="{blade}" fill="none" {S}/>'
            + f'<path d="M66 34 L92 42 L84 60 Z M134 34 L108 42 L116 60 Z" fill="#fff" {S}/>'
            + f'<path d="M84 40 H116 L110 68 H90 Z" fill="{BRAND_DEEP}" {S}/>'
            + eyes(88, 112, 116, 5, 6.5) + blush(80, 120, 130, 5) + smile(100, 130, 7)
            + f'<path d="M136 52 Q140 44 144 52 Q140 58 136 52 Z" fill="#7cc4ff"/>')


@draft("Pak Kuku", "Burung hantu berkacamata yang membawa papan catatan.",
       "Cocok sebagai sosok penilai di halaman laporan dan tips. Kesan bijak tapi tetap ramah.",
       ["bijak", "teliti", "mentor"])
def kuku():
    return (shadow()
            + f'<path d="M58 54 L64 24 L86 46 Z M142 54 L136 24 L114 46 Z" fill="#a0703f" {S}/>'
            + f'<rect x="50" y="38" width="100" height="140" rx="50" fill="#c98a4b" {S}/>'
            + '<ellipse cx="100" cy="140" rx="34" ry="32" fill="#fbe6c4"/>'
            + '<path d="M88 130 l6 6 l6 -6 l6 6 l6 -6 M88 146 l6 6 l6 -6 l6 6 l6 -6" stroke="#c98a4b" stroke-width="3" fill="none" stroke-linecap="round"/>'
            + f'<circle cx="80" cy="86" r="20" fill="#fff" stroke="{BRAND}" stroke-width="5"/>'
            + f'<circle cx="120" cy="86" r="20" fill="#fff" stroke="{BRAND}" stroke-width="5"/>'
            + f'<path d="M100 84 h0" stroke="{BRAND}" stroke-width="5"/>'
            + eyes(80, 120, 88, 7, 9)
            + f'<path d="M93 104 H107 L100 117 Z" fill="{SUN}" {S}/>'
            + f'<path d="M50 104 Q34 128 54 152 Z" fill="#a0703f" {S}/>'
            + f'<rect x="118" y="120" width="38" height="46" rx="5" fill="#fff" {S}/>'
            + f'<rect x="129" y="115" width="16" height="9" rx="2" fill="{INK}"/>'
            + f'<path d="M126 136 H148 M126 146 H144 M126 156 H140" stroke="{BRAND}" stroke-width="3" stroke-linecap="round"/>'
            + f'<ellipse cx="84" cy="180" rx="9" ry="4" fill="{SUN}" {S}/><ellipse cx="116" cy="180" rx="9" ry="4" fill="{SUN}" {S}/>')


@draft("Utan", "Orangutan dengan headset, siap jadi teman latihan.",
       "Satwa khas Indonesia yang hangat. Mudah disukai dan cocok jadi wajah brand.",
       ["hangat", "sabar", "khas Indonesia"])
def utan():
    peach = "#f4c7a1"
    return (shadow()
            + f'<path d="M50 190 Q52 142 100 138 Q148 142 150 190 Z" fill="#d9773a" {S}/>'
            + f'<circle cx="46" cy="92" r="11" fill="{peach}" {S}/><circle cx="154" cy="92" r="11" fill="{peach}" {S}/>'
            + f'<path d="M86 42 Q90 22 100 38 Q108 20 116 42" fill="#d9773a" {S}/>'
            + f'<ellipse cx="100" cy="90" rx="56" ry="52" fill="#d9773a" {S}/>'
            + f'<circle cx="84" cy="80" r="17" fill="{peach}"/><circle cx="116" cy="80" r="17" fill="{peach}"/>'
            + f'<ellipse cx="100" cy="104" rx="40" ry="30" fill="{peach}"/>'
            + eyes(86, 114, 82)
            + '<circle cx="96" cy="100" r="2.5" fill="#8a4a22"/><circle cx="104" cy="100" r="2.5" fill="#8a4a22"/>'
            + f'<path d="M80 110 Q100 132 120 110 Z" fill="#5a1a26" {S}/>'
            + f'<path d="M48 76 Q100 4 152 76" fill="none" stroke="{BRAND}" stroke-width="7" stroke-linecap="round"/>'
            + f'<rect x="36" y="74" width="18" height="30" rx="9" fill="{BRAND}" {S}/><rect x="146" y="74" width="18" height="30" rx="9" fill="{BRAND}" {S}/>'
            + f'<path d="M46 102 Q56 128 80 126" fill="none" {S}/><circle cx="84" cy="126" r="5.5" fill="{LIME}" {S}/>')


@draft("Komo", "Komodo berdasi yang percaya diri.",
       "Identitas Indonesia yang kuat dan beda dari maskot startup lain.",
       ["percaya diri", "unik", "khas Indonesia"])
def komo():
    g = "#8f9a5e"
    dark = "#6f7a45"
    return (shadow()
            + f'<path d="M136 168 Q186 170 184 134 Q174 158 138 154 Z" fill="{g}" {S}/>'
            + f'<ellipse cx="100" cy="154" rx="48" ry="28" fill="{g}" {S}/>'
            + '<ellipse cx="100" cy="162" rx="28" ry="14" fill="#e4e6c4"/>'
            + f'<rect x="34" y="58" width="132" height="70" rx="34" fill="{g}" {S}/>'
            + f'<path d="M58 62 Q76 50 92 62 M108 62 Q124 50 142 62" fill="{g}" {S}/>'
            + f'<circle cx="76" cy="78" r="11" fill="#fff" {S.replace("4", "3", 1)}/><circle cx="124" cy="78" r="11" fill="#fff" {S.replace("4", "3", 1)}/>'
            + eyes(78, 126, 79, 5, 6.5)
            + f'<circle cx="58" cy="104" r="4" fill="{dark}"/><circle cx="146" cy="100" r="5" fill="{dark}"/><circle cx="136" cy="114" r="3" fill="{dark}"/><circle cx="66" cy="70" r="3" fill="{dark}"/>'
            + f'<ellipse cx="92" cy="96" rx="2.5" ry="2" fill="{INK}"/><ellipse cx="108" cy="96" rx="2.5" ry="2" fill="{INK}"/>'
            + f'<path d="M50 108 Q100 128 150 108" fill="none" {S}/>'
            + f'<path d="M100 119 V128 L94 135 M100 128 L106 135" stroke="{CORAL}" stroke-width="4" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
            + blush(62, 138, 112, 6)
            + f'<path d="M95 132 H105 L103 138 H97 Z M97 138 H103 L108 156 L100 163 L92 156 Z" fill="{BRAND}" {S.replace("4", "3", 1)}/>'
            + f'<ellipse cx="74" cy="180" rx="12" ry="5" fill="{g}" {S}/><ellipse cx="126" cy="180" rx="12" ry="5" fill="{g}" {S}/>')


@draft("Sivi", "Lembar CV yang hidup dan memegang pensil.",
       "Cocok untuk fitur JD dan CV, juga untuk tips menulis jawaban.",
       ["rajin", "terstruktur", "membantu"])
def sivi():
    return (shadow()
            + arm("M50 128 Q34 120 30 104") + hand(30, 100, "#fff")
            + f'<path d="M50 30 H130 L156 56 V176 H50 Z" fill="#fff" {S}/>'
            + f'<path d="M130 30 V56 H156" fill="{TINT}" {S}/>'
            + f'<rect x="62" y="44" width="24" height="28" rx="4" fill="{LIME}" {S.replace("4", "3", 1)}/>'
            + f'<rect x="94" y="48" width="28" height="5" rx="2.5" fill="{BRAND}"/><rect x="94" y="60" width="20" height="5" rx="2.5" fill="#c9d1ff"/>'
            + eyes(84, 122, 104) + blush(72, 134, 120) + smile(103, 118, 10)
            + '<rect x="64" y="146" width="78" height="5" rx="2.5" fill="#c9d1ff"/><rect x="64" y="158" width="56" height="5" rx="2.5" fill="#c9d1ff"/>'
            + arm("M156 128 Q168 120 172 106")
            + f'<g transform="rotate(25 176 94)"><rect x="170" y="70" width="12" height="40" rx="2" fill="{SUN}" {S.replace("4", "3", 1)}/>'
            + f'<path d="M170 110 L176 122 L182 110 Z" fill="#fbe6c4" {S.replace("4", "3", 1)}/></g>')


@draft("Bintang", "Bintang dengan headset, simbol skor dan pencapaian.",
       "Cocok untuk momen merayakan skor di laporan dan notifikasi.",
       ["optimis", "berprestasi", "energik"])
def bintang():
    return (shadow(rx=46)
            + f'<polygon points="{star_points(100, 106, 74, 38)}" fill="{SUN}" {S}/>'
            + eyes(86, 114, 102) + blush(76, 124, 118) + smile(100, 116, 10)
            + f'<path d="M60 94 Q100 30 140 94" fill="none" stroke="{BRAND}" stroke-width="7" stroke-linecap="round"/>'
            + f'<rect x="50" y="88" width="15" height="24" rx="7.5" fill="{BRAND}" {S}/><rect x="135" y="88" width="15" height="24" rx="7.5" fill="{BRAND}" {S}/>'
            + f'<path d="M58 110 Q64 132 86 132" fill="none" {S}/><circle cx="90" cy="132" r="5.5" fill="{LIME}" {S}/>')


@draft("Mochi", "Kucing berjas yang tenang menghadapi pertanyaan sulit.",
       "Kucing sangat populer di media sosial Indonesia, jadi gampang dibagikan.",
       ["kalem", "percaya diri", "menggemaskan"])
def mochi():
    return (shadow()
            + f'<path d="M50 190 Q54 140 100 136 Q146 140 150 190 Z" fill="{BRAND}" {S}/>'
            + f'<path d="M86 138 L100 166 L114 138 Z" fill="#fff" {S}/>'
            + f'<path d="M80 140 L100 168 L70 154 Z M120 140 L100 168 L130 154 Z" fill="{BRAND_DEEP}" {S.replace("4", "3", 1)}/>'
            + f'<path d="M56 74 L58 26 L94 50 Z M144 74 L142 26 L106 50 Z" fill="#fff" {S}/>'
            + f'<path d="M64 56 L64 38 L80 50 Z M136 56 L136 38 L120 50 Z" fill="#ffb3a6"/>'
            + f'<ellipse cx="100" cy="90" rx="56" ry="48" fill="#fff" {S}/>'
            + f'<ellipse cx="74" cy="70" rx="17" ry="13" fill="{SUN}" opacity="0.8"/>'
            + eyes(80, 120, 90) + blush(68, 132, 106)
            + f'<path d="M96 100 H104 L100 105 Z" fill="{CORAL}"/>'
            + f'<path d="M90 108 Q95 114 100 108 Q105 114 110 108" fill="none" {S.replace("4", "3", 1)}/>'
            + f'<path d="M50 98 L70 102 M50 110 L70 108 M150 98 L130 102 M150 110 L130 108" stroke="{INK}" stroke-width="2" stroke-linecap="round"/>')


@draft("Robi", "Robot ramah dengan layar sebagai wajah.",
       "Langsung terbaca sebagai AI. Risikonya terasa umum karena banyak produk AI memakai robot.",
       ["pintar", "netral", "futuristik"])
def robi():
    return (shadow()
            + f'<path d="M100 40 V26" {S}/><circle cx="100" cy="20" r="8" fill="{CORAL}" {S}/>'
            + arm("M62 142 Q44 136 40 120") + hand(40, 114, TINT, 8)
            + arm("M138 142 Q152 154 156 168") + hand(157, 172, TINT, 8)
            + f'<rect x="88" y="120" width="24" height="12" fill="{INK}"/>'
            + f'<rect x="62" y="128" width="76" height="50" rx="16" fill="{BRAND}" {S}/>'
            + f'<circle cx="100" cy="152" r="9" fill="{LIME}" {S}/>'
            + f'<rect x="38" y="70" width="12" height="26" rx="5" fill="{BRAND}" {S}/><rect x="150" y="70" width="12" height="26" rx="5" fill="{BRAND}" {S}/>'
            + f'<rect x="46" y="40" width="108" height="84" rx="24" fill="{TINT}" {S}/>'
            + f'<rect x="58" y="52" width="84" height="60" rx="16" fill="{INK}"/>'
            + f'<path d="M74 84 Q82 70 90 84 M110 84 Q118 70 126 84 M88 96 Q100 106 112 96" fill="none" stroke="{LIME}" stroke-width="5" stroke-linecap="round"/>')


def svg(inner, title):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200" role="img" aria-label="{title}">{inner}</svg>'


RECOMMENDED = {"Beo", "Bubu", "Utan"}


def main():
    here = Path(__file__).parent
    (here / "svg").mkdir(exist_ok=True)
    cards = []
    for i, d in enumerate(DRAFTS, 1):
        markup = svg(d["svg"], f"Maskot {d['name']}")
        (here / "svg" / f"{i:02d}-{d['name'].lower().replace(' ', '-')}.svg").write_text(markup, encoding="utf-8")
        badge = '<span class="rec">Rekomendasi</span>' if d["name"] in RECOMMENDED else ""
        tags = "".join(f"<li>{t}</li>" for t in d["traits"])
        cards.append(f"""
      <article class="card">
        <div class="art">{markup}</div>
        <div class="meta">
          <p class="num">#{i:02d} {badge}</p>
          <h2>{d['name']}</h2>
          <p>{d['concept']}</p>
          <p class="fit">{d['fit']}</p>
          <ul>{tags}</ul>
        </div>
      </article>""")

    page = f"""<!doctype html>
<html lang="id">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Draf maskot InterviewBantu</title>
<style>
  :root {{ --ink:{INK}; --paper:#fbf8f3; --brand:{BRAND}; --lime:{LIME}; }}
  * {{ box-sizing: border-box; }}
  body {{ margin:0; font-family: system-ui, -apple-system, "Segoe UI", sans-serif; background:var(--paper); color:var(--ink); }}
  header {{ padding:40px 32px 8px; max-width:1200px; margin:0 auto; }}
  h1 {{ font-size:40px; margin:0; letter-spacing:-0.02em; }}
  header p {{ max-width:720px; color:#4d4a66; font-size:17px; line-height:1.6; }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(270px,1fr)); gap:22px; padding:24px 32px 56px; max-width:1200px; margin:0 auto; }}
  .card {{ background:#fff; border:2px solid var(--ink); border-radius:24px; box-shadow:0 6px 0 var(--ink); overflow:hidden; }}
  .art {{ background:#e7ebff; padding:18px; }}
  .card:nth-child(3n+2) .art {{ background:#fff1c9; }}
  .card:nth-child(3n) .art {{ background:#e9f7c4; }}
  .art svg {{ display:block; width:100%; height:auto; max-height:240px; }}
  .meta {{ padding:16px 20px 20px; }}
  .num {{ margin:0; font-weight:700; color:#4d4a66; font-size:14px; display:flex; gap:8px; align-items:center; }}
  .rec {{ background:var(--lime); color:var(--ink); border-radius:99px; padding:2px 10px; font-size:12px; }}
  h2 {{ margin:4px 0 6px; font-size:26px; }}
  .meta p {{ margin:6px 0; line-height:1.5; }}
  .fit {{ color:#4d4a66; font-size:15px; }}
  ul {{ list-style:none; padding:0; margin:12px 0 0; display:flex; flex-wrap:wrap; gap:6px; }}
  li {{ background:#e7ebff; color:#2639c9; font-weight:700; font-size:12px; border-radius:99px; padding:3px 10px; }}
</style>
</head>
<body>
<header>
  <h1>Draf maskot InterviewBantu</h1>
  <p>{len(DRAFTS)} draf dengan palet dan gaya garis yang sama seperti web. Pilih satu (atau gabungan dua) untuk dikembangkan: pose lain, ekspresi, versi ikon kecil, dan animasi.</p>
</header>
<main class="grid">{''.join(cards)}
</main>
</body>
</html>
"""
    (here / "index.html").write_text(page, encoding="utf-8")
    print(f"{len(DRAFTS)} draf ditulis ke {here}")


if __name__ == "__main__":
    main()
