# Plain-language + requirements-only check on a content spec, run BEFORE anything is built or delivered.
# It reads the spec (not the built pages), so the text of locked, encrypted challenges is checked too.
# Usage (from the run folder, S=<skill>/scripts): python3 $S/readability.py [--spec spec/content-spec.json] [--json]
# Exit 1 on any FAIL. pack.py runs the same check and refuses to build on a FAIL.
#
# Learner text (target about US grade 6-8):
#   FAIL  a challenge's text averages above grade 9 (Flesch-Kincaid), WARN above grade 8;
#         any single field of 15+ words above grade 12 FAILs, above grade 9 WARNs
#   FAIL  a sentence over 30 words, WARN over 20
#   FAIL  jargon, idioms or rarely used phrases (JARGON list, with a plain swap)
#   FAIL  step-by-step or click-path wording in a challenge's main text or explainer (requirements only)
#   WARN  harder words with a common swap (PLAIN list), passive voice, long words
#   WARN  a technical term used in a challenge before any "In plain terms" box has explained it
#   WARN  a challenge reads more than 2 grades below the 6-8 target (below grade 4: too simple or choppy)
# Quoted words are exempt from the jargon FAIL: text in quotation marks, <q>...</q>, <code>...</code> or a span marked
# class="quoted" (for example a list of phrases the agent must never use). Status tokens such as VALIDATION: FAIL or
# READINESS: PASS count as one word, and file names (.xlsx, .docx, .pdf ...) count as one easy word.
# Passive voice = a form of be/get + a past participle; "is/are <adjective>" (a colour or a state) is not passive.
# Coach text: WARN only (grade above 12, sentences over 35 words, idioms). Coaches may keep needed technical terms.
# Product names (Microsoft 365, Agent Builder, SharePoint ...) and the spec's own names (agent, personas,
# skills, files) count as one easy word, so required names don't push the grade up.
import json, os, re, sys, html as H
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

