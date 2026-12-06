"""
Extract the Embed-widget HTML out of each Google Sites page and write a clean
static site: index.html + granny.html + slope.html + motox3m.html + snow-rider-3d.html

Each Sites page carries the user-authored embed as a string inside a JS-literal,
and that string is itself HTML-entity-escaped. So we unescape twice:
  1) HTML entities  (&lt; -> <, &quot; -> ", &amp; -> &, etc.)
  2) JS string escapes (\" -> ", \n -> newline, \\ -> \, \/ -> /)

We find the embed by searching for the characteristic `&lt;` opening and then
walking forward until we see the matching close. For robustness we take the
widest slice that starts at the opening marker and ends at the first terminator
(`&lt;/html&gt;` or a long run of unescaped punctuation that ends the JS string).
"""

import html
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(ROOT, "raw")

PAGES = ["home", "granny", "slope", "motox3m", "snow-rider-3d"]

TITLES = {
    "home":          "Adryns games",
    "granny":        "Granny",
    "slope":         "Slope",
    "motox3m":       "Moto X3M",
    "snow-rider-3d": "Snow Rider 3D",
}


def js_string_unescape(s: str) -> str:
    """Decode a JS string literal's backslash escapes."""
    out = []
    i = 0
    while i < len(s):
        c = s[i]
        if c == "\\" and i + 1 < len(s):
            n = s[i + 1]
            if n == "n":
                out.append("\n"); i += 2
            elif n == "r":
                out.append("\r"); i += 2
            elif n == "t":
                out.append("\t"); i += 2
            elif n == '"':
                out.append('"'); i += 2
            elif n == "'":
                out.append("'"); i += 2
            elif n == "/":
                out.append("/"); i += 2
            elif n == "\\":
                out.append("\\"); i += 2
            elif n == "u" and i + 5 < len(s):
                try:
                    out.append(chr(int(s[i + 2:i + 6], 16)))
                    i += 6
                except ValueError:
                    out.append(c); i += 1
            elif n == "x" and i + 3 < len(s):
                try:
                    out.append(chr(int(s[i + 2:i + 4], 16)))
                    i += 4
                except ValueError:
                    out.append(c); i += 1
            else:
                out.append(n); i += 2
        else:
            out.append(c); i += 1
    return "".join(out)


def extract_embed(raw: str) -> str | None:
    """Pull the embed HTML out of the raw Sites page source."""
    # The embed string starts with a double-escaped opening tag, e.g.
    #   \"&lt;!DOCTYPE html&gt;...\"  or  \"&lt;iframe ...&gt;\"
    # We search for the earliest viable opener.
    starts = []
    for marker in ("&lt;!DOCTYPE", "&lt;html", "&lt;iframe"):
        idx = raw.find(marker)
        if idx != -1:
            starts.append((idx, marker))
    if not starts:
        return None
    starts.sort()
    start_idx, start_marker = starts[0]

    # Walk backwards to the quote that opens the JS string that holds this blob.
    # The JS source has something like: ..."..."&lt;!DOCTYPE...&lt;/html&gt;"...
    # Backing up to the nearest unescaped `"` gives us the string boundary.
    s = start_idx
    while s > 0:
        if raw[s - 1] == '"' and (s < 2 or raw[s - 2] != "\\"):
            break
        s -= 1

    # Walk forward to the matching unescaped closing `"`.
    e = start_idx
    while e < len(raw):
        if raw[e] == '"' and raw[e - 1] != "\\":
            break
        e += 1

    js_literal = raw[s:e]
    # Step 1: JS string unescape (handles \" \n \/ \\ etc.)
    stage1 = js_string_unescape(js_literal)
    # Step 2: HTML entity decode (handles &lt; &gt; &quot; &amp; &#39; etc.)
    stage2 = html.unescape(stage1)
    return stage2


NAV_HTML = """
<nav class="agnav">
  <a href="index.html" class="agnav-brand">Adryn's Games</a>
  <ul class="agnav-links">
    <li><a href="index.html">Home</a></li>
    <li><a href="granny.html">Granny</a></li>
    <li><a href="slope.html">Slope</a></li>
    <li><a href="motox3m.html">Moto X3M</a></li>
    <li><a href="snow-rider-3d.html">Snow Rider 3D</a></li>
  </ul>
</nav>
""".strip()

