# Loads and checks the run-generated content spec. Every scenario string, number and label comes from here.
# Spec path: --spec <path> on the command line, else $CHALLENGE_SPEC, else ./spec/content-spec.json (run from the run folder).
# Gate secrets live beside it in gate.json + .levelkeys.json (+ deliveries.json, the delivery record).
# The run folder is the spec folder's parent: intake.json, mapping.md and intake/ (the brief copy) sit there.
#
# Format (v1.1): five challenges, indexed n = 0..4 in the spec.
#   n 0-2 = CORE  -> shown as "Challenge 1", "Challenge 2", "Challenge 3". Finishing Challenge 3 completes the hack.
#   n 3-4 = BONUS -> shown as "Bonus challenge 1", "Bonus challenge 2". Optional; both open when Challenge 3 is verified.
# Gate levels: 1 = Challenge 2, 2 = Challenge 3, 3 = both bonus challenges + the "Hack complete" page,
#              4 = Bonus challenge 1 verified, 5 = Bonus challenge 2 verified.
import os, json, re, sys
from datetime import date
from urllib.parse import urlparse

def _argspec():
    a = sys.argv
    for i, x in enumerate(a):
        if x == "--spec" and i + 1 < len(a): return a[i + 1]
        if x.startswith("--spec="): return x.split("=", 1)[1]
    return None
PATH = os.path.abspath(_argspec() or os.environ.get("CHALLENGE_SPEC") or os.path.join("spec", "content-spec.json"))
DIR = os.path.dirname(PATH)
RUN = os.path.dirname(DIR)          # run folder: spec/, intake.json, mapping.md, intake/, pack/, zips/
HERE = os.path.dirname(os.path.abspath(__file__))
def skill_version():
    """metadata.version of this skill (from SKILL.md beside scripts/), for the build manifest."""
    try:
        m = re.search(r'^\s*version:\s*"?([\w.\-]+)"?', open(os.path.join(HERE, "..", "SKILL.md"), encoding="utf-8").read(), re.M)
        return m.group(1) if m else "unknown"
    except OSError: return "unknown"
CORE = (0, 1, 2); BONUS = (3, 4)
# Platform terms blocked in all content. An intake brief may explicitly require one of ALLOWABLE (spec 'included_tools',
# with the brief quote as evidence); Azure and Foundry can never be allowed.
TERMS = ["Azure", "Foundry", "Copilot Studio", "Cowork", "code-first", "Power Automate"]
ALLOWABLE = {"copilot studio", "cowork", "code-first", "power automate"}
DRAFT_LABEL = "Draft – scenario not yet approved"
DTYPES = ("text", "id", "whole", "decimal", "currency", "date", "datetime", "yesno", "choice")
FITS = ("direct", "convertible", "partial")

def experience_mode(s):
    """Keep existing agent specs working while new specs default to Copilot."""
    return s.get("experience", {}).get("mode", "agent" if s.get("agent") else "copilot")

def check_features(s):
    """Check that the author recorded current, sourced feature decisions."""
    errors = []
    features = s.get("features")
    if not isinstance(features, list) or not features:
        return ["features: record the Microsoft sources checked for every selected capability"]
    for i, feature in enumerate(features):
        if not isinstance(feature, dict):
            errors.append(f"features[{i}]: expected an object")
            continue
        name = feature.get("name", "")
        status = feature.get("status")
        kind = feature.get("kind")
        source = urlparse(str(feature.get("source", "")))
        if not name or not feature.get("license") or not feature.get("availability"):
            errors.append(f"features[{i}]: name, license and availability are required")
        if source.scheme != "https" or source.hostname != "learn.microsoft.com":
            errors.append(f"features[{i}]: source must be an official Microsoft Learn HTTPS URL")
        try:
            checked = date.fromisoformat(feature.get("checked", ""))
            age = (date.today() - checked).days
            if age != 0:
                errors.append(f"features[{i}]: check current evidence again today")
        except (TypeError, ValueError):
            errors.append(f"features[{i}]: checked must be an ISO date")
        if status not in ("ga", "preview"):
            errors.append(f"features[{i}]: status must be ga or preview")
        if status == "preview" and not feature.get("request_quote"):
            errors.append(f"features[{i}]: preview requires an explicit request quote")
        if kind not in ("copilot-chat", "m365-app", "other"):
            errors.append(f"features[{i}]: kind must be copilot-chat, m365-app or other")
        if (kind == "other" or re.search(r"\b(?:agents?|cowork)\b", name, re.I)) and not feature.get("request_quote"):
            errors.append(f"features[{i}]: optional tools require an explicit request quote")
    return errors

