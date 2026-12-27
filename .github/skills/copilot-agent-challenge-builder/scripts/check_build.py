# Pre-publish checks on a built pack (two packs) and its two zips. Exit 1 on any FAIL.
# Usage (from the run folder, S=<skill>/scripts):
#   python3 $S/check_build.py [pack] [--zips zips] [--spec spec/content-spec.json]
#   (pack defaults to <run folder>/pack; zips default to <run folder>/zips when that folder exists)
# LEARNER pack (pack/learner) and LEARNER zip - nothing coach-only, ever:
#   - no unlock code, master code or retired code; no skill name, paste-ready skill text or agent instructions
#   - no protected file's name, content or rows; no held-back file's name, content or rows; no column name that only a
#     held-back or protected file has (as a table header anywhere, or by name in the text); the learner data manifest lists
#     only learner files and only their sum columns
#   - no coach page, no link to coach material, no gate secret file (gate.json, .levelkeys.json, deliveries.json) and no
#     level key
# COACH pack: holds the coach site, the rebuild inputs (spec, gate.json, .levelkeys.json, build-manifest.json) and the
#   delivery record. ZIPS: exactly one learner zip and one coach zip; the learner zip holds exactly the learner pack; gate
#   secrets only in the coach zip.
# Both packs: platform terms (Azure / Foundry / Copilot Studio / Cowork / code-first / Power Automate) only as an intake
#   brief allows (included_tools; never Azure or Foundry) - coach/build/ (brief copy, mapping note) is exempt; built-in HTML
#   well-formedness check on every page; review drafts carry the draft banner on every page, a draft note in every
#   workbook and Word file, and DRAFT in both zip names.
# Also: the 'In plain terms' box on Challenge 1; no links to old 00-04 page names; spoiler WARNs for later diagram parts
#   (persona labels and anything released at kickoff are skipped).
# Text, CSV, Excel (.xlsx, every sheet) and Word (.docx) files are all read.
import argparse, os, re, sys, glob, csv, io, json, zipfile, hashlib, tempfile, base64
from html.parser import HTMLParser
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import spec, gate
ap = argparse.ArgumentParser()
ap.add_argument("pack", nargs="?", default=os.path.join(spec.RUN, "pack"))
ap.add_argument("--zips", default=None)
ap.add_argument("--spec", default=None, help="content spec (else $CHALLENGE_SPEC, else spec/content-spec.json)")
A = ap.parse_args()
root = A.pack; LP, CP = os.path.join(root, "learner"), os.path.join(root, "coach")
ZD = A.zips or (os.path.join(spec.RUN, "zips") if os.path.isdir(os.path.join(spec.RUN, "zips")) else None)
fails, warns, notes = [], [], []
EXT = (".html", ".md", ".txt", ".csv", ".xlsx", ".docx", ".json")
SECRET_FILES = (".levelkeys.json", "gate.json", "deliveries.json")
if not os.path.isdir(LP) or not os.path.isdir(CP):
    print(f"FAIL {root}: expected two packs, {LP} and {CP} (built by pack.py 1.3+)"); sys.exit(1)
def cellstr(v):
    if v is None: return ""
    if isinstance(v, float) and v.is_integer(): v = int(v)
    return str(v)
def sheets(p):
    from openpyxl import load_workbook
    wb = load_workbook(p, read_only=True, data_only=True)
    try:
        return {ws.title: [[cellstr(v) for v in r] for r in ws.iter_rows(values_only=True)] for ws in wb.worksheets}
    finally:
        wb.close()
def read(p):
    """Plain text of a file; tables come back one row per line, cells joined by ' | '."""
    try:
        if p.endswith(".xlsx"): return "\n".join(" | ".join(r) for rs in sheets(p).values() for r in rs)
        if p.endswith(".docx"):
            with zipfile.ZipFile(p) as z: x = z.read("word/document.xml").decode("utf-8")
            return "\n".join(re.sub(r"<[^>]+>", "", para) for para in re.findall(r"<w:p[ >].*?</w:p>", x))
        t = open(p, encoding="utf-8").read()
        if p.endswith(".csv"): t = "\n".join(" | ".join(r) for r in csv.reader(io.StringIO(t)))
        return t
    except Exception: return ""
