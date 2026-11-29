"""Copies only the files meant for the public repository into an empty folder.
Run from the submission folder: python3 "Analysis/Make Public Repo.py" <empty output folder>

Left out on purpose (private notes, organiser material and restricted data):
  - knowledge/, CLAUDE.md, assets/, practice-pack/ (Somidee's working notes and the event poster)
  - Brief/ and the five Health files in Data/Raw/ (organiser material for a track that was not chosen)
  - the Findex microdata (World Bank terms bar redistribution; .gitignore blocks it)
  - Dashboard/index.html (older build) and 'Artifact Page.html' (private-preview wrapper)
  - Project Plan.md and the old submission README (internal)
"""
import sys, shutil, pathlib
args = [a for a in sys.argv[1:] if not a.startswith("--")]
with_findex = "--with-findex-files" in sys.argv
if len(args) != 1:
    sys.exit(__doc__)
out = pathlib.Path(args[0])
if out.exists() and any(out.iterdir()):
    sys.exit("Output folder must be empty")
out.mkdir(parents=True, exist_ok=True)
# By default the Findex country file, glossary, questionnaire and codebook are NOT copied: their redistribution terms
# were not confirmed. Pass --with-findex-files once that is settled. The README tells readers where to download them.
KEEP = [
    "Analysis", "Data/Clean", "Data/Raw/Finance/World Bank Indicators",
    "Dashboard/Data", "Dashboard/Site/src", "Dashboard/Site/Favicon", "Backend",
    "Dashboard/Site/index.html", "Dashboard/Site/Website Page.html",
    "Report/Impact Assessment.md", "Report/Impact Assessment.docx", "Report/Impact Assessment.pdf",
    "requirements.txt", "LICENSE", "Deck/GrinReach Pitch Deck.pdf",
]
if with_findex:
    KEEP += ["Data/Raw/Finance/GlobalFindexDatabase2025.csv", "Data/Raw/Finance/GlobalFindex2025 Glossary.xlsx",
             "Data/Raw/Finance/Global Findex 2025 Questionnaire.pdf", "Data/Raw/Finance/Global Findex 2025 Microdata Codebook.pdf"]
n = 0
for k in KEEP:
    src = pathlib.Path(k)
    if src.is_dir():
        for f in src.rglob("*"):
            if f.is_file() and "__pycache__" not in f.parts:
                d = out / f; d.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(f, d); n += 1
    else:
        d = out / src; d.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(src, d); n += 1
shutil.copy2("Public README.md", out / "README.md"); n += 1
(out / ".gitignore").write_text("""# World Bank terms bar redistribution of the Findex microdata. Keep it out of the repository.
Data/Raw/Microdata/
*WLD_2024_FINDEX*
findex_microdata*
*.dta
__pycache__/
.DS_Store
node_modules/
""")
n += 1
print(f"Copied {n} files to {out}")
