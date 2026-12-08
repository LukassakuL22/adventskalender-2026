#!/usr/bin/env python3
"""
Erzeugt docs/questions.js und docs/solutions.js aus private/fragen.md.

Nur freigegebene Fragen und Lösungen kommen in die öffentlichen Dateien:
  - Fragen bis "heute + 2 Tage" (Berliner Datum). So sind die Türchen rechtzeitig da, auch für Australien.
  - Lösungen nur für Tage VOR dem heutigen Tag (Berliner Datum).

Benutzung:
  python3 tools/publish.py                  normal, nach dem Berliner Datum
  python3 tools/publish.py --check          nur prüfen, nichts schreiben
  python3 tools/publish.py --through 10     Fragen bis Tag 10 veröffentlichen
  python3 tools/publish.py --solutions-through 4   Lösungen bis Tag 4 veröffentlichen
  python3 tools/publish.py --all            ALLE Fragen (nur für lokale Vorschau, nicht pushen!)
Nur die Python-Standardbibliothek wird gebraucht (Python 3.9 oder neuer).
"""
import argparse, datetime, json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
MASTER = ROOT / "private" / "fragen.md"
CONFIG = ROOT / "docs" / "config.js"
OUT_Q = ROOT / "docs" / "questions.js"
OUT_S = ROOT / "docs" / "solutions.js"
MEDIA_SRC = ROOT / "private" / "medien"   # Audio/Video liegen privat ...
MEDIA_OUT = ROOT / "docs" / "media"       # ... und werden erst mit ihrer Frage hierher kopiert
YEAR = 2026
TYPES = {"zahl": "number", "zeit": "time", "text": "text", "wahl": "choice", "zuordnung": "match"}
LIST_KEYS = ("optionen", "eintraege")


def berlin_today():
    try:
        from zoneinfo import ZoneInfo
        return datetime.datetime.now(ZoneInfo("Europe/Berlin")).date()
    except Exception:
        return datetime.date.today()


def default_limits(today=None):
    today = today or berlin_today()
    if today.year < YEAR or (today.year == YEAR and today.month < 12):
        return 2, 0
    if today.year > YEAR or today.day > 24:
        return 24, 24
    return min(24, today.day + 2), max(0, today.day - 1)


def parse_master(text):
    records, cur, key = {}, None, None
    for raw in text.splitlines():
        m = re.match(r"^# Tag (\d+)\s*$", raw)
        if m:
            cur = {"_day": int(m.group(1)), "optionen": [], "eintraege": []}
            records[cur["_day"]] = cur
            key = None
            continue
        if raw.startswith("# ") and cur is not None:   # anderer Abschnitt, z. B. ERSATZFRAGEN
            cur = None
            continue
        if cur is None:
            continue
        if raw.startswith("- ") and key in LIST_KEYS:
            cur[key].append(raw[2:].strip())
            continue
        if raw.startswith("  ") and key and key not in LIST_KEYS:
            cur[key] = (cur[key] + " " + raw.strip()).strip()
            continue
        m = re.match(r"^([A-Za-zäöüÄÖÜß]+):\s*(.*)$", raw)
        if m:
            key = m.group(1).lower()
            if key not in LIST_KEYS:
                cur[key] = m.group(2).strip()
            continue
    return records


def team_names():
    if not CONFIG.exists():
        return []
    return re.findall(r'name:\s*"(Team [^"]+)"', CONFIG.read_text(encoding="utf-8"))


