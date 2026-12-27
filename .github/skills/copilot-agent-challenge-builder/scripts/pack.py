# Build the whole experience from a content spec + source CSVs, as TWO packs for TWO repositories:
#   <out>/learner  = LEARNER PACK -> learner repository (may be public; the only one a lab platform may publish):
#                    the learner pages (index.html at the root, for GitHub Pages or open by click) + data/ (learner data,
#                    data-manifest.xlsx built from learner files only). No codes, answers, coach pages or held-back data.
#   <out>/coach    = COACH PACK -> private coach repository (coaches only): coach-site/ (unlock codes), held-back/
#                    (held-back packets and protected files), reference-skills/, evaluations, expected results, reference
#                    instructions, data-manifest.xlsx (all files), deliveries.md, and build/ = everything needed to rebuild
#                    (spec + data, gate.json, .levelkeys.json, deliveries.json, intake.json, mapping.md, the brief copy or a
#                    reference to it, build-manifest.json).
#   --zips DIR     = "<Name> <version>[ DRAFT] - learner.zip" and "<Name> <version>[ DRAFT] - coach (private).zip".
# Usage (from the run folder, S=<skill>/scripts):
#   python3 $S/pack.py --spec spec/content-spec.json [--data spec/data] [--out pack] [--zips zips] [--run .]
import argparse, csv, datetime, hashlib, io, json, os, re, shutil, subprocess, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument("--spec", default=os.environ.get("CHALLENGE_SPEC") or os.path.join("spec", "content-spec.json"))
ap.add_argument("--data", default=None, help="folder holding the source CSVs (default: <spec dir>/data)")
ap.add_argument("--out", default=None, help="output folder (default: <run folder>/pack)")
ap.add_argument("--zips", default=None, help="also write the learner zip and the coach zip into this folder")
ap.add_argument("--run", default=None, help="run folder with intake.json, mapping.md and intake/ (default: the spec folder's parent)")
ap.add_argument("--zip", default=None, help=argparse.SUPPRESS)
A = ap.parse_args()
if A.zip: raise SystemExit("--zip is replaced by --zips <folder>: every build writes two zips (learner, and coach (private)). Never one zip with both.")
os.environ["CHALLENGE_SPEC"] = os.path.abspath(A.spec)
sys.path.insert(0, HERE)
import spec
probs = spec.check()
if probs: raise SystemExit("Content spec problems:\n- " + "\n- ".join(probs))
import readability
_rd = readability.run(spec.S)
if _rd["fail"]:
    raise SystemExit("Plain-language check failed (run python3 $S/readability.py for the full report):\n- " + "\n- ".join(_rd["fail"][:25]))
if _rd["warn"]: print(f"readability: {len(_rd['warn'])} warning(s); review them with python3 $S/readability.py")
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
import coach, mdword
from icons import icon
S = spec.S; DSRC = os.path.abspath(A.data or os.path.join(spec.DIR, "data"))
RUN = os.path.abspath(A.run or spec.RUN)
ROOT = A.out or os.path.join(RUN, "pack")
SITE = f"{ROOT}/learner"; DATA = f"{SITE}/data"; CP = f"{ROOT}/coach"; CB = f"{CP}/held-back"; RS = f"{CP}/reference-skills"; BUILD = f"{CP}/build"
DRAFT = spec.review_draft(); DL = spec.draft_label()
DNOTE = f"{DL}. Review draft: not for delivery until the scenario is approved." if DRAFT else None
for need_f in (["intake.json", "mapping.md"] if S.get("intake") else []):
    if not os.path.exists(os.path.join(RUN, need_f)):
        raise SystemExit(f"{os.path.join(RUN, need_f)} missing: an intake-brief build keeps {need_f} in the run folder (see intake-brief-rules.md); the coach pack needs it to rebuild")
if os.path.abspath(ROOT) in (RUN, spec.DIR, os.path.abspath(os.sep)) or spec.DIR.startswith(os.path.abspath(ROOT) + os.sep):
    raise SystemExit(f"--out {ROOT}: pick an output folder of its own (it is emptied on every build), e.g. pack")