SHARED_CSS = """
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; background: #0f1115; color: #e6e6e6;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto,
  Helvetica, Arial, sans-serif; }
a { color: #8ab4ff; text-decoration: none; }
a:hover { text-decoration: underline; }

.agnav { display: flex; align-items: center; gap: 24px;
  padding: 14px 24px; background: #15181f;
  border-bottom: 1px solid #262a33;
  position: sticky; top: 0; z-index: 50; }
.agnav-brand { font-weight: 700; font-size: 18px; color: #fff; }
.agnav-links { list-style: none; display: flex; gap: 18px;
  margin: 0; padding: 0; flex-wrap: wrap; }
.agnav-links a { color: #cfd2d8; font-size: 15px; }
.agnav-links a:hover { color: #fff; }

main { max-width: 1100px; margin: 0 auto; padding: 24px; }
h1 { margin-top: 0; font-weight: 700; letter-spacing: -0.3px; }

/* Home tiles */
.tiles { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  gap: 16px; margin-top: 20px; }
.tile { background: #1a1e27; border: 1px solid #262a33; border-radius: 12px;
  padding: 18px; transition: transform 0.12s, border-color 0.12s; display: block; }
.tile:hover { transform: translateY(-2px); border-color: #3a4152;
  text-decoration: none; }
.tile h2 { margin: 0 0 6px; font-size: 20px; color: #fff; }
.tile p { margin: 0; color: #9aa0ab; font-size: 14px; }

/* Game frame wrapper */
.gameframe { background: #000; border-radius: 10px; overflow: hidden;
  border: 1px solid #262a33; margin-top: 16px; }
.gameframe iframe { display: block; width: 100%; height: 720px;
  border: 0; background: #000; }

footer { text-align: center; padding: 20px; color: #6b7080; font-size: 12px; }
""".strip()


def wrap_page(title: str, body_html: str, extra_head: str = "") -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} - Adryn's Games</title>
<style>{SHARED_CSS}</style>
{extra_head}
</head>
<body>
{NAV_HTML}
<main>
{body_html}
</main>
<footer>Adryn's Games</footer>
</body>
</html>
"""


def build_home() -> str:
    tiles = []
    entries = [
        ("granny.html",        "Granny",         "Horror survival."),
        ("slope.html",         "Slope",          "Endless neon ball runner."),
        ("motox3m.html",       "Moto X3M",       "Stunt-bike physics racing."),
        ("snow-rider-3d.html", "Snow Rider 3D",  "Downhill sled dodger."),
    ]
    for href, name, desc in entries:
        tiles.append(
            f'<a class="tile" href="{href}"><h2>{html.escape(name)}</h2>'
            f'<p>{html.escape(desc)}</p></a>'
        )
    body = (
        '<h1>Adryn\'s Games</h1>'
        '<p style="color:#9aa0ab;max-width:640px;">'
        'Pick a game. Everything runs right here in the browser.</p>'
        '<div class="tiles">' + "".join(tiles) + '</div>'
    )
    return wrap_page("Home", body)


def build_game(slug: str) -> str:
    raw_path = os.path.join(RAW, f"{slug}.html")
    with open(raw_path, "r", encoding="utf-8", errors="replace") as f:
        raw = f.read()
    embed = extract_embed(raw)
    if not embed:
        body = (
            f"<h1>{html.escape(TITLES[slug])}</h1>"
            "<p style='color:#c77'>Embed could not be extracted from the "
            "source page.</p>"
        )
        return wrap_page(TITLES[slug], body)

    # If the embed is a full HTML document, host it in an iframe via srcdoc
    # so it keeps its own <head>/<script>/<style> scope. Else, inline it.
    looks_like_document = bool(
        re.search(r"<!DOCTYPE|<html\b", embed, re.IGNORECASE)
    )
    if looks_like_document:
        safe = embed.replace("&", "&amp;").replace('"', "&quot;")
        body = (
            f"<h1>{html.escape(TITLES[slug])}</h1>"
            f'<div class="gameframe">'
            f'<iframe srcdoc="{safe}" allow="autoplay; fullscreen; gamepad; '
            f'pointer-lock" allowfullscreen></iframe>'
            f'</div>'
        )
    else:
        body = (
            f"<h1>{html.escape(TITLES[slug])}</h1>"
            f'<div class="gameframe">{embed}</div>'
        )
    return wrap_page(TITLES[slug], body)


def main():
    out_home = os.path.join(ROOT, "index.html")
    with open(out_home, "w", encoding="utf-8") as f:
        f.write(build_home())
    print(f"wrote {out_home}")

    for slug in PAGES:
        if slug == "home":
            continue
        out = os.path.join(ROOT, f"{slug}.html")
        page_html = build_game(slug)
        with open(out, "w", encoding="utf-8") as f:
            f.write(page_html)
        size = os.path.getsize(out)
        print(f"wrote {out} ({size} bytes)")


if __name__ == "__main__":
    main()