def files(base): return [p for p in glob.glob(f"{base}/**/*", recursive=True) + glob.glob(f"{base}/**/.*", recursive=True) if os.path.isfile(p)]
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def snippet(t, n=60): return re.sub(r"\s+", " ", t).strip()[:n]
BUILD = os.path.join(CP, "build")
coachf = {p: read(p) for p in files(CP) if p.endswith(EXT) and not p.startswith(BUILD + os.sep)}

# ---- what must never reach a learner
retired = [c for d in spec.deliveries() if d.get("status") != "current" for c in d.get("codes", []) + ([d["master"]] if d.get("master") else [])]
SECRETS = [("code", c) for c in gate.CODES + [gate.MASTER]] + [("retired code", c) for c in retired]
SECRETS += [("skill name", x["name"]) for x in spec.SKILLS] + [("skill paste text", snippet(x["paste"])) for x in spec.SKILLS]
for k in ("instructions_v2", "instructions_v3", "instructions_final"):
    if spec.AGENT.get(k): SECRETS.append((k, snippet(spec.AGENT[k])))
SECRETS += [("level key", base64.b64encode(k).decode()) for k in gate.K]
DF = spec.S.get("data", {}).get("files", [])
DSRC = os.path.join(spec.DIR, "data")
def src_rows(f):
    try:
        with open(os.path.join(DSRC, f["source"]), newline="", encoding="utf-8-sig") as fh: return list(csv.reader(fh))
    except (OSError, KeyError): return []
hidden = [f for f in DF if f.get("held_back")]                       # held-back + protected (protected must be held back)
learner_df = [f for f in DF if not f.get("held_back")]
lcols = {c for f in learner_df for c in (src_rows(f)[:1] or [[]])[0]}
hcols = {}                                                            # column name -> file, only for columns no learner file has
for f in hidden:
    for c in (src_rows(f)[:1] or [[]])[0]:
        if c and c not in lcols: hcols.setdefault(c, f["file"])
hstems = {os.path.splitext(f["file"])[0]: f for f in hidden} | {f"packet-{pk['id']}": pk for pk in spec.S.get("data", {}).get("packets", []) if pk.get("held_back")}
hstems |= {os.path.splitext(d["file"])[0]: d for d in spec.S.get("data", {}).get("docs", []) if d.get("held_back")}
hrows = {}
for f in hidden:
    for r in src_rows(f)[1:]:
        if sum(1 for c in r if c.strip()) >= 2: hrows.setdefault(" | ".join(r).strip(), f["file"])