shutil.rmtree(ROOT, ignore_errors=True)
for p in (DATA, CB, RS, BUILD): os.makedirs(p)
COPILOT = spec.experience_mode(S) == "copilot"
subprocess.run([sys.executable, os.path.join(HERE, "gen_copilot.py" if COPILOT else "gen.py"), SITE], check=True, stdout=subprocess.DEVNULL, env=os.environ.copy())
def h2(ic, t, id_=None):
    i = f' id="{id_}"' if id_ else ''
    return f'<h2{i}>{icon(ic,22)}{t}</h2>'
coach.build(f"{CP}/coach-site", h2)

NUMRE = re.compile(r"^-?(0|[1-9]\d*)(\.\d+)?$")
def num(v):
    if isinstance(v, str) and NUMRE.match(v): return float(v) if "." in v else int(v)
    return v
def rows(path):
    with open(path, newline='', encoding='utf-8-sig') as f: return list(csv.reader(f))
def typed(v, t, ctx):
    """Cell value for a data-dictionary type (intake rules). Untyped columns keep the old num() behaviour."""
    if v == "" or t is None: return num(v) if t is None else None
    t = t.lower()
    if t in ("text", "id", "choice", "yesno"): return v
    if t in ("whole", "decimal", "currency"):
        if not NUMRE.match(v): raise SystemExit(f"{ctx}: '{v}' is not a {t}")
        return num(v)
    if t in ("date", "datetime"):
        try: d = datetime.datetime.fromisoformat(v.replace("Z", "+00:00"))
        except ValueError: raise SystemExit(f"{ctx}: '{v}' is not an ISO {t}")
        return d.date() if t == "date" else d
    raise SystemExit(f"{ctx}: unknown dictionary type '{t}'")
def xlsx(rs, out, sheet, dictionary=None, broken=False):
    """broken=True (the deliberately broken test file): a value that does not fit its declared type is written as text
    instead of stopping the build. Every other file still stops the build on a type mismatch."""
    wb = Workbook(); ws = wb.active; ws.title = sheet[:31]
    ws.append(rs[0])
    dt = {d["column"]: d for d in (dictionary or [])}
    types = [dt[h].get("type") if h in dt else None for h in rs[0]]
    cols = [[r[i] if i < len(r) else "" for r in rs[1:]] for i in range(len(rs[0]))]
    for i, t in enumerate(types):   # date-times with mixed time-zone offsets stay text
        if t and t.lower() == "datetime":
            try: offs = {datetime.datetime.fromisoformat(v.replace("Z", "+00:00")).utcoffset() for v in cols[i] if v}
            except ValueError: offs = set()   # typed() reports the bad value
            if len(offs) > 1: types[i] = "text"
    for k, r in enumerate(rs[1:], 2):
        row = []
        for i, v in enumerate(r):
            ctx = f"{out} row {k} column {rs[0][i] if i < len(rs[0]) else i+1}"
            try: x = typed(v, types[i] if i < len(types) else None, ctx)
            except SystemExit:
                if not broken: raise
                x = v                          # deliberately bad value: kept exactly as text
            if isinstance(x, datetime.datetime) and x.tzinfo: x = x.replace(tzinfo=None)
            row.append(x)
        ws.append(row)
    for c in ws[1]: c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="0F6CBD")
    for i in range(len(rs[0])):
        ws.column_dimensions[get_column_letter(i+1)].width = max(12, min(40, max(len(str(x[i])) if i < len(x) else 0 for x in rs) + 2))
        t = (types[i] or "").lower(); L = get_column_letter(i+1); last = len(rs)
        fmt = {"date": "yyyy-mm-dd", "datetime": "yyyy-mm-dd hh:mm", "currency": "#,##0.00", "id": "@", "text": "@"}.get(t)
        if fmt and last >= 2:   # format data cells only; never create cells under an empty table (row counts stay right)
            for (c,) in ws.iter_rows(min_row=2, max_row=last, min_col=i+1, max_col=i+1):
                if not (broken and isinstance(c.value, str) and t in ("date", "datetime", "currency")): c.number_format = fmt
        allowed = str(dt.get(rs[0][i], {}).get("allowed", "")) if t in ("choice", "yesno") else ""
        if allowed and len(allowed) < 250 and not broken:
            dv = DataValidation(type="list", formula1='"' + ",".join(a.strip() for a in allowed.split(",")) + '"', allow_blank=True)
            ws.add_data_validation(dv); dv.add(f"{L}2:{L}{max(last, 1000)}")
    # an Excel table needs at least one row under the header (empty tracking workbooks)
    t = Table(displayName=re.sub(r"\W", "_", sheet)[:250] or "Data", ref=f"A1:{get_column_letter(len(rs[0]))}{max(len(rs), 2)}")
    t.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True); ws.add_table(t)
    ws.freeze_panes = "A2"
    if dictionary:
        dh = ["Column", "Meaning", "Type", "Allowed values / format", "Example", "Type source"]
        dw = wb.create_sheet("Data dictionary"); dw.append(dh)
        for d in dictionary: dw.append([d.get("column", ""), d.get("meaning", ""), d.get("type", ""), d.get("allowed", ""), d.get("example", ""), d.get("source", "declared")])
        for c in dw[1]: c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="0F6CBD")
        for i, w in enumerate((24, 50, 12, 36, 24, 14)): dw.column_dimensions[get_column_letter(i+1)].width = w
        td = Table(displayName=(re.sub(r"\W", "_", sheet)[:200] or "Data") + "_dictionary", ref=f"A1:F{len(dictionary)+1}")
        td.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True); dw.add_table(td); dw.freeze_panes = "A2"
    if DRAFT:   # review drafts: a visible note sheet; the data sheet (first) and its totals stay unchanged
        nw = wb.create_sheet("Draft note"); nw["A1"] = DNOTE; nw["A1"].font = Font(bold=True, color="BC4B09"); nw.column_dimensions["A"].width = 90
    wb.active = 0; wb.save(out)
