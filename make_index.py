"""Rebuild index.html from the game files in the class folders.

Run from this folder after adding or renaming games:
    python3 make_thumbs.py   (makes previews for new games)
    python3 make_index.py
"""
import html
import os
import re
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
CLASSES = ["Nursery", "Pre-K", "K1", "K2", "K3"]
INTERNATIONAL_MONTH_WEEK = 12  # it filled Weeks 10 to 12


def title_of(path):
    with open(path, encoding="utf-8", errors="ignore") as f:
        head = f.read(200_000)
    m = re.search(r"<title>(.*?)</title>", head, re.S | re.I)
    t = html.unescape(m.group(1)).strip() if m else ""
    t = t.replace("​", "").strip()
    if not t or "__" in t or "{{" in t:
        t = os.path.splitext(os.path.basename(path))[0].replace("_", " ")
    return t


def nice_name(fname):
    return os.path.splitext(fname)[0].replace("_", " ").replace("-", " ")


def thumb_of(href):
    t = "thumbs/" + os.path.splitext(href)[0] + ".webp"
    return t if os.path.exists(os.path.join(HERE, t)) else ""


def card(name, title, href):
    t = thumb_of(href)
    img = (f'<img class="thumb" src="{html.escape(t)}" alt="" loading="lazy" width="480" height="270">'
           if t else '<span class="thumb none"></span>')
    return (f'<a class="card" href="{html.escape(href)}">{img}<span class="text"><span class="name">{html.escape(name)}</span>'
            f'<span class="sub">{html.escape(title)}</span></span></a>')


def section_label(rel):
    parts = rel.split("/")
    if parts[0].startswith("Week-"):
        return "Week " + str(int(parts[0][5:]))
    if parts[0] == "International-Month":
        return "International Month · " + parts[1].replace("_", " ")
    return parts[0].replace("-", " ")


def section_key(rel):
    """Newest week first."""
    parts = rel.split("/")
    if parts[0].startswith("Week-"):
        return (0, -int(parts[0][5:]), "")
    if parts[0] == "International-Month":
        return (0, -INTERNATIONAL_MONTH_WEEK, parts[1])
    return (1, 0, parts[0])


def added_times():
    """When each game was first committed, so the newest can be listed first."""
    out = subprocess.run(
        ["git", "-c", "core.quotePath=false", "log", "--no-renames", "--diff-filter=A",
         "--name-only", "--format=@%ct"],
        cwd=HERE, capture_output=True, text=True, check=True).stdout
    times, when = {}, 0
    for line in out.splitlines():
        if line.startswith("@"):
            when = int(line[1:])
        elif line:
            times.setdefault(line, when)
    return times


def collect():
    data = {}
    added = added_times()
    for cls in CLASSES:
        base = os.path.join(HERE, cls)
        if not os.path.isdir(base):
            continue
        sections = {}
        for root, dirs, files in os.walk(base):
            dirs[:] = sorted(d for d in dirs if d != "assets" and not d.startswith("."))
            for f in sorted(files):
                if not f.lower().endswith(".html"):
                    continue
                full = os.path.join(root, f)
                rel_in_class = os.path.relpath(root, base).replace(os.sep, "/")
                if rel_in_class == ".":
                    continue
                href = os.path.relpath(full, HERE).replace(os.sep, "/")
                sections.setdefault(rel_in_class.split("/")[0] if not rel_in_class.startswith("International-Month") else "/".join(rel_in_class.split("/")[:2]), []).append(
                    (nice_name(f), title_of(full), href)
                )
        for games in sections.values():
            # Newest first; games not committed yet count as newest. Ties stay A to Z.
            games.sort(key=lambda g: -added.get(g[2], float("inf")))
        if sections:
            data[cls] = sorted(sections.items(), key=lambda kv: section_key(kv[0]))
    return data


