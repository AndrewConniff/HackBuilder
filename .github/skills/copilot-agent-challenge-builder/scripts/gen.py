# Learner site generator: index, architecture, challenge-1..3 (core), bonus-1..2 (+ team, finish via gen_extra.py).
# Usage (normally called by pack.py): python3 $S/gen.py <out-dir> --spec spec/content-spec.json (S=<skill>/scripts)
# Learner text rules: plain language (about US grade 6-8), requirements only (never steps or click paths),
# and an "In plain terms" explainer box under each challenge's main text.
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from icons import icon
from layout import page as _page, crumb, callout, table, done, details, pager, explain
import spec
from spec import S, CH, SKILLS, SK, CHT, P, PERSONAS, WORK, AGENT, STORY, EXP
from spec import label as L, fname, need, is_bonus, minutes
from diagrams import arch, ladder
import blueprint, gate
from gate import seal, slot
OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
SCRIPT = gate.script()
def w(name, html): open(os.path.join(OUT, name), "w", encoding="utf-8").write(html)
def h2(ic, t, id_=None):
    i = f' id="{id_}"' if id_ else ''
    return f'<h2{i}>{icon(ic,22)}{t}</h2>'

def lockscreen(lvl):
    if lvl == 1: what, before = L(1), L(0)
    elif lvl == 2: what, before = L(2), L(1)
    else: what, before = "This page", L(2)
    opens = "It opens when your coach checks your work on " + before + "." if lvl < 3 else \
            f"It opens when your coach checks {before}. Finishing {before} means your team has finished the hack."
    return f'''<div id="lockscreen" class="lockscreen" hidden><div class="big">{icon("lock",32)}</div>
<h1>{what} is locked</h1>
<p>{opens} Until then, no one can read this page, not even by looking at the page code.</p>
<form class="unlock"><input type="password" autocomplete="off" aria-label="Coach code" placeholder="Coach types the code"><button type="submit">{icon("unlock",16)}Unlock</button></form>
<div class="vmsg" role="status" aria-live="polite"></div>
<a class="btn" id="lastopen" href="{fname(0)}">{icon("chevleft",16)}<span>Go to {L(0)}</span></a></div>'''

def page(fn, title, body, cr="", lvl=0, bp=None):
    bpm = blueprint.live_band() if bp is None else bp
    inner = f"{bpm}{cr}{body}"
    if lvl:
        iv, ct = gate.enc(lvl, inner)
        inner = f'{lockscreen(lvl)}<div id="gated" class="seal" data-l="{gate.lattr(lvl)}" data-iv="{iv}" data-ct="{ct}" hidden></div>'
    return _page(fn, title, inner, "", site="learner", need=(gate.lattr(lvl) if lvl else None), bp="", lockscreen="", script=SCRIPT)

def av(k):
    p = P[k]
    return f'<span class="av sm" style="background:{p["color"]}" aria-hidden="true">{p["initials"]}</span>'
def pcell(k): return f'<span class="pcell">{av(k)}{P[k]["label"]}</span>'
def work_table(n): return table(["Persona","Work in this challenge","Proof they leave"],[[pcell(k),wk,e] for k,wk,e in WORK[n]])
def stable(headers, rows):
    """rows: list of cells (always shown) or (gate level, cells) sealed until that level is unlocked."""
    hd = ''.join(f'<th>{x}</th>' for x in headers); out=[]
    for r in rows:
        if isinstance(r, tuple) and r[0]:
            lvl, cells = r
            inner = ''.join(f'<td>{c}</td>' for c in cells)
            phc = gate.ph(lvl, tag="td").replace('<td class=', f'<td colspan="{len(headers)}" class=', 1)
            iv, ct = gate.enc(lvl, inner)
            out.append(f'<tr class="seal" data-l="{gate.lattr(lvl)}" data-iv="{iv}" data-ct="{ct}">{phc}</tr>')
        else:
            cells = r[1] if isinstance(r, tuple) else r
            out.append('<tr>'+''.join(f'<td>{c}</td>' for c in cells)+'</tr>')
    return f'<table><thead><tr>{hd}</tr></thead><tbody>{"".join(out)}</tbody></table>'