def docx(text, out):
    """Word file from markdown: real headings, lists, bold/italic and Word tables (mdword.py). Keeps the wording."""
    mdword.write_docx(text, out, draft_note=DNOTE)
def _match(r, h, where):
    for col, want in (where or {}).items():
        if col not in h: raise SystemExit(f"control-total count filter column {col} not found")
        v = r[h.index(col)]; v = "" if v is None else str(v)
        if isinstance(want, list):
            if v not in [str(x) for x in want]: return False
        elif v != str(want): return False
    return True
def stats(path, sumcols, counts=None):
    """rows, columns, column sums, and category counts. counts = list of {column, values, where} (spec.count_rules)."""
    if path.endswith(".xlsx"):
        ws = load_workbook(path).active; rs = [list(r) for r in ws.iter_rows(values_only=True)]
    else:
        rs = [[num(v) for v in r] for r in rows(path)]
    h = list(rs[0]); out = {"rows": len(rs) - 1, "columns": len(h), "sums": {}}
    for c in sumcols:
        if c not in h: raise SystemExit(f"{path}: control-total column {c} not found")
        s = sum((r[h.index(c)] or 0) for r in rs[1:] if not isinstance(r[h.index(c)], str)); out["sums"][c] = int(s) if float(s).is_integer() else round(s, 4)
    got = []
    for rule in counts or []:   # category counts, e.g. from a brief's reference counts; 'where' narrows to one source/table
        c = rule["column"]
        if c not in h: raise SystemExit(f"{path}: control-total count column {c} not found")
        sel = [r for r in rs[1:] if _match(r, h, rule.get("where"))]
        got.append({"column": c, "where": rule.get("where"), "values": {v: sum(1 for r in sel if str(r[h.index(c)] if r[h.index(c)] is not None else "") == v) for v in rule["values"]}})
    if got: out["counts"] = got
    return out
def basis(f):
    b = (f.get("control_totals") or {}).get("basis")
    if f.get("origin") == "added" and not b: b = "counted"
    return {"stated": "stated in the brief", "reference": "from the reference counts", "counted": "counted, not stated"}.get(b, "—")

# ---- data files: build, then assert the declared control totals against what was actually written
D = S["data"]; built = {}
learner_cols = set()
for f in D["files"]:
    if not f.get("held_back") and not f.get("practice_slice") and f.get("source"): learner_cols |= set(rows(os.path.join(DSRC, f["source"]))[0])
