# Coach site build (coach pack: coach/coach-site): index, coach-1..3 (core), coach-bonus-1..2, copy.html. Purple/teal theme via body.coach.
# Every scenario string comes from the content spec; codes come from gate.py (gate.json).
import os
from icons import icon
from layout import page, crumb, callout, table, done, details, pager, explain
import copykit, blueprint, diagrams, gate, spec
from spec import S, CH, SKILLS, PERSONAS, P, WORK, AGENT, EXP
from spec import label as L, short, fname, cfname, is_bonus, minutes, opens

SITE = spec.LEARNER_HREF      # learner pages: experience.learner_url, else the sibling learner pack folder
JS = """<script>
(function(){
function fb(t){var a=document.createElement("textarea");a.value=t;a.setAttribute("readonly","");a.style.position="fixed";a.style.opacity="0";document.body.appendChild(a);a.select();try{document.execCommand("copy");}catch(e){}document.body.removeChild(a);}
function cp(t,b){var o=b.getAttribute("data-label")||b.textContent;b.setAttribute("data-label",o);function ok(){b.textContent="Copied";b.classList.add("done");setTimeout(function(){b.textContent=o;b.classList.remove("done");},1600);}
 if(navigator.clipboard&&window.isSecureContext){navigator.clipboard.writeText(t).then(ok,function(){fb(t);ok();});}else{fb(t);ok();}}
document.querySelectorAll("[data-reveal]").forEach(function(b){b.addEventListener("click",function(){var on=b.getAttribute("aria-pressed")!=="true";
 document.querySelectorAll(b.getAttribute("data-reveal")).forEach(function(c){c.classList.toggle("hide",!on);});b.setAttribute("aria-pressed",on?"true":"false");b.textContent=on?"Hide":"Show";});});
document.querySelectorAll("[data-copy]").forEach(function(b){b.addEventListener("click",function(){cp(b.getAttribute("data-copy"),b);});});
document.querySelectorAll("[data-copy-from]").forEach(function(b){b.addEventListener("click",function(){var e=document.querySelector(b.getAttribute("data-copy-from"));if(e)cp(e.textContent,b);});});
})();
</script>"""
C = S["coach"]
COPILOT = spec.experience_mode(S) == "copilot"

def progress(n):
    return "Copilot Chat and apps" if COPILOT else f"Agent {spec.version(n)} · {spec.plural(spec.skill_count(n))}"

def delivery_line():
    d = gate.DELIVERY or {}
    if not d: return ""
    return f' This build is for delivery <b>{d.get("id","")}</b> ({d.get("date","")}), code set <code>{gate.CODESET}</code>. Codes from other deliveries do not open these pages.'
def band(): return callout("info","coach","Coach material — private coach repository",f"<p>This guide holds the unlock codes and expected results. It lives only in the <b>private coach repository</b> (or a location only coaches can open). Never put it, or anything from the coach pack, in the learner repository or any public repository.{delivery_line()}</p>")
def pcell(k):
    p = P[k]
    return f'<span class="pcell"><span class="av sm" style="background:{p["color"]}" aria-hidden="true">{p["initials"]}</span>{p["label"]}</span>'
def chk(items):
    return '<ul class="chk">'+''.join(f'<li><input type="checkbox" aria-label="Verified"><span>{i}</span></li>' for i in items)+'</ul>'
def codebox(n, cls="cb"):
    return f'''<div class="codebox">{icon("key",22)}<span class="code hide {cls}">{gate.CODES[n]}</span>
<button type="button" data-reveal=".{cls}" aria-pressed="false">Show</button><button type="button" data-copy="{gate.CODES[n]}">Copy</button>
<span style="font-size:13px;color:var(--fg2)">Type it on the team’s <b>{L(n)}</b> page after you check their work · {"opens " + opens(n) if n < 3 else opens(n)}</span></div>'''
def totals(fs):
    rows = []
    for f in fs:
        t = f.get("control_totals", {})
        rows.append([f"<code>{f['file']}</code>", f.get("sheet", "—"), t.get("rows", "—"), t.get("columns", "—"),
                     "; ".join(f"{k} {v:,}" if isinstance(v, (int, float)) else f"{k} {v}" for k, v in t.get("sums", {}).items()) or "—"])
    return table(["File","Sheet","Rows","Columns","Control sums"], rows)

