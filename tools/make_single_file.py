#!/usr/bin/env python3
"""
Packt die Seite in EINE HTML-Datei (zum Ausprobieren oder zum Verschicken).

  python3 tools/make_single_file.py                 Stand wie veröffentlicht (docs/questions.js usw.)
  python3 tools/make_single_file.py --all --preview ALLE Fragen und Vorschau-Modus (alle Türchen offen)

Ergebnis: adventskalender_einzeldatei.html im Projektordner (wird nicht gepusht).
"""
import argparse, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import publish

ROOT = publish.ROOT
ap = argparse.ArgumentParser()
ap.add_argument("--all", action="store_true", help="alle Fragen aus private/fragen.md verwenden")
ap.add_argument("--preview", action="store_true", help="Vorschau-Modus fest einschalten")
ap.add_argument("--out", default=str(ROOT / "adventskalender_einzeldatei.html"))
a = ap.parse_args()

html = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
read = lambda n: (ROOT / "docs" / n).read_text(encoding="utf-8")
if a.all:
    q_js, s_js, _, _ = publish.render(24, 0)
else:
    q_js, s_js = read("questions.js"), read("solutions.js")
parts = [read("config.js"), read("scores.js"), read("photos.js"), q_js, s_js]
inline = "<script>\n" + ("window.FORCE_PREVIEW = true;\n" if a.preview else "") + "\n".join(parts).replace("</script", "<\\/script") + "\n</script>\n"
pattern = re.compile(r"<script>\n/\* Einstellungen, Punktestand.*?</script>\n", re.S)
assert pattern.search(html), "Lade-Block in docs/index.html nicht gefunden"
html = pattern.sub(lambda m: inline, html, count=1)
pathlib.Path(a.out).write_text(html, encoding="utf-8")
print("geschrieben:", a.out)

# Audio/Video der Fragen neben die Datei kopieren (Ordner media/), damit die Vorschau sie abspielen kann
import json, shutil
names = set(re.findall(r'"media/([^"]+)"', q_js))
out_media = pathlib.Path(a.out).resolve().parent / "media"
if names and out_media != publish.MEDIA_OUT.resolve():
    out_media.mkdir(exist_ok=True)
    for n in sorted(names):
        if (publish.MEDIA_SRC / n).is_file():
            shutil.copyfile(publish.MEDIA_SRC / n, out_media / n)
    print(f"{len(names)} Mediendateien kopiert nach:", out_media)