def check_learner(base, tag):
    """All learner checks over one folder (the learner pack, or the extracted learner zip)."""
    F = files(base); L = {p: read(p) for p in F if p.endswith(EXT)}
    for p in F:
        bn = os.path.basename(p)
        if bn in SECRET_FILES: fails.append(f"{tag}: gate secret file in the learner pack: {p}")
        if re.match(r"coach[-.]", bn) or "coach-site" in p or "reference-skills" in p: fails.append(f"{tag}: coach file in the learner pack: {p}")
    for p, t in L.items():
        flat = re.sub(r"\s+", " ", t); low = flat.lower()
        for kind, s in SECRETS:
            if s and s.lower() in low: fails.append(f"{tag}: LEAK {kind} '{s[:40] if kind != 'level key' else '…'}' in {p}")
        if re.search(r"coach-held-back|coach-site|held-back/|reference-skills", t): fails.append(f"{tag}: learner file links to coach material: {p}")
        if '<body class="coach"' in t or "Held back · coaches only" in t: fails.append(f"{tag}: coach page in the learner pack: {p}")
        for stem in hstems:
            if re.search(r"(?<![\w-])" + re.escape(stem.lower()) + r"(?![\w-])", low): fails.append(f"{tag}: held-back/protected file '{stem}' named in learner file {p}")
        for c, fn in hcols.items():
            ident = bool(re.search(r"[_\d]|[a-z][A-Z]", c)) or len(c) >= 14
            if ident and re.search(r"(?<![\w])" + re.escape(c) + r"(?![\w])", t): fails.append(f"{tag}: column '{c}' (only in held-back/protected {fn}) appears in learner file {p}")
        for ln in t.splitlines():
            if ln.strip() in hrows: fails.append(f"{tag}: held-back/protected row from {hrows[ln.strip()]} found in learner file {p}: '{ln.strip()[:50]}'"); break
    for p in F:
        if p.endswith(".xlsx"):
            for title, rs in sheets(p).items():
                for h in (rs[0] if rs else []):
                    hh = h[5:] if h.startswith("SumOf") else h
                    if hh in hcols: fails.append(f"{tag}: header '{h}' in {os.path.basename(p)}/{title} comes from held-back/protected {hcols[hh]}")
        elif p.endswith(".csv"):
            for h in (read(p).splitlines()[:1] or [""])[0].split(" | "):
                if h in hcols: fails.append(f"{tag}: header '{h}' in {os.path.basename(p)} comes from held-back/protected {hcols[h]}")
        sh = sha(p)
        if sh in hsha: fails.append(f"{tag}: learner file {p} has the same content as coach file {hsha[sh]}")
    man = next((p for p in F if os.path.basename(p) == "data-manifest.xlsx"), None)
    if man:
        rs = next(iter(sheets(man).values()))
        names = {f["file"] for f in learner_df} | {f["file"][:-5] + ".csv" for f in learner_df if f["file"].endswith(".xlsx")}
        names |= {d["file"] for d in spec.S.get("data", {}).get("docs", []) if not d.get("held_back")} | {f"packet-{pk['id']}.txt" for pk in spec.S.get("data", {}).get("packets", []) if not pk.get("held_back")}
        for r in rs[1:]:
            if r and r[0] and r[0] not in names: fails.append(f"{tag}: learner data manifest lists a non-learner file '{r[0]}'")
    return L

# coach files whose exact bytes must never appear in the learner pack (held-back data, coach pages, build inputs)
hsha = {}
for p in files(CP):
    if p.startswith(BUILD + os.sep) or os.path.basename(p) in ("README.md", "data-manifest.xlsx", "deliveries.md"): continue   # build/ holds the learner sources too
    if os.path.getsize(p) > 0: hsha.setdefault(sha(p), p)
for p in glob.glob(f"{CP}/held-back/*.xlsx"):    # built held-back/protected rows, as Excel shows them (first sheet = the data)
    for r in (list(sheets(p).values()) or [[]])[0][1:]:
        if sum(1 for c in r if c.strip()) >= 2: hrows.setdefault(" | ".join(r).strip(), os.path.basename(p))
learner = check_learner(LP, "learner pack")

# protected files copied into the learner pack (by stem)
for f in DF:
    if f.get("protected"):
        stem = os.path.splitext(f["file"])[0]
        for p in glob.glob(f"{LP}/**/{stem}.*", recursive=True): fails.append(f"protected file copied into the learner pack: {p}")
# ---- spoilers (WARN): later diagram parts named in plaintext learner files. Persona labels and anything released at
#      kickoff (file names, sheets, purposes) are not spoilers.
norm = lambda x: re.sub(r"[^a-z0-9]", "", str(x).lower())
kick = set()
for f in DF + spec.S.get("data", {}).get("docs", []):
    if not f.get("held_back") and (f.get("release", 0) or 0) == 0:
        kick |= {norm(os.path.splitext(f["file"])[0]), norm(f.get("sheet", "")), norm(f.get("purpose", ""))}
        if f.get("csv_copy", True) and f["file"].endswith(".xlsx"): kick.add(norm("Copy for Excel spot checks"))   # the engine's own manifest line