JARGON = {
 "leverage": "use", "utilize": "use", "utilise": "use", "utilization": "use", "synergy": "working together",
 "paradigm": "model", "holistic": "whole", "operationalize": "put to work", "actionable": "you can act on",
 "circle back": "come back to", "touch base": "check in", "low-hanging fruit": "easy wins", "move the needle": "make a difference",
 "boil the ocean": "do too much", "out of the box": "built in", "deep dive": "close look", "best-in-class": "best",
 "north star": "main goal", "heavy lifting": "hard work", "game changer": "big change", "at the end of the day": "in the end",
 "in a nutshell": "in short", "ballpark": "rough", "under the hood": "inside", "baked in": "built in", "net-net": "in short",
 "going forward": "from now on", "i.e.": "that is", "e.g.": "for example", "etc.": "and so on", "vis-à-vis": "about",
 "per se": "by itself", "ad hoc": "one-off", "de facto": "actual", "pursuant to": "under", "aforementioned": "this",
 "henceforth": "from now on", "herein": "here", "thereof": "of it", "whereby": "so that", "notwithstanding": "even so",
 "commensurate": "equal", "in lieu of": "instead of", "prior to": "before", "subsequent to": "after", "in order to": "to",
 "with respect to": "about", "in terms of": "for", "a number of": "some", "facilitate": "help or run", "endeavor": "try",
 "endeavour": "try", "ascertain": "find out", "commence": "start", "terminate": "end or stop", "remediate": "fix",
 "adjudicate": "decide", "idempotent": "safe to repeat", "deterministic": "always the same", "orchestrate": "coordinate",
 "instantiate": "create", "canonical": "standard", "heuristic": "rule of thumb", "provenance": "where it came from",
 "attestation": "sign-off", "granular": "detailed", "robust": "strong", "stakeholder": "person involved",
 "stakeholders": "people involved", "deliverable": "result", "deliverables": "results", "end-to-end": "from start to finish",
 "best practice": "good way", "best practices": "good ways", "empower": "let", "streamline": "simplify", "seamless": "smooth",
 "seamlessly": "smoothly", "cutting-edge": "new", "state-of-the-art": "newest", "mission-critical": "vital", "value-add": "benefit",
 "ecosystem": "set of tools", "enablement": "help", "ideate": "come up with ideas", "learnings": "lessons", "key takeaways": "main points",
 "lean in": "commit", "unpack": "explain", "drill down": "look closer", "spin up": "set up", "double-click on": "look closer at",
 "ergo": "so", "albeit": "though", "whilst": "while", "amongst": "among", "thus": "so", "hence": "so",
}
PLAIN = {
 "ensure": "make sure", "additional": "more", "approximately": "about", "obtain": "get", "sufficient": "enough",
 "numerous": "many", "demonstrate": "show", "assist": "help", "regarding": "about", "indicate": "show", "modify": "change",
 "initial": "first", "subsequently": "later", "identify": "find or name", "implement": "build or put in place", "reconcile": "check the totals match",
 "configure": "set up", "configuration": "setup", "artifact": "item or file", "artefact": "item or file", "ingest": "load",
 "schema": "column layout", "governance": "rules and oversight", "mitigate": "reduce", "criteria": "tests it must pass", "parameters": "settings",
 "functionality": "feature", "capability": "ability", "prerequisite": "what you need first",
 "authoritative": "official", "comprehensive": "full", "consequently": "so", "nevertheless": "still",
 "furthermore": "also", "moreover": "also", "therefore": "so", "accordingly": "so", "purchase": "buy",
 "objective": "goal", "optimal": "best", "optimize": "improve",
 "discrepancy": "difference", "anomaly": "odd result", "remediation": "fix", "provisioned": "set up",
}
# technical ideas that need a plain explanation the first time a challenge uses them
TECH = {
 "validation step": r"\bvalidat(e|es|ed|ion|ing)\b", "control totals": r"\bcontrol[- ]totals?\b", "manifest": r"\bmanifest\b",
 "source of truth": r"\bsource[- ]of[- ]truth\b", "citation": r"\bcit(e|es|ed|ation|ations|ing)\b", "permissions": r"\bpermissions?\b",
 "library": r"\blibrar(y|ies)\b", "prompt": r"\bprompts?\b", "trigger": r"\btrigger(s|ed)?\b", "Evidence Log": r"\bevidence log\b",
 "Code interpreter": r"\bcode interpreter\b", "guardrail": r"\bguardrails?\b", "refusal": r"\brefus(al|als|e|es)\b",
 "metadata": r"\bmetadata\b", "packet": r"\bpackets?\b", "security group": r"\b(security|team) groups?\b",
 "content approval": r"\bcontent approval\b", "evaluation": r"\bevaluations?\b", "prompt injection": r"\binjection\b",
 "readiness check": r"\breadiness\b", "grounding": r"\bground(ed|ing)\b", "instructions": r"\binstructions\b",
}
PRE_EXPLAINED = {"agent", "skill", "knowledge source", "persona"}     # explained on the learner home page by the engine
CLICK = re.compile(r"›|\bclick(s|ed|ing)?\b|\btap\b|\bnavigate\b|\bgo to the\b|\b(button|menu|tab|dropdown|drop-down)\b|\bstep \d+\b|\bfirst,? (open|go|select)\b|\bthen (click|select|open|choose)\b", re.I)
# PLAIN swaps must keep the meaning in domain use; a word with a precise domain meaning (for example escalate, requirement,
# provision) is not listed, because a swap would change what the text says.
PASSIVE = re.compile(r"\b(am|is|are|was|were|be|been|being|get|gets|got|gotten|getting)\s+(\w{2,}ed|made|done|built|set|kept|shown|seen|given|taken|known|found|held|left|put|sent|told|paid|written|run|read|chosen|drawn|hidden|broken)\b", re.I)
NOT_PARTICIPLE = {"red", "bed", "shed", "need", "speed", "seed", "feed", "breed", "hundred", "sacred", "naked", "wicked", "rugged",
                  "kindred", "hatred", "rated", "aged", "beloved", "embed", "proceed", "exceed", "succeed", "indeed", "weed", "steed", "greed"}