def sdiv(lvl, html, text=None):
    if not lvl: return html
    return seal(lvl, html, placeholder=gate.ph(lvl, text, tag="div").replace('class="sealph"', 'class="sealph blk"'), tag="div")

# ============================================================ INDEX
def tile(c):
    n = c["n"]; lv = need(n)
    g = f' data-gate="{lv}"' if lv else ''
    d = seal(lv, c["desc"], placeholder=f'<span class="sealph">{gate.LOCK}You will see this when it opens</span>') if lv else c["desc"]
    tag = f'<span class="badge bonus">Bonus · optional</span>' if is_bonus(n) else ''
    ic = "star" if is_bonus(n) else c["icon"]
    dep = f'<span>{icon("info",14)} Builds on {L(3)}</span>' if n == 4 and spec.bonus2_depends() else ''
    return f'''<a class="tile{' bonus' if is_bonus(n) else ''}" href="{fname(n)}"{g}><div class="t"><span class="ib">{icon(ic,20)}</span>{L(n)} — {c["title"]} {tag}</div>
<div class="d">{d}</div><div class="m"><span>{icon("clock",14)} {minutes(n)} min</span><span>{icon("bot",14)} Agent {spec.version(n)}</span><span>Difficulty {c["diff"]}</span>{dep}<span class="lk">{icon("lock",14)} Locked</span></div></a>'''
core_tiles = ''.join(tile(c) for c in CH if not is_bonus(c["n"]))
bonus_tiles = ''.join(tile(c) for c in CH if is_bonus(c["n"]))
skillrows = [(need(x["challenge"]), [f'<code>{x["name"]}</code>', L(x["challenge"]), x["purpose"], x["validation"]]) for x in SKILLS]
def sched_row(c):
    n = c["n"]; k = spec.skill_count(n)
    t = f"{minutes(n)} min" if not is_bonus(n) else f"If time allows (about {minutes(n)} min)"
    return [f'<a href="{fname(n)}">{L(n)} — {c["title"]}</a>', t, f'{spec.version(n)} · {spec.plural(k)}', c["schedule_outcome"]]
sched = [sched_row(CH[0])] + [(need(c["n"]), sched_row(c)) for c in CH[1:3]]
sched += [["<b>Hack complete</b>", f"<b>{spec.CORE_MIN} min</b>", f"v3 · {spec.plural(spec.skill_count(2))}", "<b>The main problem is solved</b>"]]
sched += [(3, sched_row(c)) for c in CH[3:]]
TEAM = S.get("team", {})
DATA = S["data"]
learner_files = [f for f in DATA["files"] + DATA.get("docs", []) if not f.get("held_back")]
packets_open = [pk for pk in DATA.get("packets", []) if not pk.get("held_back")]
filerows = [['<a href="data/data-manifest.xlsx">data-manifest.xlsx</a>', f"{L(0)} onward", "A list of the files, with their row counts and totals. Use it to check your copy is complete."]]
for f in learner_files:
    links = [f'<a href="data/{f["file"]}">{f["file"]}</a>']
    if f.get("source") and f.get("csv_copy", True) and f["file"].endswith(".xlsx"):
        cs = f["file"][:-5] + ".csv"; links.append(f'<a href="data/{cs}">{cs}</a>')
    filerows.append([" · ".join(links), f.get("used_by", "All"), f["purpose"]])
for pk in packets_open:
    filerows.append([f'<a href="data/packet-{pk["id"]}.txt">packet-{pk["id"]}.txt</a>', "All", "What is in this batch of files: dates, columns, rules and totals"])