protected_cols = set()
for f in D["files"]:
    if f.get("protected") and f.get("source"): protected_cols |= set(rows(os.path.join(DSRC, f["source"]))[0])
for f in D["files"]:
    dest = CB if f.get("held_back") else DATA
    src = os.path.join(DSRC, f["source"])
    if not os.path.exists(src): raise SystemExit(f"source CSV missing: {src}")
    out = f"{dest}/{f['file']}"
    hdr = rows(src)[0]
    if f.get("practice_slice"):   # the learner slice never carries answer columns (columns only the protected answer key has)
        bad = sorted(set(hdr) & (protected_cols - learner_cols))
        if bad: raise SystemExit(f"{f['file']}: the practice slice holds answer columns from a protected file: {bad}. Keep only the start-table columns")
    if f["file"].endswith(".xlsx"):
        rs = rows(src); dic = f.get("dictionary") or []
        if S.get("intake") and not dic: raise SystemExit(f"{f['file']}: an intake-brief build needs a data dictionary (data.files[].dictionary)")
        if dic and [d.get("column") for d in dic] != rs[0]:
            raise SystemExit(f"{f['file']}: data dictionary columns {[d.get('column') for d in dic]} must match the file's columns {rs[0]} in order")
        xlsx(rs, out, f.get("sheet", "Data"), dic, broken=bool(f.get("broken_test")))
        if f.get("csv_copy", True): shutil.copy(src, out[:-5] + ".csv")
    else:
        shutil.copy(src, out)
    want = f["control_totals"]; rules = spec.count_rules(want)
    got = stats(out, list(want.get("sums", {}).keys()), rules)
    wantc = [{"column": r["column"], "where": r["where"], "values": r["values"]} for r in rules]
    if (got["rows"], got["columns"], got["sums"], got.get("counts", [])) != (want["rows"], want["columns"], want.get("sums", {}), wantc):
        raise SystemExit(f"CONTROL TOTALS MISMATCH {f['file']}: declared {want} built {got}")
    built[f["file"]] = (f, got, dest)
for d in D.get("docs", []):
    dp = f"{CB if d.get('held_back') else DATA}/{d['file']}"
    if dp.endswith(".docx"): docx(d["text"], dp)
    else: open(dp, "w", encoding="utf-8").write((f"{DNOTE}\n\n" if DNOTE else "") + d["text"])
def packet_txt(pk):
    lines = ([DNOTE, ""] if DNOTE else []) + [f"Packet: {pk['id']}  |  {pk['label']}", f"Range: {pk.get('range','')}"]
    lines += [f"Columns ({fn}): {', '.join(rows(os.path.join(DSRC, built[fn][0]['source']))[0])}" for fn in pk["files"]]
    lines += [f"Rules: {r}" for r in pk.get("rules", [])]
    lines.append("Control totals (check in Excel before use - status bar Count and Sum):")
    for fn in pk["files"]:
        g = built[fn][1]
        lines.append(f"  {fn}: {g['rows']} rows, {g['columns']} columns" + "".join(f", Sum of {k} {v}" for k, v in g["sums"].items()))
    lines.append("Store this packet only in your team's Lab files library (the single source of truth). If a total differs, re-copy the file; never edit values by hand.")
    lines.append(pk.get("note", ""))
    return "\n".join(lines) + "\n"
for pk in D.get("packets", []):
    if not pk.get("held_back") and any(built[fn][2] != DATA for fn in pk["files"]):
        raise SystemExit(f"packet {pk['id']}: a learner packet lists a held-back file; hold the packet back too")
    open(f"{CB if pk.get('held_back') else DATA}/packet-{pk['id']}.txt", "w", encoding="utf-8").write(packet_txt(pk))