STATUS = re.compile(r"\b[A-Z][A-Z_]{2,}:\s*[A-Z][A-Z_/]{1,}\b")       # VALIDATION: FAIL, READINESS: PASS/FAIL
QTAGS = re.compile(r'<q>.*?</q>|<span class="quoted">.*?</span>', re.S)
QUOTES = re.compile(r'"[^"\n]{1,200}"|“[^”\n]{1,200}”|(?<![\w])\'[^\'\n]{1,200}\'(?![\w])|‘[^’\n]{1,200}’')
PRODUCTS = ["Microsoft 365 Copilot", "Microsoft Entra ID", "Microsoft 365", "Agent Builder", "SharePoint", "OneDrive",
            "Copilot", "Microsoft", "Excel", "Lists", "Teams", "Entra", "Code interpreter", "Evidence Log", "Purview"]

def strip(t):
    t = re.sub(r"<code>.*?</code>", " Xcode ", str(t), flags=re.S)
    t = re.sub(r"<(li|br|p|div|tr|h\d)[^>]*>", ". ", t)
    t = re.sub(r"<[^>]+>", " ", t)
    return H.unescape(t)

def syl(w):
    w = w.lower().strip("'’")
    if not w: return 0
    if re.fullmatch(r"[\d.,%]+", w): return 1
    if len(w) <= 3: return 1
    w = re.sub(r"(?:[^laeiouy]es|ed|[^laeiouy]e)$", "", w); w = re.sub(r"^y", "", w)
    return max(1, len(re.findall(r"[aeiouy]{1,2}", w)))

class Text:
    def __init__(self, names):
        names = sorted(set(n for n in names if n and len(n) > 2), key=len, reverse=True)
        self.names = [re.compile(re.escape(n), re.I) for n in PRODUCTS + names]
    def prep(self, t):
        t = strip(t)
        for rx in self.names: t = rx.sub("Name", t)
        t = re.sub(r"\b[\w.-]+\.(xlsx|xlsm|xls|csv|txt|md|zip|html|docx|doc|pptx|ppt|pdf|json)\b", "Name", t, flags=re.I)
        t = STATUS.sub("Name", t)
        return t
    def sentences(self, t):
        t = self.prep(t)
        out = []
        for s in re.split(r"(?<=[.!?:;])\s+|\.\s*\.|\n+", t):
            ws = re.findall(r"[A-Za-z][A-Za-z'’-]*|\d[\d,.%]*", s)
            if ws: out.append(ws)
        return out

def grade(sents):
    W = sum(len(s) for s in sents); S = len(sents)
    if not W: return 0.0, 0
    sy = sum(syl(w) if w != "Name" else 1 for s in sents for w in s)
    return round(0.39 * (W / S) + 11.8 * (sy / W) - 15.59, 1), W

