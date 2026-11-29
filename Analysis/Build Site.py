"""Builds the GrinReach site from Dashboard/Site/src/app.html and the data tables in Dashboard/Data/.
Run from the submission folder: python3 "Analysis/Build Site.py"
Writes:
  Dashboard/Site/index.html       full standalone page, for thesomidee.com/grinreach
  Dashboard/Site/Artifact Page.html   the same app without the document wrapper, for a private preview link
  Dashboard/Site/Website Page.html    public version for thesomidee.com/grinreach (organiser not named, noindex)"""
import json,re
src=open("Dashboard/Site/src/app.html").read()
data={k:json.load(open(f"Dashboard/Data/{k}.json"))["rows"] for k in ["kpis","income_groups","regions","gaps","countries","models","drivers","pressure","quadrants","ablation","correlation","controls","readiness","readiness_groups","entry","whatif","person_models","person_lift","person_importance","person_profiles","person_resource","person_link","person_summary","sp_quadrants","sp_regions","sp_climate","sp_climate_regions","sp_resilience","sp_model","sp_importance","green","green_summary","green_groups","green_income"]}
blob=json.dumps(data,separators=(",",":")).replace("</","<\\/")
src=src.replace("/*DATA*/",blob)
pilot=re.sub(r"^export\s+(const|function)\s",lambda m:m.group(1)+" ",open("Backend/Source/pilot.js").read(),flags=re.M)
assert "</script" not in pilot.lower()
src=src.replace("/*PILOT*/",pilot)
head,body=src.split("<!--BODY-->")
page=('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
      +head+"</head>\n<body>\n"+body+"</body>\n</html>\n")
ICONS='<link rel="icon" type="image/svg+xml" href="favicon.svg">\n<link rel="icon" type="image/png" sizes="32x32" href="favicon-32.png">\n<link rel="icon" type="image/png" sizes="192x192" href="favicon-192.png">\n<link rel="apple-touch-icon" href="apple-touch-icon.png">\n'
page=page.replace('<meta charset="utf-8">\n','<meta charset="utf-8">\n'+ICONS,1)
open("Dashboard/Site/index.html","w").write(page)
open("Dashboard/Site/Artifact Page.html","w").write(head+body)
# Public website version: does not name the organiser (brand rule: never name 10Alytics in public content) and is hidden from search engines
pub=page.replace("for the 10Alytics Global Data Hackathon 2026","for a global data hackathon in 2026")
assert "10Alytics" not in pub
pub=pub.replace('<meta charset="utf-8">','<meta charset="utf-8">\n<meta name="robots" content="noindex">',1)
pub=pub.replace('href="favicon','href="/grinreach/favicon').replace('href="apple-touch-icon.png"','href="/grinreach/apple-touch-icon.png"')
pub=pub.replace('<link rel="icon" type="image/svg+xml"','<link rel="icon" href="/grinreach/favicon.ico" sizes="48x48">\n<link rel="icon" type="image/svg+xml"',1)
# Link previews (WhatsApp, LinkedIn, X): share card image and text, public page only
OG=('<meta property="og:type" content="website">\n'
    '<meta property="og:site_name" content="GrinReach">\n'
    '<meta property="og:title" content="GrinReach: find the people finance forgot">\n'
    '<meta property="og:description" content="Who has no money account, where to reach them first, and which green offer helps them use less. 141 economies, live and free to explore.">\n'
    '<meta property="og:url" content="https://grinreach.thesomidee.com/hackathonoverview">\n'
    '<meta property="og:image" content="https://grinreach.thesomidee.com/grinreach/share-card.png">\n'
    '<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n'
    '<meta property="og:image:alt" content="GrinReach: find the people finance forgot, and help them use less.">\n'
    '<meta name="twitter:card" content="summary_large_image">\n')
pub=pub.replace('<meta name="robots" content="noindex">\n','<meta name="robots" content="noindex">\n'+OG,1)
assert 'og:image' in pub
open("Dashboard/Site/Website Page.html","w").write(pub)
print(len(page),"bytes full page;",len(head+body),"bytes fragment")