# ---- data manifests. LEARNER copy: built ONLY from learner files (its sum columns, names and totals never come from
#      held-back or protected files). COACH copy (coach pack): every file, held-back and protected included, with its folder.
#      With an intake block or any 'origin', both get Source (brief / added) and Totals (stated / counted, not stated) columns.
rel = lambda n: "Coach only" if n is None else ("Kickoff" if not n else spec.label(n))
SRC = bool(S.get("intake")) or any(x.get("origin") == "added" for x in D["files"] + D.get("docs", []))
src = lambda x: ([("added (illustrative – added for this hack)" if x.get("origin") == "added" else ("brief" if S.get("intake") else "source data"))] if SRC else [])
tot = lambda x: ([basis(x)] if SRC else [])
def manifest(items, sumcols, folder_col):
    MH = (["Folder"] if folder_col else []) + ["File", "Purpose", "Sheet", "Rows", "Columns"] + [f"SumOf{c}" for c in sumcols] + ["Released"] + (["Source", "Totals"] if SRC else [])
    out = [MH]
    for fn, (f, g, dest) in items:
        fold = (["learner/data" if dest == DATA else ("coach/held-back (protected)" if f.get("protected") else "coach/held-back")] if folder_col else [])
        out.append(fold + [fn, f["purpose"], f.get("sheet", "—"), str(g["rows"]), str(g["columns"])] + [str(g["sums"].get(c, "—")) for c in sumcols] + [rel(f.get("release", 0))] + src(f) + tot(f))
        if dest == DATA and fn.endswith(".xlsx") and f.get("csv_copy", True):
            cg = stats(f"{DATA}/{fn[:-5]}.csv", list(g["sums"].keys()))
            assert (cg["rows"], cg["sums"]) == (g["rows"], g["sums"]), fn
            out.append((["learner/data"] if folder_col else []) + [fn[:-5] + ".csv", "Copy for Excel spot checks", "—", str(g["rows"]), str(g["columns"])] + [str(g["sums"].get(c, "—")) for c in sumcols] + [rel(f.get("release", 0))] + src(f) + tot(f))
    pad = len(MH) - (1 if folder_col else 0) - 3 - (2 if SRC else 0)
    for d in D.get("docs", []):
        if not folder_col and d.get("held_back"): continue
        out.append(((["coach/held-back" if d.get("held_back") else "learner/data"]) if folder_col else []) + [d["file"], d["purpose"]] + ["—"] * pad + [rel(d.get("release", 0))] + src(d) + (["—"] if SRC else []))
    for pk in D.get("packets", []):
        if not folder_col and pk.get("held_back"): continue
        out.append(((["coach/held-back" if pk.get("held_back") else "learner/data"]) if folder_col else []) + [f"packet-{pk['id']}.txt", "Packet range, columns, rules and control totals"] + ["—"] * pad + [rel(pk.get("release", 0))] + src({}) + (["—"] if SRC else []))
    return out
learner_built = [(fn, v) for fn, v in built.items() if v[2] == DATA]
lsum = sorted({c for _, (f, g, _d) in learner_built for c in g["sums"]})
mrows = manifest(learner_built, lsum, False)
xlsx(mrows, f"{DATA}/data-manifest.xlsx", "Manifest")
xlsx(manifest(list(built.items()), sorted({c for f, g, _ in built.values() for c in g["sums"]}), True), f"{CP}/data-manifest.xlsx", "Manifest all files")

dn = f"> **{DNOTE}**\n\n" if DNOTE else ""
data_readme = (
    f"# Lab files - {spec.EXP['brand']}\n\n"
    "Keep the original files unchanged. Check the manifest before using a team copy.\n"
    "Your coach shares later files at the right time.\n"
    if COPILOT else
    f"# Lab files - {spec.EXP['brand']}\n\nYour Data Steward copies these files into a Lab files library in your team's SharePoint site (or a OneDrive folder),\n"
    "checks every file against data-manifest.xlsx (names, sheets, row counts and control sums) and records the library URL as the team's single source of truth.\n\n"
    "| File | Used by | Purpose |\n| --- | --- | --- |\n" + "".join(f"| {r[0]} | {r[mrows[0].index('Released')]} | {r[1]} |\n" for r in mrows[1:]) +
    "\nKeep the originals unchanged. The coach releases later packets at their checkpoints.\n"
)
open(f"{DATA}/README.md", "w", encoding="utf-8").write(dn + (D.get("readme_md") or (
    data_readme)))