plabels = {norm(p.get("label", "")) for p in spec.PERSONAS} | {norm(p.get("example_name", "")) for p in spec.PERSONAS}
later = [n["title"] for n in spec.S["diagram"]["nodes"] if n.get("ch", 0) > 0 and len(n["title"]) >= 8 and n.get("kind") != "persona"
         and norm(n["title"]) not in plabels and not any(norm(n["title"]) and norm(n["title"]) in k for k in kick if k)]
for p, t in learner.items():
    for ttl in later:
        if ttl in t: warns.append(f"later diagram node title '{ttl}' visible in {p} (check it is not a spoiler)")
# ---- structure
c1 = next((t for p, t in learner.items() if p.endswith(os.sep + spec.fname(0)) or p.endswith("/" + spec.fname(0))), "")
if '<aside class="explain"' not in c1: fails.append(f"{spec.fname(0)}: the 'In plain terms' explainer box is missing")
for old in ("challenge-00.html", "challenge-04.html", "coach-04.html"):
    for p, t in learner.items():
        if old in t: fails.append(f"{p}: links to the old five-challenge page {old}")
# ---- coach pack completeness (the coach repository is the single place for delivery day and rebuilds)
for need in ("coach-site/index.html", "build/build-manifest.json", "build/spec/gate.json", "build/spec/.levelkeys.json", "build/spec/deliveries.json", "deliveries.md"):
    if not os.path.exists(os.path.join(CP, need)): fails.append(f"coach pack incomplete: {need} missing (it is needed on delivery day or to rebuild)")
if not glob.glob(f"{BUILD}/spec/*.json"): fails.append("coach pack incomplete: build/spec has no content spec")
if spec.S.get("intake"):
    for need in ("build/intake.json", "build/mapping.md"):
        if not os.path.exists(os.path.join(CP, need)): fails.append(f"coach pack incomplete: {need} missing (intake build)")
    if not (os.path.isdir(os.path.join(BUILD, "intake")) or os.path.exists(os.path.join(BUILD, "brief-reference.md"))): fails.append("coach pack incomplete: no brief copy (build/intake/) or brief-reference.md")
if gate.DELIVERY and gate.DELIVERY.get("id") and gate.DELIVERY["id"] not in read(os.path.join(CP, "coach-site", "index.html")):
    fails.append(f"coach site is not stamped with the current delivery {gate.DELIVERY['id']}")
# ---- platform terms (coach/build holds the brief copy and mapping note, which may name the original platform)
bad = spec.forbidden()
if spec.included(): notes.append("platform terms allowed by the intake brief (included_tools): " + ", ".join(sorted(spec.included())))
for p, t in {**learner, **coachf}.items():
    m = bad.search(t)
    if m: fails.append(f"platform term '{m.group(0)}' in {p}")
# ---- HTML well-formedness (built-in; plaintext markup only - encrypted parts are checked by test_unlock.js)
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
OPTIONAL = {"p", "li", "dt", "dd", "tr", "td", "th", "thead", "tbody", "tfoot", "option", "colgroup"}
class HtmlCheck(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True); self.stack, self.err, self.ids, self.svg = [], [], set(), 0
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            if a["id"] in self.ids: self.err.append(f"duplicate id '{a['id']}'")
            self.ids.add(a["id"])
        if tag == "svg": self.svg += 1
        if tag not in VOID: self.stack.append((tag, self.getpos()[0]))
    def handle_startendtag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            if a["id"] in self.ids: self.err.append(f"duplicate id '{a['id']}'")
            self.ids.add(a["id"])
    def handle_endtag(self, tag):
        if tag in VOID: return
        if tag == "svg": self.svg = max(0, self.svg - 1)
        names = [t for t, _ in self.stack]
        if tag not in names: self.err.append(f"line {self.getpos()[0]}: </{tag}> closes nothing"); return
        while self.stack and self.stack[-1][0] != tag:
            t, ln = self.stack.pop()
            if t not in OPTIONAL: self.err.append(f"line {ln}: <{t}> is not closed before </{tag}>")
        self.stack.pop()