filerows.append(['<a href="data/README.md">README.md</a>', "All", "How to use the lab files"])
pol = S.get("policy")
policy_sec = ""
if pol:
    policy_sec = f'{h2("target", pol.get("title","Policy"), "policy")}' + sdiv(need(pol.get("level", 0)), f'<p>{pol.get("intro","")}</p>{pol["html"]}')
prereqs = S.get("prereqs") or [
 ["Microsoft 365 Copilot license","Each person can make an agent in Agent Builder and add skills to it"],
 ["Team workspace","Your coach gives you a team site (or, if you work alone, a OneDrive folder)"],
 ["SharePoint and Excel","You can make a library and a list in your team site"],
 ["Your own sign-in","Use your own account. Never share a password or an “Anyone” link"]]
idx = f'''
<section class="hero">
<div class="chips"><span class="chip">{icon("clock",14)} {EXP.get("duration", "")}</span><span class="chip">{icon("flag",14)} 3 challenges + 2 bonus</span><span class="chip">{icon("people",14)} Five personas per team</span><span class="chip">{icon("key",14)} Your coach unlocks each step</span></div>
<h1>{STORY["headline"]}</h1>
<p>{STORY["hero"]}</p>
</section>
{h2("book","The story","story")}
<p class="lede">{STORY["lede"]}</p>
{"".join(f"<p>{x}</p>" for x in STORY.get("paragraphs", []))}
{callout("info","target","Scenario",f"<p>{STORY['scenario']}</p>")}
{h2("info","How the hack works","intro")}
{STORY.get("scope_html","")}
<p>You build everything with a <b>Microsoft 365 Copilot</b> license. You make an <b>agent</b> in <b>Agent Builder</b>. An agent is a helper that answers questions using files you choose. Your team puts the lab files in <b>SharePoint</b> or <b>OneDrive</b>. No coding is needed.</p>
<div class="corenote">{icon("trophy",22)}<div><b>Three challenges make the hack.</b> When your coach checks Challenge 3, your team has solved the main problem. That is the goal. Two <b>bonus challenges</b> then open. They are extra. Do them only if you have time.</div></div>
<ul><li><b>Start small.</b> In {L(0)}, your agent has a name and one <b>knowledge source</b>. A knowledge source is a file or folder the agent reads before it answers. The agent has no skills yet.</li>
<li><b>Add skills as you go.</b> A <b>skill</b> is a short set of written steps the agent follows for one kind of request. Each challenge says what the skill must do. You write it in your own words.</li>
<li><b>Every skill checks its work.</b> Before it answers, a skill checks what it was given. If something is wrong, it says <code>FAIL</code>. It does not guess.</li></ul>
<h3>Team personas</h3>
<p>Every team covers five personas. A persona is a job on the team. One person can hold more than one. {TEAM.get("separation_note","")} See <a href="team.html">Team personas</a>.</p>
{table(["Persona","Owns","Can","Cannot"],[[pcell(p["key"]), p["owns"], p["can"], p["cannot"]] for p in PERSONAS] + [[f'<span class="pcell">{AGENT["name"]}</span>', AGENT.get("owns","Advice and checks"), AGENT.get("can","Reads your team’s files as the person signed in, and checks before it answers"), AGENT["cannot"]]])}
{h2("sparkle","How the agent grows","growth")}
{gate.state_slot(lambda lv: f'<div class="diagram">{ladder(lv)}<div class="cap">One agent. Challenges 1–3 build the main solution. The bonus challenges add more. Skills for locked challenges stay hidden.</div></div>')}
{stable(["Skill","Added in","What it does","What it checks first"], skillrows)}
{h2("key","How progress works","progress")}
<ol class="steps">
<li><h4>{L(0)} is open</h4><p>Read the story and the personas. Then start <a href="{fname(0)}">{L(0)}</a>. The other challenges are locked. No one can read them yet.</p></li>
<li><h4>Your coach checks your work</h4><p>When your team meets every <b>done when</b> item, tell your coach. Your coach looks at your Evidence Log. Then your coach types a code in the <b>Coach check</b> box at the bottom of the challenge. The next challenge opens.</p></li>
<li><h4>Finish Challenge 3 and you are done</h4><p>Challenge 3 completes the hack. Its code also opens the two bonus challenges. They are optional.</p></li>
<li><h4>Your blueprint fills in</h4><p>The <b>Solution blueprint</b> at the top of each page shows what you built (filled in) and what you are building now (moving outline). Later parts stay locked.</p></li>
</ol>
<p style="font-size:12px;color:var(--fg3)">Your progress is saved in this browser. <a href="#" data-reset>Reset progress on this device</a></p>
{h2("clock","Schedule","schedule")}
{stable(["Page","Time","Agent at the end","Result"], sched)}
<p>{EXP.get("schedule_note","Your coach shares new files at the right time. Don’t guess what comes next, and don’t make up missing facts.")}</p>
{h2("flag","The hack: three challenges","challenges")}
<div class="grid g2">{core_tiles}
<a class="tile" href="architecture.html"><div class="t"><span class="ib">{icon("diagram",20)}</span>Agent architecture</div><div class="d">How the parts you have unlocked fit together.</div></a></div>
{h2("star","Bonus challenges (optional)","bonus")}
<p>Both open when your coach checks Challenge 3. They add extra checks and polish. You do not need them to finish the hack.</p>
<div class="grid g2">{bonus_tiles}</div>
{h2("check","Before you start","prereqs")}
{table(["You need","How to check"], prereqs)}
{policy_sec}
{h2("data","Lab files","files")}
<p>Your Data Steward copies these files into your team’s <b>Lab files</b> library (or a OneDrive folder). Then they check the copy against the manifest. The agent uses that copy, not this site.</p>
{table(["File","Used in","What it is"], filerows)}
<p>Your coach shares more files later, at the right time. Don’t change the original files.</p>
{pager(None, (fname(0),f"Start {L(0)}"))}
'''
w("index.html", page("index.html","Story & introduction", idx, crumb("Start here","Story &amp; introduction")))

