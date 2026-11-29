"""Builds the two GrinReach backend pages from their templates.
Run from the submission folder: python3 "Analysis/Build Backend.py"
Reads  Backend/Pages/register.html, admin.html (templates) and rf.css
       Backend/Source/core.js, demo.js, context.js (the same files the Worker runs)
Writes Backend/Build/register.html and admin.html: each page carries the real validation, screening and
       country table inline, so the demo in a browser runs exactly the server's code.
A deploy step (Analysis/Deploy Backend.py) fills in the site's public sign-in settings and copies the files into the website."""
import re, pathlib

src = pathlib.Path("Backend/Source")
pages = pathlib.Path("Backend/Pages")
out = pathlib.Path("Backend/Build")
out.mkdir(exist_ok=True)

NAME = re.compile(r"^export\s+(?:async\s+)?(?:const|function)\s+([A-Za-z0-9_]+)", re.M)
def strip(text):
    return re.sub(r"^export\s+(async\s+)?(const|function|let)\s", lambda m: (m.group(1) or "") + m.group(2) + " ", text, flags=re.M)

ctx = (src / "context.js").read_text()
core = (src / "core.js").read_text()
demo = (src / "demo.js").read_text().replace("import { SECTORS } from './core.js'\n", "")
pilot = (src / "pilot.js").read_text()
names = sorted(set(NAME.findall(ctx) + NAME.findall(core) + NAME.findall(demo) + NAME.findall(pilot)))
bare = ["validate", "process", "dedupeKey", "summarise", "toCsv", "nextStates", "demoInputs", "COUNTRIES", "SECTORS", "NEEDS", "POWER",
        "STATUSES", "RULES", "WEIGHTS", "TIERS", "THRESHOLDS", "RULES_VERSION", "MIN_COMPLETENESS", "CONSENT_VERSION",
        "EMISSION_KG_PER_LITRE", "pilotResult", "validateFollowup", "followupResult", "summarisePilot"]
assert all(n in names for n in bare), [n for n in bare if n not in names]
inline = ("const RF = (function () {\n" + strip(ctx) + "\n" + strip(core) + "\n" + strip(demo) + "\n" + strip(pilot) + "\nreturn { " + ", ".join(names) + " }\n})()\n"
          "const { " + ", ".join(bare) + " } = RF\n")
assert "</script" not in inline.lower()

css = (pages / "rf.css").read_text()
for name in ["register.html", "admin.html", "start.html", "home.html"]:
    f = pages / name
    if not f.exists():
        continue
    html = f.read_text().replace("/*RF_CSS*/", css).replace("/*RF_CORE*/", inline)
    (out / name).write_text(html)
    print("Wrote", out / name, len(html), "bytes")