def _load():
    if not os.path.exists(PATH):
        raise SystemExit(f"Content spec not found: {PATH}. Generate it from references/content-spec-template.json.")
    with open(PATH, encoding="utf-8") as f:
        return json.load(f)

S = _load()

def review_draft(s=None):
    s = S if s is None else s
    return bool((s.get("intake") or {}).get("review_draft"))
def draft_label(s=None):
    s = S if s is None else s
    return (s.get("intake") or {}).get("draft_label") or DRAFT_LABEL
def count_rules(ct):
    """control_totals.counts as a list of {column, values, where}. Accepts the flat {column: {value: count}} form too."""
    c = (ct or {}).get("counts") or {}
    if isinstance(c, dict): return [{"column": k, "values": v, "where": None} for k, v in c.items()]
    return [{"column": r.get("column"), "values": r.get("values") or {}, "where": r.get("where")} for r in c]

def included(s=None):
    """Lower-case optional tool names explicitly requested (only from ALLOWABLE)."""
    s = S if s is None else s
    return {str(t.get("tool", "")).strip().lower() for t in (s.get("included_tools") or [])} & ALLOWABLE
def forbidden(s=None):
    """Regex of the platform terms still blocked for this spec."""
    allow = included(s)
    return re.compile(r"\b(" + "|".join(re.escape(t) for t in TERMS if t.lower() not in allow) + r")\b", re.I)
FORBIDDEN = forbidden()

# ---- core / bonus naming (the ONLY place that decides labels, file names and gate levels)
def is_bonus(n): return n in BONUS
def label(n):
    """Learner/coach-facing name: Challenge 1-3, Bonus challenge 1-2."""
    return f"Bonus challenge {n-2}" if is_bonus(n) else f"Challenge {n+1}"
def short(n): return f"Bonus {n-2}" if is_bonus(n) else f"Ch {n+1}"
def tag(n): return f"BONUS {n-2}" if is_bonus(n) else f"CH {n+1}"
def fname(n): return f"bonus-{n-2}.html" if is_bonus(n) else f"challenge-{n+1}.html"
def cfname(n): return f"coach-bonus-{n-2}.html" if is_bonus(n) else f"coach-{n+1}.html"
def need(n):
    """Gate level that opens challenge n (0 = open from the start). Both bonus challenges open at level 3."""
    return min(n, 3)
def verify_level(n):
    """Level granted by the code given after challenge n is verified."""
    return n + 1
def version(n):
    """Agent version at the end of challenge n: v1-v3 for the core, 'v3 + bonus N' after a bonus."""
    return f"v{n+1}" if not is_bonus(n) else f"v3 + bonus {n-2}"
def bonus2_depends():
    return bool(S.get("bonus", {}).get("bonus2_builds_on_bonus1", False))
def opens(n):
    """What the code for challenge n opens, in plain words."""
    if n < 2: return label(n + 1)
    if n == 2: return "both bonus challenges and the Hack complete page"
    return f"nothing new; it marks {label(n)} as verified"
def minutes(n):
    c = S["challenges"][n] if n < len(S.get("challenges", [])) else {}
    d = S.get("experience", {}).get("bonus_minutes" if is_bonus(n) else "challenge_minutes", 30 if is_bonus(n) else 40)
    return int(c.get("minutes", d))