# ============================================================ ARCHITECTURE
def lvlrows(items, keys):
    out = []
    for it in items:
        cells = [it[k] for k in keys]; lv = need(it.get("level", 0))
        out.append((lv, cells) if lv else cells)
    return out
base_limits = [
 {"level":0,"limit":"“Only use specified sources” makes the agent prefer your files. It can still use general knowledge.","todo":"Say in the agent’s instructions that it must use only your files. Skills help with this later."},
 {"level":0,"limit":"New files can take a few minutes before the agent can use them.","todo":"Load and check your files first. Then wait a few minutes and try again."},
 {"level":0,"limit":"Some companies turn on a setting called Information Barriers. It stops people adding skills to their agents.","todo":"Tell your coach. An admin can set up an agent that already has the skills."}]
archp = f'''
<h1>Agent architecture</h1>
<p class="lede">{S["architecture"].get("lede","Everything runs in Microsoft 365. The agent can only see what the person using it can see. Parts for challenges you haven’t unlocked stay hidden.")}</p>
{gate.state_slot(lambda lv: f'<div class="diagram">{arch(lv)}<div class="cap">One agent built in Agent Builder. It reads your team’s files as the person signed in. It never changes business records. Locked parts appear as your coach checks each challenge.</div></div>')}
{h2("sparkle","How skills work","skills")}
<ul><li>A skill is a short set of written steps. It has a name, a line that says when to use it, and the steps. It can also include a file, such as a template.</li>
<li>The agent reads each skill’s name and its “when to use it” line. It loads the full steps only when a request matches. So write that line in the words people will really use.</li>
<li>One agent can have up to eight skills. Each skill must be under 20,000 characters.</li></ul>
{h2("check","Parts of the solution","components")}
{stable(["Part","What it does","Who can change it"], lvlrows(S["components"], ["component","role","who"]))}
{h2("warning","Limits to plan around","limits")}
{stable(["Limit","What to do"], lvlrows(base_limits + S.get("limits", []), ["limit","todo"]))}
{pager(("team.html","Team personas"),(fname(0),L(0)))}
'''
w("architecture.html", page("architecture.html","Agent architecture", archp, crumb("Start here","Agent architecture")))