def html_check(p, t):
    h = HtmlCheck()
    try: h.feed(t); h.close()
    except Exception as e: return [f"parser error {e}"]
    e = list(h.err) + [f"line {ln}: <{t}> is never closed" for t, ln in h.stack if t not in OPTIONAL | {"html", "body", "head"}]
    if not t.lstrip().lower().startswith("<!doctype html>"): e.append("no <!DOCTYPE html>")
    if not re.search(r"<html[^>]*\blang=", t): e.append("<html> has no lang")
    if not re.search(r"<title>[^<]+</title>", t): e.append("no <title>")
    return e
nhtml = 0
for p, t in {**learner, **coachf}.items():
    if p.endswith(".html"):
        nhtml += 1
        for e in html_check(p, t)[:5]: fails.append(f"HTML {p}: {e}")
# ---- review drafts: marked everywhere
if spec.review_draft():
    lbl = spec.draft_label()
    for p, t in {**learner, **coachf}.items():
        if p.endswith(".html") and 'class="draftbanner"' not in t: fails.append(f"review draft: no draft banner on {p}")
        if p.endswith(".docx") and lbl not in t: fails.append(f"review draft: no draft note in {p}")
        if p.endswith(".md") and lbl not in t: fails.append(f"review draft: no draft note in {p}")
    for p in files(LP) + [q for q in files(CP) if not q.startswith(BUILD + os.sep)]:
        if p.endswith(".xlsx") and "Draft note" not in sheets(p): fails.append(f"review draft: no 'Draft note' sheet in {p}")
# ---- secret files: only in the coach pack's build/spec
for p in files(root):
    if os.path.basename(p) in SECRET_FILES and not p.startswith(os.path.join(BUILD, "spec") + os.sep): fails.append(f"gate secret file outside coach/build/spec: {p}")
# ---- zips
if ZD:
    zs = sorted(glob.glob(os.path.join(ZD, "*.zip")))
    zl = [z for z in zs if z.endswith(" - learner.zip")]; zc = [z for z in zs if z.endswith(" - coach (private).zip")]
    if len(zl) != 1 or len(zc) != 1: fails.append(f"zips in {ZD}: need exactly one '… - learner.zip' and one '… - coach (private).zip' (found {len(zl)} and {len(zc)})")
    for z in zs:
        with zipfile.ZipFile(z) as zf: names = zf.namelist()
        if spec.review_draft() and " DRAFT" not in os.path.basename(z): fails.append(f"review draft: zip name has no DRAFT: {os.path.basename(z)}")
        if z not in zc:
            for n in names:
                if os.path.basename(n) in SECRET_FILES: fails.append(f"gate secret {n} in {os.path.basename(z)} (only the coach zip may hold it)")
        if z in zl:
            with tempfile.TemporaryDirectory() as td:
                with zipfile.ZipFile(z) as zf: zf.extractall(td)
                check_learner(td, f"learner zip {os.path.basename(z)}")
                want = sorted(os.path.relpath(p, LP).replace(os.sep, "/") for p in files(LP)); got = sorted(n for n in names if not n.endswith("/"))
                if want != got: fails.append(f"learner zip {os.path.basename(z)} does not hold exactly the learner pack (extra: {sorted(set(got) - set(want))[:5]}, missing: {sorted(set(want) - set(got))[:5]})")
        elif z in zc:
            for need in ("build/spec/gate.json", "build/spec/.levelkeys.json", "coach-site/index.html"):
                if need not in names: fails.append(f"coach zip {os.path.basename(z)} lacks {need}")
        else:
            if any("coach-site/" in n or "held-back/" in n or "build/" in n for n in names): fails.append(f"{os.path.basename(z)}: an extra zip holds coach material; remove it (only the two pack zips are delivered)")
else:
    notes.append("no zips folder given or found: zips not checked (pass --zips)")
for n in notes: print("NOTE", n)
for w in sorted(set(warns)): print("WARN", w)
for f in dict.fromkeys(fails): print("FAIL", f)
print(f"{len(learner)} learner files, {len(coachf)} coach files, {nhtml} HTML pages checked" + (f", zips in {ZD}" if ZD else "") + ": " + ("FAIL" if fails else "PASS"))
sys.exit(1 if fails else 0)