def build(data):
    tabs, panels = [], []
    for i, (cls, sections) in enumerate(data.items()):
        count = sum(len(g) for _, g in sections)
        tabs.append(
            f'<button class="tab" role="tab" data-cls="{cls}" aria-selected="{"true" if i == 0 else "false"}">'
            f'{cls} <span class="count">{count}</span></button>'
        )
        secs = []
        for key, games in sections:
            cards = "".join(card(name, title, href) for name, title, href in games)
            secs.append(f'<section><h2>{html.escape(section_label(key))}</h2><div class="grid">{cards}</div></section>')
        panels.append(f'<div class="panel" data-cls="{cls}"{"" if i == 0 else " hidden"}>{"".join(secs)}</div>')
    return TEMPLATE.replace("%TABS%", "".join(tabs)).replace("%PANELS%", "".join(panels))


TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>Classroom Games</title>
<style>
:root{--bg:#fbf8f3;--surface:#fff;--ink:#1f2430;--muted:#5d6475;--line:#e6e0d6;--accent:#d9572b;--accent-ink:#fff;--hover:#fff3ec}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#15171c;--surface:#1e2128;--ink:#eef0f4;--muted:#a3a9b7;--line:#2e323b;--accent:#ff8a5c;--accent-ink:#15171c;--hover:#2a2420}}
:root[data-theme="dark"]{--bg:#15171c;--surface:#1e2128;--ink:#eef0f4;--muted:#a3a9b7;--line:#2e323b;--accent:#ff8a5c;--accent-ink:#15171c;--hover:#2a2420}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif}
header{padding:28px 16px 8px;max-width:1100px;margin:0 auto}
h1{margin:0 0 4px;font-size:clamp(26px,4vw,36px);letter-spacing:-.01em}
header p{margin:0;color:var(--muted)}
nav{position:sticky;top:0;z-index:2;background:var(--bg);border-bottom:1px solid var(--line)}
.tabs{display:flex;gap:8px;max-width:1100px;margin:0 auto;padding:12px 16px;overflow-x:auto}
.tab{font:inherit;font-weight:600;font-size:18px;padding:10px 20px;border-radius:999px;border:1px solid var(--line);background:var(--surface);color:var(--ink);cursor:pointer;white-space:nowrap}
.tab[aria-selected="true"]{background:var(--accent);border-color:var(--accent);color:var(--accent-ink)}
.count{font-weight:400;opacity:.75;font-size:15px}
main{max-width:1100px;margin:0 auto;padding:8px 16px 48px}
h2{font-size:20px;margin:28px 0 10px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:14px}
.card{display:flex;flex-direction:column;overflow:hidden;border:1px solid var(--line);border-radius:14px;background:var(--surface);color:inherit;text-decoration:none;transition:background .15s,border-color .15s,transform .15s}
.card:hover{transform:translateY(-2px)}
.thumb{display:block;width:100%;height:auto;aspect-ratio:16/9;object-fit:cover;border-bottom:1px solid var(--line);background:var(--line)}
.text{display:flex;flex-direction:column;gap:4px;padding:12px 14px 14px}
.card:hover,.card:focus-visible{background:var(--hover);border-color:var(--accent);outline:none}
.name{font-weight:650;font-size:17px}
.sub{color:var(--muted);font-size:14px}
</style>
</head>
<body>
<header><h1>Classroom Games</h1><p>Tap a game to open it. Every game works full screen on the classroom TV.</p></header>
<nav><div class="tabs" role="tablist">%TABS%</div></nav>
<main>%PANELS%</main>
<script>
(function(){
  var tabs=document.querySelectorAll('.tab'),panels=document.querySelectorAll('.panel');
  function show(cls){
    tabs.forEach(function(t){t.setAttribute('aria-selected',t.dataset.cls===cls?'true':'false')});
    panels.forEach(function(p){p.hidden=p.dataset.cls!==cls});
    try{localStorage.setItem('cls',cls)}catch(e){}
  }
  tabs.forEach(function(t){t.addEventListener('click',function(){show(t.dataset.cls)})});
  var saved=null;try{saved=localStorage.getItem('cls')}catch(e){}
  if(saved&&document.querySelector('.tab[data-cls="'+saved+'"]'))show(saved);
})();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    data = collect()
    with open(os.path.join(HERE, "index.html"), "w", encoding="utf-8") as f:
        f.write(build(data))
    print("index.html:", {k: sum(len(g) for _, g in v) for k, v in data.items()})