# ============================================================ CHALLENGES
def skillcard(n):
    x = SK[n]; t = x["tests"]
    return f'''<div class="path{' b' if is_bonus(x["challenge"]) else ''}"><div class="ph"><span class="badge">Skill</span> <code>{n}</code> · added in {L(x["challenge"])}</div><div style="padding:4px 16px 14px">
<p><b>What it must do:</b> {x["purpose"]}</p>
<p><b>Rules it must follow:</b></p><ul>{"".join(f"<li>{r}</li>" for r in x.get("requirements", []))}</ul>
<p><b>What it must check first:</b> {x["validation"]}</p>
<p><b>What it must give back:</b> {x["output"]}</p>
<p><b>Write it yourself.</b> In your own words, say <i>when</i> to use it (the words people will say), what it must <i>check first</i>, and the exact <i>output</i> above. Read what Agent Builder makes before you save it.</p>
{table(["Should use this skill","Should not use it","Must fail safely"],[[t["should"],t["should_not"],t["must_fail"]]])}
</div></div>'''

def verify(n):
    if n < 2: nxt, st = f"That opens {L(n+1)}.", f"Checked by your coach. {L(n+1)} is open."
    elif n == 2: nxt, st = "That finishes the hack and opens both bonus challenges.", "Checked by your coach. You finished the hack!"
    else: nxt, st = "That marks this bonus as done and fills in its part of your blueprint.", "Checked by your coach. Bonus done!"
    return f'''<section class="verify" data-verify="{n}"><h2>{icon("key",22)}Coach check</h2>
<div class="vstate" hidden>{icon("check",18)}{st}</div>
<p>When every <b>done when</b> item above is met and in your Evidence Log, tell your coach. Your coach checks your work and types a code here. {nxt}</p>
<form class="unlock"><input type="password" autocomplete="off" aria-label="Coach code" placeholder="Coach types the code"><button type="submit">{icon("unlock",16)}Check and unlock</button></form>
<div class="vmsg" role="status" aria-live="polite"></div>
<p style="font-size:12px;color:var(--fg3);margin-top:10px">Your progress is saved in this browser. Work from one shared screen, or ask your coach to type the code on each device you use.</p></section>'''

def requirements(c):
    rq = c.get("requirements") or c.get("build") or []
    items = ''.join(f'<li><b>{t}.</b> {d}</li>' for t, d in rq)
    return f'<ul class="reqs">{items}</ul><p style="font-size:13px;color:var(--fg2)">This list says <i>what</i> your solution must do, not <i>how</i>. Your team works out how.</p>'

NEXT = {0: (fname(1), f"{L(1)} — {CH[1]['title']}", 1), 1: (fname(2), f"{L(2)} — {CH[2]['title']}", 2),
        2: ("finish.html", "Hack complete", 3), 3: (fname(4), f"{L(4)} (optional)", 3), 4: ("finish.html", "Hack complete", 3)}
PREV = {0: ("index.html", "Story &amp; introduction"), 1: (fname(0), L(0)), 2: (fname(1), L(1)), 3: ("finish.html", "Hack complete"), 4: (fname(3), L(3))}