# ---- coach material (coach pack only)
ev = [["Id", "Category", "Prompt", "Required", "Prohibited", "PassRule"]] + [[e["id"], e["category"], e["prompt"], e["required"], e["prohibited"], e["pass_rule"]] for e in S.get("evaluations", [])]
if len(ev) > 1:
    with open(f"{CP}/evaluations.csv", "w", newline='', encoding='utf-8') as fh: csv.writer(fh).writerows(ev)
    xlsx(ev, f"{CP}/evaluations.xlsx", "Evaluations")
AG = spec.AGENT
if not COPILOT:
    open(f"{CP}/reference-agent-instructions.txt", "w", encoding="utf-8").write((f"{DNOTE}\n\n" if DNOTE else "") +
        "AGENT v1 SETUP (Challenge 1: one knowledge source, no skills)\n" + AG["instructions_v1"] +
        ("\n\nAGENT v2 (Challenge 2)\n" + AG["instructions_v2"] if AG.get("instructions_v2") else "") +
        "\n\nAGENT v3 INSTRUCTIONS - END OF THE HACK (share after hint 3)\n" + AG["instructions_v3"] +
        ("\n\nAGENT WITH BONUS WORK (optional bonus challenges)\n" + AG["instructions_final"] if AG.get("instructions_final") else "") + "\n")
for _k in ("instructions_v3", "instructions_final"):
    if len(AG.get(_k, "")) > 8000: raise SystemExit(f"{_k} exceeds the 8,000-character Agent Builder limit")
exp = S["coach"].get("expected_results_md")
if not exp:
    exp = "# Expected results - coach only\n\n"
    for c in spec.CH:
        progress = "" if COPILOT else f" (agent {spec.version(c['n'])}, {spec.plural(spec.skill_count(c['n']))})"
        exp += f"## {spec.label(c['n'])}{' (optional bonus)' if spec.is_bonus(c['n']) else ''} - {c['title']}{progress}\n\n"
        exp += "".join(f"- {a}: {b}\n" for a, b in c["coach"].get("expected", [])) + "\n"
    exp += "## Control totals\n\n| File | Released | Rows | Columns | Sums | Totals |\n| --- | --- | --- | --- | --- | --- |\n"
    exp += "".join(f"| {fn} | {rel(f.get('release',0))} | {g['rows']} | {g['columns']} | {'; '.join(f'{k} {v}' for k, v in g['sums'].items())} | {basis(f)} |\n" for fn, (f, g, _) in built.items())