def check(s=S):
    """Structural rules of the fixed format. Returns a list of problems (empty = OK)."""
    e = []
    mode = experience_mode(s)
    if mode not in ("copilot", "agent"):
        e.append("experience.mode must be copilot or agent")
    if mode == "copilot" or "mode" in s.get("experience", {}):
        e.extend(check_features(s))
    if mode == "agent" and "mode" in s.get("experience", {}) and not s["experience"].get("request_quote"):
        e.append("agent mode requires the explicit user request quote")
    if mode == "copilot":
        if s.get("agent") or s.get("skills"):
            e.append("copilot mode cannot require an agent or agent skills")
        content = json.dumps({k: s.get(k) for k in (
            "experience", "story", "challenges", "personas", "diagram", "data", "coach", "finish",
        )}, ensure_ascii=False)
        if re.search(r"\b(?:agent builder|copilot agents?|(?:create|build|make|configure|use) an? agent)\b", content, re.I):
            e.append("copilot mode cannot require building or using an agent")
    ch = s.get("challenges", [])
    if len(ch) != 5: e.append(f"challenges: need exactly 5 (3 core + 2 bonus), found {len(ch)}")
    for i, c in enumerate(ch):
        if c.get("n") != i: e.append(f"challenges[{i}].n must be {i}")
        if len(c.get("work", [])) < 1: e.append(f"{label(i)}: persona work missing")
        if not c.get("coach", {}).get("evidence"): e.append(f"{label(i)}: coach.evidence missing")
        if not (c.get("requirements") or c.get("build")): e.append(f"{label(i)}: 'requirements' missing (what the solution must do, never how)")
        if mode == "copilot" and len(c.get("hints", [])) != 3:
            e.append(f"{label(i)}: provide three progressive hints")
        ex = c.get("explain", [])
        if not ex: e.append(f"{label(i)}: 'explain' missing (the 'In plain terms' box: 1-5 terms with what + why)")
        if len(ex) > 5: e.append(f"{label(i)}: 'explain' has {len(ex)} items; keep it to 5 or fewer")
        for x in ex:
            if not (isinstance(x, dict) and x.get("term") and x.get("what")):
                e.append(f"{label(i)}: every 'explain' item needs 'term' and 'what' (and ideally 'why')")
    if len(s.get("personas", [])) != 5: e.append("personas: need exactly 5")
    for p in s.get("personas", []):
        if len(p.get("short", [])) != 5: e.append(f"persona {p.get('key')}: 'short' needs 5 lines (Challenge 1-3, Bonus 1-2)")
    keys = {p["key"] for p in s.get("personas", [])}
    for c in ch:
        for w in c.get("work", []):
            if w.get("persona") not in keys: e.append(f"{label(c.get('n', 0))}: unknown persona {w.get('persona')}")
    sk = s.get("skills", [])
    byname = {x.get("name"): x for x in sk}
    if any(x.get("challenge") == 0 for x in sk): e.append("skills: Challenge 1 (agent v1) must have no skills")
    if mode == "agent" and not [x for x in sk if x.get("challenge") == 1]: e.append("skills: Challenge 2 must add the first core skill")
    core_sk = [x for x in sk if x.get("challenge") in CORE]
    if len(core_sk) > 3: e.append(f"skills: {len(core_sk)} skills in Challenges 1-3; keep the core to 3 or fewer so teams finish in time (move the rest to a bonus challenge)")
    if len(sk) > 8: e.append("skills: Agent Builder allows at most 8 skills per agent")
    for x in sk:
        if x.get("challenge") not in range(5): e.append(f"skill {x.get('name')}: challenge must be 1-4 (index)")
        for f in ("name", "purpose", "validation", "output", "tests", "paste"):
            if not x.get(f): e.append(f"skill {x.get('name')}: '{f}' missing")
        if not re.search(r"\b(VALIDATION|READINESS): FAIL\b", x.get("paste", "")):
            e.append(f"skill {x.get('name')}: paste text has no explicit 'VALIDATION: FAIL' stop")
        if "READINESS: PASS" in x.get("paste", "") and not is_bonus(x.get("challenge", 0)):
            e.append(f"skill {x.get('name')}: a READINESS check is bonus work; put it in a bonus challenge")
    for c in ch:
        for n in c.get("skillcards", []):
            if n not in byname: e.append(f"{label(c['n'])}: skillcard {n} not in skills")
            elif not is_bonus(c["n"]) and is_bonus(byname[n].get("challenge", 0)):
                e.append(f"{label(c['n'])}: core challenge uses bonus skill {n}; the main outcome must not need bonus work")
    bonus_sk = [x["name"] for x in sk if is_bonus(x.get("challenge", 0))]
    for c in ch[:3]:
        blob = json.dumps({k: c.get(k) for k in ("goal", "outcomes", "requirements", "build", "doneWhen")}, ensure_ascii=False)
        for nm in bonus_sk:
            if nm and nm in blob: e.append(f"{label(c['n'])}: names bonus skill {nm}; the main outcome must be complete without bonus work")
    it0 = s.get("intake") if isinstance(s.get("intake"), dict) else None
    files = s.get("data", {}).get("files", [])
    for f in files:
        nm = f.get("file")
        if f.get("source") and not f.get("control_totals"): e.append(f"data file {nm}: control_totals missing")
        rl = f.get("release", 0)
        if rl is None:
            if not f.get("protected"): e.append(f"data file {nm}: release null (coach only, never released) is only for protected files")
        elif rl not in range(5): e.append(f"data file {nm}: release must be 0-4 (challenge index), or null for a protected coach-only file")
        if f.get("protected") and not f.get("held_back"): e.append(f"data file {nm}: a protected file (answer key, reference counts) must be held_back")
        if f.get("origin", "brief") not in ("brief", "added"): e.append(f"data file {nm}: origin must be 'brief' or 'added'")
        if f.get("broken_test"):
            if f.get("held_back") or f.get("protected"): e.append(f"data file {nm}: the broken test file is a learner file (not held back or protected)")
            if it0 and f.get("origin") != "added": e.append(f"data file {nm}: the broken test file is an addition: origin must be 'added'")
        if f.get("practice_slice") and (f.get("held_back") or f.get("protected")): e.append(f"data file {nm}: a practice slice is a learner file (not held back or protected)")
        ct = f.get("control_totals") or {}
        if ct.get("basis") not in (None, "stated", "counted", "reference"): e.append(f"data file {nm}: control_totals.basis must be stated, counted or reference")
        if it0 and f.get("origin", "brief") == "brief" and f.get("source") and not ct.get("basis"):
            e.append(f"data file {nm}: control_totals.basis missing (stated = the brief gives the count; reference = from reference counts; counted = no count stated, counted from the file)")
        c = ct.get("counts")
        if c is not None and not isinstance(c, (dict, list)): e.append(f"data file {nm}: control_totals.counts must be {{column: {{value: count}}}} or a list of {{column, values, where}}")
        if isinstance(c, list):
            for r in c:
                if not (isinstance(r, dict) and r.get("column") and isinstance(r.get("values"), dict)): e.append(f"data file {nm}: every counts entry needs 'column' and 'values' {{value: count}}")
                elif r.get("where") is not None and not isinstance(r.get("where"), dict): e.append(f"data file {nm}: counts 'where' must be {{column: value or [values]}}")
        for d in f.get("dictionary") or []:
            if d.get("type") and str(d["type"]).lower() not in DTYPES: e.append(f"data file {nm}: dictionary type '{d['type']}' for {d.get('column')} (use one of {', '.join(DTYPES)})")
    if it0 and files and not [f for f in files if f.get("broken_test")]:
        e.append("data: an intake build needs the deliberately broken test file, flagged broken_test: true")
    for d in s.get("data", {}).get("docs", []):
        if d.get("release", 0) not in range(5): e.append(f"data doc {d.get('file')}: release must be 0-4 (challenge index)")
    sp = s.get("experience", {}).get("sharepoint")
    if sp is not None and not isinstance(sp, dict): e.append("experience.sharepoint must be an object or null (null = repository-only delivery or a review draft)")
    # time: the three core challenges must fit the session
    ex = s.get("experience", {})
    sess = ex.get("session_minutes")
    if not isinstance(sess, (int, float)): e.append("experience.session_minutes missing (whole session length in minutes)")
    else:
        co = s.get("coach", {})
        k, wr = int(co.get("kickoff_minutes", 10)), int(co.get("wrap_minutes", 20))
        core = sum(minutes(n) for n in CORE) if len(ch) == 5 else 0
        if k + core + wr > sess:
            e.append(f"time: kickoff {k} + core {core} + wrap-up {wr} = {k+core+wr} min, over the {sess}-minute session. Cut core scope or move work to a bonus challenge")
    # intake brief (input c): platform fit, review-draft label, brief-included tools
    it = s.get("intake")
    if it is not None and not isinstance(it, dict): e.append("intake: must be an object or null")
    elif it:
        fit = it.get("platform_fit")
        if fit == "not-a-fit": e.append("intake.platform_fit is not-a-fit: stop before building and recommend the Azure/GitHub builder")
        elif fit not in FITS: e.append(f"intake.platform_fit must be one of {', '.join(FITS)} (not-a-fit stops the build)")
        if fit == "partial" and not it.get("review_draft"): e.append("intake: a 'partial' platform fit builds only as a review draft (review_draft: true)")
        if it.get("review_draft"):
            lbl = it.get("draft_label") or DRAFT_LABEL
            for where, txt in (("story.headline", s.get("story", {}).get("headline", "")), ("coach.title", s.get("coach", {}).get("title", ""))):
                if lbl not in (txt or ""): e.append(f"intake.review_draft: {where} must carry the label '{lbl}'")
    tools = s.get("included_tools") or []
    for t in tools:
        nm = str(t.get("tool", "")).strip()
        if nm.lower() not in ALLOWABLE: e.append(f"included_tools: '{nm}' can never be included (allowed: code-first, Copilot Studio, Cowork, Power Automate)")
        if not t.get("quote"): e.append(f"included_tools: '{nm}' needs the brief quote that requires it")
    hits = sorted({m.group(0) for m in forbidden(s).finditer(json.dumps(s, ensure_ascii=False))})
    if hits: e.append(f"forbidden platform terms in spec: {', '.join(hits)}")
    def _content(o):   # '_note' / '_readme' / '_plan' keys are guidance for the author, never rendered
        if isinstance(o, dict): return {k: _content(v) for k, v in o.items() if not str(k).startswith("_")}
        if isinstance(o, list): return [_content(v) for v in o]
        return o
    left = sorted(set(re.findall(r"<<[^<>]{0,40}", json.dumps(_content(s), ensure_ascii=False))))
    if left: e.append(f"spec still holds {len(left)} <<PLACEHOLDER>> values, e.g. {left[0]}")
    # solution diagram: M365-only nodes, every node/edge tagged 0-4, labels short enough to read at page width
    dg = s.get("diagram", {}); kinds = {"persona","source","library","list","excel","agent","copilot","review","output","identity"}
    if mode == "copilot" and any(n.get("kind") == "agent" for n in dg.get("nodes", [])):
        e.append("diagram: agent nodes require agent mode")
    ids = {n.get("id") for n in dg.get("nodes", [])} | {x.get("name") for x in sk}
    if not dg.get("nodes"): e.append("diagram.nodes missing: derive the finished solution diagram from the hack")
    for n in dg.get("nodes", []):
        if n.get("kind") not in kinds: e.append(f"diagram node {n.get('id')}: kind must be one of {sorted(kinds)} (skills come from 'skills')")
        if n.get("ch") not in range(5): e.append(f"diagram node {n.get('id')}: ch must be 0-4 (challenge index)")
        if len(n.get("title", "")) > 24: e.append(f"diagram node {n.get('id')}: title over 24 chars")
        if len(n.get("sub", "")) > 32 and n.get("kind") not in ("identity", "agent"): e.append(f"diagram node {n.get('id')}: sub over 32 chars")
    if not [n for n in dg.get("nodes", []) if n.get("kind") == "library" and n.get("ch") == 0]:
        e.append("diagram: Challenge 1 needs the source-of-truth library node")
    if dg.get("nodes") and not [n for n in dg.get("nodes", []) if n.get("kind") == "output" and n.get("ch") in CORE]:
        e.append("diagram: the main outcome (an 'output' node) must be built in Challenges 1-3, not in a bonus")
    for ed in dg.get("edges", []):
        if ed.get("from") not in ids or ed.get("to") not in ids: e.append(f"diagram edge {ed.get('from')}->{ed.get('to')}: unknown node")
        if ed.get("ch") not in range(5): e.append(f"diagram edge {ed.get('from')}->{ed.get('to')}: ch must be 0-4")
        if len(ed.get("label", "")) > 16: e.append(f"diagram edge {ed.get('from')}->{ed.get('to')}: label over 16 chars")
    for n in range(5):
        if not [x for x in dg.get("nodes", []) + dg.get("edges", []) if x.get("ch") == n] and not [x for x in sk if x.get("challenge") == n]:
            e.append(f"diagram: nothing tagged for {label(n)}; every challenge must add a part")
    for x in sk:
        if len(x.get("name", "")) > 26: e.append(f"skill {x.get('name')}: name over 26 chars (diagram)")
        if len(x.get("validation_short", "")) > 30: e.append(f"skill {x.get('name')}: validation_short over 30 chars")
    return e

