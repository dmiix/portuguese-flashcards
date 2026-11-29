#!/usr/bin/env python3
"""Build the GitHub Pages site from local flashcard folders.

For every deck in decks.json: read the card data from <source>/Flashcards.html
(made by make_cards.py), copy <source>/audio/*.mp3, and write
<slug>/index.html (Mac version with sync) and <slug>/mobile.html (touch version).
Also writes the home page index.html.

Usage: python3 -I _build/build.py      (run from anywhere)
"""
import html, json, re, shutil
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent
BUILD = SITE / "_build"
decks = json.loads((SITE / "decks.json").read_text(encoding="utf-8"))
templates = {name: (BUILD / f"{tpl}.html").read_text(encoding="utf-8")
             for name, tpl in (("index.html", "desktop"), ("mobile.html", "mobile"))}
# word popup (select text -> listen + translate); single source shared with the local episode decks
WORDPOP = (SITE.parent / "77-Portuguese Lab" / "_tools" / "wordpop.html").read_text(encoding="utf-8")
templates = {k: v.replace("<!--WORDPOP-->", WORDPOP) for k, v in templates.items()}

rows = []
for d in decks:
    src = (SITE / d["source"]).resolve()
    page = (src / "Flashcards.html").read_text(encoding="utf-8")
    m = re.search(r"^const cards = (\[.*\]);$", page, re.M)
    if not m:
        raise SystemExit(f"no card data in {src}/Flashcards.html")
    cards = json.loads(m.group(1))
    out = SITE / d["slug"]
    (out / "audio").mkdir(parents=True, exist_ok=True)
    wanted = {Path(c["a"]).name for c in cards}
    for f in (out / "audio").glob("*.mp3"):
        if f.name not in wanted:
            f.unlink()
    for name in wanted:
        if not (out / "audio" / name).exists():
            shutil.copy2(src / "audio" / name, out / "audio" / name)
    # word recordings for the select-a-word popup (made by _tools/make_words.py)
    if (src / "audio" / "w").is_dir():
        (out / "audio" / "w").mkdir(exist_ok=True)
        srcw = {f.name for f in (src / "audio" / "w").glob("*.mp3")}
        for f in (out / "audio" / "w").glob("*.mp3"):
            if f.name not in srcw: f.unlink()
        for name in srcw:
            if not (out / "audio" / "w" / name).exists():
                shutil.copy2(src / "audio" / "w" / name, out / "audio" / "w" / name)
    for fname, tpl in templates.items():
        text = (tpl.replace("__TITLE__", html.escape(d["title"]))
                   .replace("__HEADING__", html.escape(d["title"]))
                   .replace("__EYEBROW__", html.escape(d.get("eyebrow", "Portuguese · Flashcards")))
                   .replace("__DECK__", d["slug"])
                   .replace("__DATA__", json.dumps(cards, ensure_ascii=False)))
        (out / fname).write_text(text, encoding="utf-8")
    sections = list(dict.fromkeys(c["s"] for c in cards))
    rows.append((d, len(cards), sections))
    print(f"{d['slug']}: {len(cards)} cards")

GROUP_ORDER = ["Portuguese Lab", "Verb tenses · episode 030 verbs", "Verbs", "Vocabulary"]   # others follow in order of first appearance

def default_group(slug):
    return "Portuguese Lab" if slug.startswith("pl-") else "Verbs" if slug.startswith("verbs") else "Vocabulary"

def subtitle(n, secs):
    shown = " · ".join(secs[:3]) + (f" · +{len(secs) - 3} more" if len(secs) > 3 else "")
    return f"{n} cards · {shown}"

groups = {}
for d, n, secs in rows:
    groups.setdefault(d.get("group") or default_group(d["slug"]), []).append((d, n, secs))
order = [g for g in GROUP_ORDER if g in groups] + [g for g in groups if g not in GROUP_ORDER]

def deck_li(d, n, secs):
    return f'''      <li class="deck" data-deck="{d['slug']}" data-total="{n}">
        <div><h2>{html.escape(d['title'])}</h2><p>{html.escape(subtitle(n, secs))}</p><p class="known"></p></div>
        <div class="links"><a class="btn primary" data-mobile href="{d['slug']}/mobile.html">Touch</a><a class="btn" data-desktop href="{d['slug']}/">Mac</a></div>
      </li>'''

items = "\n".join(
    f'''  <details class="group" data-group="{html.escape(g)}" open>
    <summary><span class="gname">{html.escape(g)}</span><span class="gcount">{len(groups[g])} deck{"s" if len(groups[g]) != 1 else ""}</span></summary>
    <ul>
{chr(10).join(deck_li(*r) for r in groups[g])}
    </ul>
  </details>''' for g in order)
home = (BUILD / "home.html").read_text(encoding="utf-8").replace("__DECKS__", items)
(SITE / "index.html").write_text(home, encoding="utf-8")
print("index.html written")