def build(records, through, sol_through, warn):
    teams = team_names()
    questions, solutions = {}, {}
    for day in sorted(records):
        r = records[day]
        if not 1 <= day <= 24:
            warn(f"Tag {day}: gibt es nicht (1 bis 24).")
            continue
        if r.get("status", "").lower() == "offen":
            continue
        if not r.get("frage") or not r.get("question"):
            warn(f"Tag {day}: 'frage' und 'question' fehlen, Tag wird übersprungen.")
            continue
        typ = r.get("typ", "wahl" if r["optionen"] else "text").lower()
        if typ not in TYPES:
            warn(f"Tag {day}: unbekannter typ '{typ}' (erlaubt: zahl, zeit, text, wahl, zuordnung).")
            typ = "text"
        q = {"de": r["frage"], "en": r["question"], "input": TYPES[typ]}
        if r.get("hinweis"): q["noteDe"] = r["hinweis"]
        if r.get("note"): q["noteEn"] = r["note"]
        if r.get("bild"): q["image"] = r["bild"]
        audio = [x.strip() for x in r.get("audio", "").split(",") if x.strip()]
        if audio: q["audio"] = ["media/" + x for x in audio]
        videos = [x.strip() for x in r.get("video", "").split(",") if x.strip()]
        if videos: q["video"] = ["media/" + x for x in videos]
        for f in audio + videos:
            if not (MEDIA_SRC / f).is_file():
                warn(f"Tag {day}: Mediendatei private/medien/{f} fehlt.")
        if r.get("autor"):
            q["author"] = r["autor"]
            if teams and r["autor"] not in teams:
                warn(f"Tag {day}: autor '{r['autor']}' passt zu keinem Team in config.js ({', '.join(teams)}).")
        if r.get("fragesteller"):
            q["askers"] = [x.strip() for x in r["fragesteller"].split(",") if x.strip()]
        if typ == "zuordnung":
            items = []
            for line in r["eintraege"]:
                f = [x.strip() for x in line.split("|")] + [""] * 5
                items.append({"de": f[0], "en": f[1] or f[0], "descDe": f[2], "descEn": f[3], "image": f[4]})
            q["items"] = items
            q["options"] = [{"de": d.strip(), "en": (e.strip() or d.strip())} for d, _, e in (o.partition("|") for o in r["optionen"])]
            if len(items) < 2 or len(q["options"]) < 2:
                warn(f"Tag {day}: typ 'zuordnung' braucht eintraege und optionen.")
        if typ == "wahl":
            opts = []
            for line in r["optionen"]:
                de, _, en = [x.strip() for x in line.partition("|")]
                opts.append({"de": de, "en": en or de})
            if len(opts) < 2:
                warn(f"Tag {day}: typ 'wahl' braucht mindestens 2 optionen.")
            q["options"] = opts
        if day <= through:
            questions[day] = q
        if day <= sol_through and r.get("loesung"):
            s = {"de": r["loesung"], "en": r.get("solution", "")}
            if r.get("punkte"):
                s["winners"] = [x.strip() for x in r["punkte"].split(",") if x.strip()]
            solutions[day] = s
        elif day <= sol_through:
            warn(f"Tag {day}: keine 'loesung' vorhanden, Lösung wird nicht veröffentlicht.")
    return questions, solutions


def js(name, data, header):
    body = json.dumps({str(k): v for k, v in data.items()}, ensure_ascii=False, indent=2)
    return f"/* {header} */\nvar {name} = {body};\n"


def render(through, sol_through, warn=print):
    records = parse_master(MASTER.read_text(encoding="utf-8"))
    questions, solutions = build(records, through, sol_through, warn)
    head = "AUTOMATISCH ERZEUGT von tools/publish.py aus private/fragen.md. Nicht von Hand ändern."
    return js("QUESTIONS", questions, head), js("SOLUTIONS", solutions, head), questions, solutions


def sync_media(questions):
    """Kopiert nur die Medien veröffentlichter Fragen nach docs/media und entfernt alle anderen."""
    import shutil
    wanted = set()
    for q in questions.values():
        for src in q.get("audio", []) + q.get("video", []):
            wanted.add(src.split("/", 1)[1])
    MEDIA_OUT.mkdir(exist_ok=True)
    for f in MEDIA_OUT.iterdir():
        if f.is_file() and f.name not in wanted:
            f.unlink()
            print(f"Medien entfernt: docs/media/{f.name}")
    for name in sorted(wanted):
        src, dst = MEDIA_SRC / name, MEDIA_OUT / name
        if src.is_file() and (not dst.exists() or dst.stat().st_size != src.stat().st_size):
            shutil.copyfile(src, dst)
            print(f"Medien veröffentlicht: docs/media/{name}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--through", type=int)
    ap.add_argument("--solutions-through", type=int)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    t, s = default_limits()
    if a.all: t = 24
    if a.through is not None: t = a.through
    if a.solutions_through is not None: s = a.solutions_through
    warnings = []
    q_js, s_js, qs, ss = render(t, s, warnings.append)
    print(f"Fragen veröffentlicht für Tag: {', '.join(map(str, qs)) or 'keine'}")
    print(f"Lösungen veröffentlicht für Tag: {', '.join(map(str, ss)) or 'keine'}")
    for w in warnings:
        print("WARNUNG:", w)
    if a.check:
        print("Prüfung fertig, nichts geschrieben.")
        return
    OUT_Q.write_text(q_js, encoding="utf-8")
    OUT_S.write_text(s_js, encoding="utf-8")
    print("docs/questions.js und docs/solutions.js geschrieben.")
    sync_media(qs)
    if a.all:
        print("ACHTUNG: --all ist nur für die lokale Vorschau. Vor dem Pushen bitte normal 'python3 tools/publish.py' ausführen.")


if __name__ == "__main__":
    main()