def challenge_body(i, c):
    hints = ''.join(details(f'Hint {k+1} — {t}', f'<p>{d}</p>') for k,(t,d) in enumerate(c["hints"]))
    cards_n = [x["name"] for x in SKILLS if x["challenge"] == i]
    if cards_n:
        hints += details("Still stuck after hint 3?", "<p>Ask your coach. They have a sample skill to compare with yours. Write in your Evidence Log that you used it.</p>")
    lim = table(["You might expect","In Microsoft 365","Do this instead"], [list(r) for r in c.get("limits", [])]) if c.get("limits") else ""
    total = spec.skill_count(i)
    cards = ''.join(skillcard(n) for n in cards_n) or callout("info","info","No skills yet","<p>In this challenge the agent stays simple: a name, a short description and one knowledge source. Skills come next.</p>")
    if is_bonus(i):
        lead = f'<div class="corenote">{icon("trophy",22)}<div><b>Your team already finished the hack.</b> This bonus is extra. Do it only if you have time. Nothing here is needed for the main result.</div></div>'
        if i == 4 and spec.bonus2_depends():
            lead += callout("warn", "info", f"This bonus builds on {L(3)}", f"<p>Finish {L(3)} first. In this bonus you add to the agent you made there.</p>")
        chip2 = f'<span class="chip">{icon("star",14)} Bonus · optional</span>'
    else:
        lead = (f'<div class="corenote">{icon("trophy",22)}<div><b>This is the last challenge of the hack.</b> When your coach checks it, your team has solved the main problem.</div></div>' if i == 2 else "")
        chip2 = f'<span class="chip">{L(i)} of 3</span>'
    return f'''
<h1>{L(i)} — {c["title"]}</h1>
<div class="chips"><span class="chip">{icon("clock",14)} {minutes(i)} minutes</span>{chip2}<span class="chip">Difficulty: {c["diff"]}</span><span class="chip">{icon("bot",14)} Agent {spec.version(i)} · {spec.plural(total)}</span></div>
{lead}
<div class="outcome">{icon("target",22)}<span>{c["outcome"]}</span></div>
{h2("book","The story so far")}<p>{c.get("recap", STORY["scenario"])}</p>
{h2("target","Your challenge")}<p>{c["goal"]}</p>
{h2("check","By the end, your team has")}<ul>{''.join(f"<li>{x}</li>" for x in c["outcomes"])}</ul>
{h2("flag","What your solution must do")}{requirements(c)}
{h2("sparkle","Skills to add in this challenge")}{cards}
{explain(c.get("explain", []), f"explain-{i}")}
{h2("check","Done when")}{done(c["doneWhen"])}
{h2("people","Who does what")}{work_table(i)}
{h2("bulb","What you will learn")}<ul>{''.join(f"<li>{x}</li>" for x in c.get("learn", []))}</ul>
{h2("check","Before you start")}{table(["You need","Proof"], [list(p) for p in c.get("prereq", [])])}
{h2("info","Why this matters")}<p>{c.get("why","")}</p>
{h2("flag","Build on what works")}
<div class="grid g3"><div class="card"><b>Where you start</b><p>{c["start"]}</p></div><div class="card"><b>Smallest useful step</b><p>{c["increment"]}</p></div><div class="card"><b>Must keep working</b><p>{c["keep"]}</p></div></div>
{h2("warning","Limits to know in Microsoft 365") if lim else ""}{lim}
{h2("info","Stuck?")}{hints}
{(h2("sparkle","Extra if you have time") + f"<p>{c['stretch']}</p>") if c.get("stretch") else ""}
{(h2("shield","If you run out of time") + f"<p>{c['fallback']}</p>") if c.get("fallback") else ""}
{h2("flag","Summary")}<p>{c.get("summary","")}</p>
{verify(i)}'''

for i,c in enumerate(CH):
    f = fname(i); nx = NEXT[i]
    body = challenge_body(i, c) + pager(PREV[i], nx[:2], gate=nx[2])
    grp = "Bonus (optional)" if is_bonus(i) else "The hack"
    w(f, page(f, f'{L(i)} — {c["title"]}', body, crumb('<a href="index.html">Home</a>', grp, L(i)), lvl=need(i), bp=blueprint.for_challenge(i)))

exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"gen_extra.py"),encoding="utf-8").read())
print("built", sorted(os.listdir(OUT)))