# ---- convenience views used by the generators
EXP = S["experience"]; STORY = S["story"]; AGENT = S.get("agent") or {}
CH = S["challenges"]; SKILLS = S.get("skills") or []; PERSONAS = S["personas"]
P = {p["key"]: p for p in PERSONAS}
SK = {x["name"]: x for x in SKILLS}
CHT = [c["title"] for c in CH]
WORK = {c["n"]: [(w["persona"], w["work"], w["evidence"]) for w in c["work"]] for c in CH}
def skills_on(n):
    """Skills on the agent at the end of challenge n (core is cumulative; a bonus adds to the finished core)."""
    if not is_bonus(n): return [x for x in SKILLS if x["challenge"] <= n]
    extra = {n} | ({3} if n == 4 and bonus2_depends() else set())
    return [x for x in SKILLS if x["challenge"] in CORE or x["challenge"] in extra]
def skill_count(n): return len(skills_on(n))
def plural(k, w="skill"): return f"{k} {w}{'' if k == 1 else 's'}"
MIN = EXP.get("challenge_minutes", 40)
# Two packs, two repositories: the learner pack (learner repository, may be public) and the coach pack (private coach
# repository). The coach site links to the learner pages at experience.learner_url, else at a sibling 'learner' folder.
LEARNER_HREF = (EXP.get("learner_url") or "../../learner").rstrip("/") + "/"
DELIVERIES = os.path.join(DIR, "deliveries.json")
def deliveries():
    try: return json.load(open(DELIVERIES, encoding="utf-8")).get("deliveries", [])
    except (OSError, ValueError): return []
CORE_MIN = sum(minutes(n) for n in CORE)

if __name__ == "__main__":
    probs = check()
    print("\n".join(probs) if probs else f"spec OK: {PATH}")
    raise SystemExit(1 if probs else 0)