def run(S):
    from spec import label as L
    names = [(S.get("agent") or {}).get("name", "")] + [p.get("label", "") for p in S.get("personas", [])] \
          + [p.get("example_name", "") for p in S.get("personas", [])] + [x.get("name", "") for x in S.get("skills", [])] \
          + [n.get("title", "") for n in S.get("diagram", {}).get("nodes", [])] + [S.get("experience", {}).get("brand", ""), S.get("experience", {}).get("org", "")]
    T = Text(names); fail, warn, groups = [], [], []
    explained = set(PRE_EXPLAINED)

    def scan(where, text, who="learner", click="off"):
        """click: 'fail' (main challenge text), 'warn' (hints), 'off'."""
        raw = strip(text); low = " " + raw.lower() + " "
        unq = " " + QUOTES.sub(" ", strip(QTAGS.sub(" ", str(text or "")))).lower() + " "     # quoted words are exempt from the jargon FAIL
        for j, plain in JARGON.items():
            if re.search(r"(?<![\w-])" + re.escape(j) + r"(?![\w-])", unq):
                (fail if who == "learner" else warn).append(f"{where}: jargon '{j}' -> say '{plain}'")
        if who == "learner":
            for j, plain in PLAIN.items():
                if re.search(r"\b" + re.escape(j) + r"\b", low): warn.append(f"{where}: harder word '{j}' -> try '{plain}'")
            for m in PASSIVE.finditer(raw):
                if m.group(2).lower() not in NOT_PARTICIPLE: warn.append(f"{where}: passive voice '{m.group(0)}' -> say who does it")
            if click != "off":
                m = CLICK.search(raw)
                if m: (fail if click == "fail" else warn).append(f"{where}: step-by-step or click-path wording '{m.group(0)}'. Say what is needed, not how")
        lim_w, lim_f = (20, 30) if who == "learner" else (35, 999)
        if who == "learner":
            g, wc = grade(T.sentences(text))
            if wc >= 15 and g > 12: fail.append(f"{where}: reads at grade {g} (target 6-8). Rewrite in short, everyday sentences")
            elif wc >= 15 and g > 9: warn.append(f"{where}: reads at grade {g} (target 6-8)")
        for s in T.sentences(text):
            if len(s) > lim_f: fail.append(f"{where}: sentence of {len(s)} words (max 30): '{' '.join(s[:10])} …'")
            elif len(s) > lim_w: warn.append(f"{where}: long sentence ({len(s)} words; aim for 20 or fewer): '{' '.join(s[:8])} …'")
        return T.sentences(text)

    def group(name, parts, who="learner"):
        sents = []
        for where, text, click in parts:
            if text: sents += scan(f"{name} / {where}", text, who, click)
        g, wc = grade(sents)
        longw = sorted({w for s in sents for w in s if w != "Name" and not w.isupper() and syl(w) >= 4})
        groups.append({"group": name, "who": who, "grade": g, "words": wc, "sentences": len(sents), "long_words": longw[:12]})
        if who == "learner" and wc >= 40:
            if g > 9: fail.append(f"{name}: reading grade {g} (target 6-8, max 9). Use shorter sentences and everyday words")
            elif g > 8: warn.append(f"{name}: reading grade {g} (target 6-8)")
        if who == "coach" and wc >= 40 and g > 12: warn.append(f"{name} (coach): reading grade {g}; keep coach text plain too")
        if who == "learner" and wc >= 40 and name.startswith(("Challenge", "Bonus")) and g < 4:
            warn.append(f"{name}: reading grade {g} is more than 2 grades below the 6-8 target. Join very short sentences so the text reads naturally")
        if who == "learner" and len(longw) > 6: warn.append(f"{name}: many long words ({', '.join(longw[:6])} …). Swap for shorter ones where you can")

    st = S.get("story", {})
    group("Story", [("headline", st.get("headline"), "off"), ("hero", st.get("hero"), "off"), ("lede", st.get("lede"), "off"),
                    ("paragraphs", " ".join(st.get("paragraphs", [])), "off"), ("scenario", st.get("scenario"), "off"), ("scope", st.get("scope_html"), "off")])
    sk = S.get("skills", [])
    for c in S.get("challenges", []):
        n = c.get("n", 0); nm = L(n)
        rq = c.get("requirements") or c.get("build") or []
        mine = [x for x in sk if x.get("challenge") == n]
        ex = c.get("explain", [])
        parts = [("desc", c.get("desc"), "fail"), ("outcome", c.get("outcome"), "fail"), ("recap", c.get("recap"), "off"),
                 ("goal", c.get("goal"), "fail"), ("outcomes", ". ".join(c.get("outcomes", [])), "fail"),
                 ("requirements", ". ".join(f"{a}. {b}" for a, b in rq), "fail"), ("doneWhen", ". ".join(c.get("doneWhen", [])), "fail"),
                 ("learn", ". ".join(c.get("learn", [])), "off"), ("why", c.get("why"), "off"), ("start", c.get("start"), "off"),
                 ("increment", c.get("increment"), "fail"), ("keep", c.get("keep"), "off"),
                 ("hints", ". ".join(f"{a}. {b}" for a, b in c.get("hints", [])), "warn"), ("stretch", c.get("stretch"), "warn"),
                 ("fallback", c.get("fallback"), "warn"), ("summary", c.get("summary"), "off"),
                 ("work", ". ".join(f"{w.get('work')}. {w.get('evidence')}" for w in c.get("work", [])), "warn"),
                 ("explain", ". ".join(f"{x.get('term')}. {x.get('what')}. {x.get('why','')}" for x in ex), "fail")]
        for x in mine:
            parts.append((f"skill {x.get('name')}", ". ".join([x.get("purpose", ""), ". ".join(x.get("requirements", [])), x.get("validation", ""), x.get("output", "")]), "fail"))
        group(nm, parts)
        for x in ex:
            ws = [len(s) for s in T.sentences(x.get("what", ""))]
            if len(ws) > 2: warn.append(f"{nm} / explain '{x.get('term')}': keep 'what' to 1-2 short sentences")
            if not x.get("why"): warn.append(f"{nm} / explain '{x.get('term')}': add 'why' (why it matters)")
        # technical terms must be explained (in this challenge's box or an earlier one) before they are relied on
        for x in ex:
            t = x.get("term", "").lower(); explained.add(t)
            for k, rx in TECH.items():
                if re.search(rx, t, re.I): explained.add(k.lower())
        main = strip(" ".join([c.get("goal", ""), " ".join(c.get("outcomes", [])), " ".join(f"{a} {b}" for a, b in rq), " ".join(c.get("doneWhen", []))]
                              + [" ".join([x.get("purpose", ""), x.get("validation", "")]) for x in mine]))
        for k, rx in TECH.items():
            if k.lower() not in explained and re.search(rx, main, re.I):
                warn.append(f"{nm}: uses '{k}' but no 'In plain terms' box explains it yet. Add it to {nm}'s explain list")
    pe = S.get("personas", [])
    group("Personas", [(p.get("key", "?"), ". ".join([p.get("mission", ""), p.get("owns", ""), p.get("can", ""), p.get("cannot", "")] + p.get("short", [])), "off") for p in pe])
    fin = S.get("finish", {})
    group("Hack complete page", [("summary", fin.get("summary"), "off"), ("regression", ". ".join(fin.get("regression", [])), "off"),
                                 ("debrief", ". ".join(fin.get("debrief", [])), "off"), ("cleanup", fin.get("cleanup"), "off")])
    pol = S.get("policy") or {}
    group("Other learner text", [("policy", (pol.get("intro", "") + " " + pol.get("html", "")), "off"), ("team", S.get("team", {}).get("separation_note"), "off"),
                                 ("architecture", S.get("architecture", {}).get("lede"), "off"),
                                 ("components", ". ".join(f"{x.get('component')}. {x.get('role')}" for x in S.get("components", [])), "off"),
                                 ("limits", ". ".join(f"{x.get('limit')}. {x.get('todo')}" for x in S.get("limits", [])), "off")])
    for c in S.get("challenges", []):
        k = c.get("coach", {})
        group(f"Coach: {L(c.get('n', 0))}", [("objective", k.get("objective"), "off"), ("goals", ". ".join(k.get("goals", [])), "off"),
              ("evidence", ". ".join(k.get("evidence", [])), "off"), ("talking", ". ".join(k.get("talking", [])), "off"),
              ("blockers", ". ".join(f"{a}. {b}" for a, b in k.get("blockers", [])), "off"), ("release_message", k.get("release_message"), "off"),
              ("escalation", k.get("escalation"), "off"), ("fallback", k.get("fallback"), "off"), ("debrief", k.get("debrief"), "off")], who="coach")
    co = S.get("coach", {})
    group("Coach: guide", [("intro", co.get("intro"), "off"), ("kickoff", co.get("kickoff"), "off"), ("debrief", ". ".join(co.get("debrief", [])), "off"), ("cleanup", co.get("cleanup"), "off")], who="coach")
    return {"fail": fail, "warn": warn, "groups": groups}

if __name__ == "__main__":
    import spec
    r = run(spec.S)
    if "--json" in sys.argv:
        print(json.dumps(r, indent=1, ensure_ascii=False))
    else:
        print(f"Plain-language check: {spec.PATH}")
        for g in r["groups"]:
            if not g["words"]: continue
            tgt = "target 6-8" if g["who"] == "learner" else "coach, max 12"
            print(f"  {g['group']:<28} grade {g['grade']:>4} ({tgt}) · {g['words']} words · {g['sentences']} sentences")
        for f in r["fail"]: print("FAIL", f)
        for x in r["warn"]: print("WARN", x)
        print(f"{len(r['fail'])} FAIL, {len(r['warn'])} WARN: " + ("FAIL" if r["fail"] else "PASS"))
    sys.exit(1 if r["fail"] else 0)