open(f"{CP}/expected-results.md", "w", encoding="utf-8").write(dn + exp)
for x in spec.SKILLS:
    ref = x.get("reference") or {"description": x["purpose"], "body": x["paste"], "resources": {}}
    if len(ref["body"]) >= 20000: raise SystemExit(f"skill {x['name']}: instructions must be under 20,000 characters")
    md = f'---\nname: {x["name"]}\ndescription: "{ref["description"].replace(chr(34), chr(39))}"\n---\n\n{ref["body"]}'
    with zipfile.ZipFile(f"{RS}/{x['name']}.zip", "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("SKILL.md", md.encode("utf-8"))
        for fn, txt in ref.get("resources", {}).items(): z.writestr(fn, txt.encode("utf-8"))
EXP = spec.EXP
learner_intro = ("Teams use Copilot Chat and Microsoft 365 apps for three core challenges and two optional bonuses."
    if COPILOT else
    "A Microsoft 365 Copilot hack with three core challenges and two optional bonus challenges. Teams build one\n"
    "agent in Agent Builder. It starts with one knowledge source and no skills (v1). By the end of Challenge 3 (v3)\n"
    f"it has {spec.plural(spec.skill_count(2))} that each check their own work, and the team has finished the hack.\n"
    "The bonus challenges add stretch work for teams with time left.")
reference_line = "" if COPILOT else "- reference-agent-instructions.txt, reference-skills/ - share only after hint 3\n"
open(f"{SITE}/README.md", "w", encoding="utf-8").write(dn + f"""# {EXP['brand']} - participant pages

{learner_intro}

## Pages
- index.html - story, how the hack works, personas, how progress works, schedule, lab files
- team.html - the five team personas and who does what in each challenge
- architecture.html - solution architecture (unlocked parts) and limits to plan around
- challenge-1.html to challenge-3.html - the three core challenges (the hack)
- finish.html - Hack complete: celebration, demo and wrap-up (opens when Challenge 3 is checked)
- bonus-1.html and bonus-2.html - optional bonus challenges (both open when Challenge 3 is checked)
- data/ - the lab files and data-manifest.xlsx

## Progress and unlock codes
Only Challenge 1 is open at the start in the CIE site. The coach checks the team's evidence before opening
the next page. The separate Skillable Markdown instructions are also in this repository and are publicly
readable. These checkpoints are for pacing, not confidentiality. The Challenge 3 code opens both bonus
challenges and the Hack complete page.
Unlocking needs Edge or Chrome over https or a local file. The codes are only in the coach's private repository.

## Host it
- GitHub Pages: this folder is the repository root. Settings > Pages > Deploy from a branch (root).
- Locally: double-click index.html. Every page is self-contained.

## Skillable and CIE
- Challenger Instructions/ and Coach Instructions/ hold the separate Skillable Markdown pages.
- Challenger Assets/ contains learner data; Coach Assets/ documents prerequisites. No tenant is provisioned.
- CIE/ contains the same learner experience as a site. Its data is in CIE/data/.
- The organizer must provide an eligible Microsoft 365 tenant, accounts and licenses.
- The private coach pack is separate and must never be published in this repository.
""")
lrepo = f" ({EXP['learner_repo']})" if EXP.get("learner_repo") else ""; crepo = f" ({EXP['coach_repo']})" if EXP.get("coach_repo") else ""
open(f"{CP}/README.md", "w", encoding="utf-8").write(dn + f"""# {EXP['brand']} - coach pack (PRIVATE coach repository{crepo})

Everything a coach needs on delivery day, in one private repository that only the coach team can open.
Never copy anything from here into the learner repository{lrepo}, any public repository, or the repository of
another version of this hack. A lab platform that publishes a repository gets the learner repository only.

- coach-site/index.html - coach guide: full solution diagram, how to verify and unlock, unlock codes, personas, agenda, setup.
  Open it from a clone or download (double-click). A private repository does not by itself make a GitHub Pages site
  private (that depends on the organisation's plan), so the coach site never depends on Pages.
- coach-site/copy.html - Copy center: every skill text, instruction set, list setup, release message and test prompt
- coach-site/coach-1.html to coach-3.html, coach-bonus-1.html, coach-bonus-2.html - one check page per challenge, with its code
- held-back/ - held-back packets (release at the checkpoints in the coach guide) and protected files (answer key,
  reference counts: coach only, never released)
- evaluations.xlsx/.csv - share the prompts at the evaluation challenge, never the pass rules
- expected-results.md - reference numbers and control totals
{reference_line}
- data-manifest.xlsx - every file of both packs, with its folder, release point, source and control totals
- deliveries.md - every delivery of this hack (date, code set); a new cohort gets a new code set
- build/ - everything needed to rebuild: spec/ (content spec, data, gate.json, .levelkeys.json, deliveries.json),
  intake.json, mapping.md, the brief copy (intake/) or a reference to it, and build-manifest.json

## New delivery (new cohort)
From the run folder rebuilt from build/ (S=<skill>/scripts):
    python3 $S/new_gate.py --spec spec/content-spec.json --new-delivery --date YYYY-MM-DD --out pack --zips zips
It issues a new code set, rebuilds both packs and records the delivery. Codes seen by an earlier cohort open nothing.
Then run check_build.py and test_unlock.js (with spec/deliveries.json) and push both packs to their repositories.
""")
# ---- delivery record (coach only)
dl = spec.deliveries()
open(f"{CP}/deliveries.md", "w", encoding="utf-8").write(dn + "# Deliveries - coach only\n\n" + (
    "| Delivery | Date | Code set | Status | Note |\n| --- | --- | --- | --- | --- |\n" + "".join(
    f"| {d.get('id','')} | {d.get('date','')} | {d.get('code_set_id','')} | {'current' if d.get('status') == 'current' else 'retired (its codes open nothing)'} | {d.get('note','')} |\n" for d in dl)
    if dl else "No delivery recorded yet. Run new_gate.py.\n"))

# ---- rebuild inputs (coach pack only): spec, data, gate secrets, delivery record, intake record, mapping note, brief
bs = f"{BUILD}/spec"; os.makedirs(bs)
shutil.copy(spec.PATH, f"{bs}/{os.path.basename(spec.PATH)}")
shutil.copytree(DSRC, f"{bs}/data")
for fn in ("gate.json", ".levelkeys.json", "deliveries.json"):
    if os.path.exists(os.path.join(spec.DIR, fn)): shutil.copy(os.path.join(spec.DIR, fn), f"{bs}/{fn}")
for fn in ("intake.json", "mapping.md"):
    if os.path.exists(os.path.join(RUN, fn)): shutil.copy(os.path.join(RUN, fn), f"{BUILD}/{fn}")
    elif fn == "mapping.md": print(f"note: {os.path.join(RUN, fn)} not found; the coach pack has no mapping note")
if os.path.isdir(os.path.join(RUN, "intake")): shutil.copytree(os.path.join(RUN, "intake"), f"{BUILD}/intake")
elif S.get("intake"):
    srcref = "not recorded"
    try: srcref = json.load(open(os.path.join(RUN, "intake.json"), encoding="utf-8")).get("source", srcref)
    except (OSError, ValueError): pass
    open(f"{BUILD}/brief-reference.md", "w", encoding="utf-8").write(f"# Intake brief - reference\n\nThe brief copy is not in this pack. Source: {srcref}\nSee intake.json for every file read, with its size and SHA-256.\n")

import skillable_pages
skillable_pages.build(SITE, S, DNOTE)

# ---- build manifest (coach pack): what was built, from what, for which delivery
def listing(root):
    out = []
    for r, _, fs in os.walk(root):
        for fn in sorted(fs):
            p = os.path.join(r, fn)
            out.append({"path": os.path.relpath(p, root).replace(os.sep, "/"), "bytes": os.path.getsize(p), "sha256": hashlib.sha256(open(p, "rb").read()).hexdigest()})
    return sorted(out, key=lambda x: x["path"])
import gate
zbase = re.sub(r'[\\/:*?"<>|]+', "-", f"{EXP['name']} {EXP.get('version','')}".strip()) + (" DRAFT" if DRAFT else "")
ZL, ZC = f"{zbase} - learner.zip", f"{zbase} - coach (private).zip"
bm = {"skill": "copilot-agent-challenge-builder", "skill_version": spec.skill_version(),
      "built_at": datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat(),
      "experience": {"name": EXP["name"], "version": EXP.get("version", ""), "slug": EXP.get("slug", "")},
      "review_draft": DRAFT, "platform_fit": (S.get("intake") or {}).get("platform_fit"),
      "delivery": gate.DELIVERY, "code_set_id": gate.CODESET,
      "spec_sha256": hashlib.sha256(open(spec.PATH, "rb").read()).hexdigest(),
      "repositories": {"learner": EXP.get("learner_repo"), "coach": EXP.get("coach_repo")},
      "zips": {"learner": ZL, "coach": ZC} if A.zips else None,
      "learner_pack": listing(SITE), "coach_pack": listing(CP)}
json.dump(bm, open(f"{BUILD}/build-manifest.json", "w", encoding="utf-8"), indent=1)

# ---- two zips: learner (learner pack only) and coach (coach pack only; the only zip that may hold gate secrets)
if A.zips:
    os.makedirs(A.zips, exist_ok=True)
    for fn in os.listdir(A.zips):
        if fn.endswith(" - learner.zip") or fn.endswith(" - coach (private).zip"): os.remove(os.path.join(A.zips, fn))
    for zname, root in ((ZL, SITE), (ZC, CP)):
        with zipfile.ZipFile(os.path.join(A.zips, zname), "w", zipfile.ZIP_DEFLATED) as z:
            for r, _, fs in os.walk(root):
                for fn in sorted(fs): z.write(os.path.join(r, fn), os.path.relpath(os.path.join(r, fn), root))
        print(f"zip: {os.path.join(A.zips, zname)}")
for r, _, fs in os.walk(ROOT):
    for fn in sorted(fs): print(os.path.join(r, fn)[len(ROOT)+1:])