def deliveries_table():
    rows = [[d.get("id",""), d.get("date",""), f'<code>{d.get("code_set_id","")}</code>', "current" if d.get("status") == "current" else "retired — its codes open nothing"] for d in spec.deliveries()]
    if not rows: return ""
    return "<h3>Deliveries</h3><p>Each delivery has its own code set. Run the new-delivery step before each new cohort.</p>" + table(["Delivery","Date","Code set","Status"], rows)

def build(outdir, h2):
    os.makedirs(outdir, exist_ok=True)
    def w(name, html): open(os.path.join(outdir,name),"w",encoding="utf-8").write(html)
    def cpage(f, title, body, cr): return page(f, title, body, cr, site="coach", script=JS)
    files = [cfname(n) for n in range(5)]
    def ctile(c):
        n = c["n"]; ic = "star" if is_bonus(n) else c["icon"]
        tag = ' <span class="badge bonus">Bonus · optional</span>' if is_bonus(n) else ''
        return f'<a class="tile{" bonus" if is_bonus(n) else ""}" href="{files[n]}"><div class="t"><span class="ib">{icon(ic,20)}</span>{L(n)} — {c["title"]}{tag}</div><div class="d">{c["coach"]["objective"]}</div><div class="m"><span>{icon("clock",14)} {minutes(n)} min</span><span>{progress(n)}</span><span>{icon("key",14)} Code inside</span></div></a>'
    core_tiles = ''.join(ctile(c) for c in CH if not is_bonus(c["n"]))
    bonus_tiles = ''.join(ctile(c) for c in CH if is_bonus(c["n"]))
    skillrows = [[f'<code>{x["name"]}</code>', L(x["challenge"]) + (" (bonus)" if is_bonus(x["challenge"]) else ""), x["purpose"], x["validation"]] for x in SKILLS]
    coderows = [[f'<a href="{files[k]}">{L(k)} — {CH[k]["title"]}</a>', f'<code class="code hide allc" style="font-size:14px;font-weight:700">{c}</code>',
                 opens(k)[0].upper() + opens(k)[1:], f'<a href="{SITE}{fname(k)}">Coach check box on {L(k)}</a>'] for k,c in enumerate(gate.CODES)]
    prow = [[pcell(p["key"]), p["mission"], "; ".join(f"{short(n)}: " + (next((x[2] for x in WORK[n] if x[0]==p["key"]), "—")) for n in range(5))] for p in PERSONAS]
    kp = ''.join(f'<div class="kpi"><div class="v">{k["v"]}</div><div class="l">{k["l"]}</div></div>' for k in C.get("kpis", []))
    km, wm = int(C.get("kickoff_minutes", 10)), int(C.get("wrap_minutes", 20))
    agenda = [["Kickoff", f"{km} min", C.get("kickoff","Story, personas, team access check"), "—", "Lab files link (with manifest)", "—"]]
    agenda += [[f'<a href="{SITE}{fname(c["n"])}">{L(c["n"])}</a>', f'{minutes(c["n"])} min', c["coach"].get("agenda", c["title"]), progress(c["n"]), c["coach"].get("release_short","—"), f'{L(c["n"])} code'] for c in CH[:3]]
    agenda += [["<b>Hack complete</b>", f"<b>{spec.CORE_MIN} min of build time</b>", "Every team should reach this point", "Copilot" if COPILOT else "v3", "—", "—"]]
    agenda += [[f'<a href="{SITE}{fname(c["n"])}">{L(c["n"])} (optional)</a>', f'If time allows (~{minutes(c["n"])} min)', c["coach"].get("agenda", c["title"]), progress(c["n"]), c["coach"].get("release_short","—"), f'{L(c["n"])} code'] for c in CH[3:]]
    agenda += [[f'<a href="{SITE}finish.html">Wrap-up</a>', f"{wm} min", "Team demos, debrief, cleanup", "—", "—", "—"]]
    sess = EXP.get("session_minutes")
    spare = (sess - km - spec.CORE_MIN - wm) if isinstance(sess, (int, float)) else None
    sp = EXP.get("sharepoint") or {}
    def view(n):
        d = set(range(n)) if not is_bonus(n) else {0, 1, 2}
        return f'<div class="diagram">{diagrams.solution(done=d, now={n}, redact=False, label=f"{L(n)} view")}</div>'
    views = ''.join(details(f'{L(n)} view — what teams see while building it', view(n)) for n in range(5))
    setup = C.get("setup") or ([
     ["Confirm licenses and features", "Check the selected Copilot and Microsoft 365 app features in the event tenant."],
     ["Prepare team workspaces", "Give each team access to its own files and use individual accounts."],
     ["Rehearse the event", "Check the learner site, data and coach codes before the event."]
    ] if COPILOT else [
     ["Confirm licenses and features","Every participant has a Microsoft 365 Copilot license and can create agents in Agent Builder, add skills and turn on Code interpreter. Users can’t add skills in tenants that use Microsoft Purview Information Barriers."],
     ["Create one isolated workspace per team","One SharePoint team site (or Teams team) per team, where the team can create libraries and lists. Turn off “Anyone” links. Solo participants can use a folder in their own OneDrive."],
     ["Create team security groups","One group per role that needs different permissions. Each participant uses their own account; agents are shared with these groups only."],
     ["Share the Lab files link","Give teams the link to the <b>data</b> folder of the learner pages; it includes <code>data-manifest.xlsx</code>. Keep the coach repository private and release held-back files at the checkpoints below."],
     ["Rehearse the gate","Open the participant pages, enter the coach preview code on your device, then reset progress before teams start."]])
    timing = (f"<p>Core build time: <b>{spec.CORE_MIN} min</b> for Challenges 1–3"
              + (f", inside a {sess}-minute session (kickoff {km} min, wrap-up {wm} min, {spare} min spare)." if spare is not None else ".")
              + " Bonus challenges use only the spare time of teams that finish early.</p>")
    hub = f'''{band()}
<section class="hero">
<div class="chips"><span class="chip">{icon("coach",14)} Coach guide</span><span class="chip">{icon("flag",14)} 3 core challenges + 2 bonus</span><span class="chip">{icon("key",14)} Unlock codes</span><span class="chip">{icon("clock",14)} {EXP.get("duration","")}</span></div>
<h1>{C.get("title","Run the challenge")}</h1>
<p>{C.get("intro", "Teams use Copilot Chat and Microsoft 365 apps to solve the business problem." if COPILOT else "Every team builds one agent in Agent Builder. Challenges 1–3 solve the main problem; finishing Challenge 3 means the team has completed the hack. Two optional bonus challenges add stretch work for teams with time left. You check each challenge and unlock the next one with a code.")}</p>
</section>
<div class="corenote">{icon("trophy",22)}<div><b>Finishing Challenge 3 = hack complete.</b> Plan the event so every team gets there. If a team falls behind, use each challenge’s fallback checkpoint. Never push bonus work on a team that hasn’t finished Challenge 3.</div></div>
{timing}
<div class="kpis">{kp}</div>
{h2("diagram","The full solution","solution")}
<p>The core solution is complete after Challenge 3. The bonus challenges add the parts tagged <b>BONUS</b>.</p>
{blueprint.full()}
{views}
{h2("map","How to check and unlock","flow")}
<ol class="steps">
<li><h4>Teams start on the participant pages</h4><p>Share the <a href="{SITE}index.html">participant site</a>. Only the story, personas, architecture and Challenge 1 are open. Each page shows a <b>Solution blueprint</b> of the finished solution.</p></li>
<li><h4>A team says “done”</h4><p>Open the matching coach page. Tick the <b>Completion evidence</b> checklist against the team’s Evidence Log and screens, then tick each persona’s work. Ask the debrief question.</p></li>
<li><h4>All outcomes met: enter the code</h4><p>On the team’s screen, scroll to <b>Coach check</b> at the bottom of the challenge and type that challenge’s code. The Challenge 3 code opens <b>both</b> bonus challenges and the <b>Hack complete</b> page. A bonus code marks that bonus as done; it opens nothing new.</p></li>
<li><h4>Something missing: name it</h4><p>Name the unmet outcome, point to the matching hint and come back. Don’t give the code for partial work.</p></li>
</ol>
{h2("key","Unlock codes","codes")}
<p>Codes are case-insensitive. Enter the core codes in order. {"Bonus challenge 2 builds on Bonus challenge 1, so teams do them in order; the Bonus 2 code also marks Bonus 1 done." if spec.bonus2_depends() else "The two bonus codes work in any order."} <button type="button" class="chip" data-reveal=".allc" aria-pressed="false" style="cursor:pointer">Show</button></p>
{table(["Checked challenge","Code","What it does","Where to enter it"], coderows)}
<div class="codebox">{icon("unlock",22)}<span class="code hide mc" style="font-size:16px">{gate.MASTER}</span><button type="button" data-reveal=".mc" aria-pressed="false">Show</button>
<span style="font-size:13px;color:var(--fg2)"><b>Coach preview code</b> — opens every page on one device for rehearsal. Never give it to a team.</span></div>
{callout("warn","lock","The code is a facilitation gate, not security","<p>Participant pages store only wrapped keys, and progress lives in the browser. Your check of the team’s evidence is the real control. To start over on a device, use <b>Reset progress on this device</b> on the participant home page.</p>")}
{h2("people","Personas to check","personas")}
<p>{S.get("team",{}).get("separation_note","")}</p>
{table(["Persona","Mission","Evidence to look for, by challenge"], prow)}
{h2("clock","Event agenda")}
{table(["Block","Time","What happens","Work","Released evidence","Code at the end"], agenda)}
{h2("check","Before the event — setup checklist")}
<ol class="steps">{"".join(f"<li><h4>{a}</h4><p>{b}</p></li>" for a,b in setup)}</ol>
{h2("data","Where the files are")}
{table(["Pack and repository","Contents","Who"],[
 ["Learner pack → learner repository" + (f" ({EXP['learner_repo']})" if EXP.get("learner_repo") else ""),"The participant pages and <code>data/</code> (lab files and <code>data-manifest.xlsx</code>). No codes, answers or coach pages. May be public; it is the only repository a lab platform may publish","Everyone"],
 ["Coach pack → private coach repository" + (f" ({EXP['coach_repo']})" if EXP.get("coach_repo") else ""),"<code>coach-site/</code> (this guide, with the unlock codes), <code>held-back/</code>, evaluations, expected results, <code>deliveries.md</code> and <code>build/</code> (rebuild inputs and gate secrets)","Coaches only — a private repository that only the coach team can open"]])}
<p>A private repository does not by itself make a GitHub Pages site private (that depends on the organisation’s plan). Open this guide from a clone or download of the coach repository (double-click <code>coach-site/index.html</code>); it never needs Pages.</p>
{("<p>Optional copy for coaches in SharePoint: " + " › ".join(str(x) for x in (sp.get("site"), sp.get("library"), sp.get("folder")) if x) + ". Put coach material only in a location that only coaches can open.</p>") if any((sp or {}).values()) else ""}
{deliveries_table()}
{h2("coach","Coach pages — Challenges 1–3 (the hack)")}
<div class="grid g2">{core_tiles}</div>
{h2("star","Coach pages — bonus challenges (optional)")}
<div class="grid g2">{bonus_tiles}</div>
{"" if COPILOT else h2("sparkle","Skill progression") + table(["Skill","Added in","What it does","Validation step"], skillrows)}
{h2("copy","Copy center")}
<p>Release messages and reference material are on the <a href="copy.html"><b>Copy center</b></a> page.</p>
{h2("people","Lists and libraries teams create (reference)")}
{table(["Item","Columns / settings","Permissions"], C.get("lists_libraries", []))}
{h2("flag","Event wrap-up")}
<p>Teams that get the Challenge 3 code reach the <a href="{SITE}finish.html">Hack complete page</a>. Celebrate there: the team has finished. Bonus work is a bonus.</p>
<h3>Debrief prompts</h3><ul>{"".join(f"<li>{x}</li>" for x in C.get("debrief", []))}</ul>
<h3>Handoff and cleanup</h3><p>{C.get("cleanup","Remove participants from team groups after the event and keep held-back files out of public repositories." if COPILOT else "Remove participants from team groups after the event, delete or archive team agents and sites in a separately approved cleanup, and keep held-back files out of public repositories.")}</p>
{pager(None,(files[0],f"Coach: {L(0)}"))}'''
    w("index.html", cpage("index.html","Coach guide", hub, crumb("Coach guide","Run the event")))

    codes_txt = "\n".join(f"After {L(k)} ({CH[k]['title']}): {c}  -> {opens(k)}" for k,c in enumerate(gate.CODES)) + f"\nCoach preview (opens everything; never share): {gate.MASTER}"
    sec = [f'{h2("key","Unlock codes","codes-copy")}{copykit.block("codes","All unlock codes","Coach only",codes_txt)}']
    for c in CH:
        n = c["n"]
        sec.append(f'<h2 id="ch{n}">{icon("star" if is_bonus(n) else c["icon"],22)}{L(n)} — {c["title"]}{" (optional)" if is_bonus(n) else ""}</h2>' + "".join(copykit.block(f"a{n}-"+i,t,nt,tx) for i,t,nt,tx in copykit.items(n)))
    if not COPILOT:
        sec.append(f'{h2("bot","Agent v3 — full reference instructions (end of the hack)","v3")}{copykit.block("v3","Agent v3 instructions","Share only after hint 3 · under the 8,000-character limit",AGENT["instructions_v3"])}')
    if AGENT.get("instructions_final"):
        sec.append(f'{h2("star","Agent after both bonus challenges — reference instructions","vfinal")}{copykit.block("vfinal","Agent instructions with bonus work","Bonus only · under the 8,000-character limit",AGENT["instructions_final"])}')
    toc = " · ".join(['<a href="#codes-copy">Codes</a>'] + [f'<a href="#ch{c["n"]}">{L(c["n"])}</a>' for c in CH] + ([] if COPILOT else ['<a href="#v3">Agent v3</a>']) + (['<a href="#vfinal">Agent with bonus</a>'] if AGENT.get("instructions_final") else []))
    cc = f'''{band()}
<h1>Copy center</h1>
<p class="lede">Copyable event material and reference answers. Share answers only after hint 3.</p>
<p>{toc}</p>
{"".join(sec)}
{pager(("index.html","Coach guide"),(files[0],f"Coach: {L(0)}"))}'''
    w("copy.html", cpage("copy.html","Copy center", cc, crumb('<a href="index.html">Coach guide</a>',"Copy center")))

    allfiles = S["data"]["files"]
    for c in CH:
        n = c["n"]; k = c["coach"]
        rel = [f for f in allfiles if f.get("release", 0) == n and f.get("control_totals")]
        exp = ""
        if rel: exp += f'{h2("data","Expected control totals for files released now")}{totals(rel)}'
        if k.get("expected"): exp += f'{h2("target","Expected numbers")}{table(["Check","Expected"], k["expected"])}'
        if k.get("expected_html"): exp += k["expected_html"]
        prows = [['<input type="checkbox" aria-label="Verified">', pcell(pk), wk, ev] for pk,wk,ev in WORK[n]]
        if n < 2: give = f"It opens {opens(n)}."
        elif n == 2: give = "It finishes the hack for this team and opens both bonus challenges and the Hack complete page."
        else: give = "It marks this bonus as done on the team’s pages and fills in its blueprint part. It opens nothing new."
        if is_bonus(n):
            lead = callout("info", "star", "Optional bonus", "<p>Only for teams that have already finished Challenge 3. Nothing here is needed for the main outcome." + (f" This bonus builds on {L(3)}: check that the team finished it first." if n == 4 and spec.bonus2_depends() else "") + "</p>")
        elif n == 2:
            lead = f'<div class="corenote">{icon("trophy",22)}<div><b>Last core challenge.</b> When you give this code, the team has completed the hack.</div></div>'
        else: lead = ""
        prev = ("index.html","Coach guide") if n == 0 else (files[n-1], f"Coach: {L(n-1)}")
        nxt = (files[n+1], f"Coach: {L(n+1)}") if n < 4 else ("index.html","Coach guide")
        body = f'''{band()}
<h1>Coach: {L(n)} — {c["title"]}</h1>
<div class="chips"><a class="chip" href="{SITE}{fname(n)}">{icon(c["icon"],14)} Open the participant page</a><span class="chip">{icon("clock",14)} {minutes(n)} minutes{" · if time allows" if is_bonus(n) else ""}</span><span class="chip">{progress(n)}</span></div>
{lead}
<div class="outcome">{icon("target",22)}<span>{k["objective"]}</span></div>
{h2("flag","Goals for this challenge")}<ul>{"".join(f"<li>{g}</li>" for g in k.get("goals", c["outcomes"]))}</ul>
{h2("check","What “done” looks like — and how to verify it")}{chk(k["evidence"])}
{h2("key","Unlock code")}
<p>Give it only when every item above is verified. Type it into the <b>Coach check</b> box on the team’s {L(n)} page. {give}</p>
{codebox(n)}
{h2("people","Verify each persona’s work")}{table(["✓","Persona","Work","Evidence"], prows)}
{exp}
{h2("bulb","What teams see: the “In plain terms” box")}
<p>This box sits under the challenge text on the participant page. It explains ideas, not steps. Use the same words when you explain.</p>
{explain(c.get("explain", []), f"explain-coach-{n}")}
{h2("diagram","What the team’s blueprint shows during this challenge")}
{blueprint.for_challenge(n, redact=False)}
{h2("data","Release at the start of this challenge")}<p>{k.get("release","Nothing new.")}</p>
{h2("copy","Copy for this challenge")}
<p>Paste-ready text for this challenge. Share reference answers only after a team has worked through hint 3. <a href="copy.html#ch{n}">All challenges in the Copy center</a></p>
{"".join(copykit.block(f"c{n}-"+i,t,nt,tx) for i,t,nt,tx in copykit.items(n))}
{h2("info","Coach talking points")}<ul>{''.join(f"<li>{x}</li>" for x in k.get("talking", []))}</ul>
{h2("warning","Common problems and hints")}{table(["Problem","Recovery"],[list(b) for b in k.get("blockers", [])])}
{h2("flag","Hint escalation")}<p>{k.get("escalation","")}</p>
{h2("shield","Fallback checkpoint")}<p>{k.get("fallback","")}</p>
{h2("people","Demo and debrief prompt")}<p>{k.get("debrief","")}</p>
{h2("lock","Security and governance reminders")}<ul>{''.join(f"<li>{x}</li>" for x in k.get("security", []))}</ul>
{pager(prev, nxt)}'''
        w(files[n], cpage(files[n], f"Coach: {L(n)}", body, crumb('<a href="index.html">Coach guide</a>', ("Bonus" if is_bonus(n) else "Challenges 1–3"), L(n))))
