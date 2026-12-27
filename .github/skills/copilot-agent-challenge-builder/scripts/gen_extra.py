# ============================================================ TEAM PERSONAS + HACK COMPLETE (exec'd from gen.py; uses its helpers)
FIN = S["finish"]
keys = [p["key"] for p in PERSONAS]
cards = ''.join(f'''<div class="card"><div class="pcard"><span class="av" style="background:{p["color"]}" aria-hidden="true">{p["initials"]}</span><div>
<div style="font-weight:600;font-size:15px">{p["label"]}</div><div style="font-size:12px;color:var(--fg3)">Example: {p.get("example_name","")}</div></div></div>
<p style="margin-top:10px">{p["mission"]}</p>
<p style="font-size:13px"><b>Owns:</b> {p["owns"]}<br><b>Can:</b> {p["can"]}<br><b>Must not:</b> {p["cannot"]}</p></div>''' for p in PERSONAS)
matrix = stable(["Challenge"] + [pcell(k) for k in keys],
  [[f'<a href="{fname(0)}">{spec.short(0)}</a>'] + [P[k]["short"][0] for k in keys]] +
  [(need(n), [f'<a href="{fname(n)}">{spec.short(n)}</a>'] + [P[k]["short"][n] for k in keys]) for n in range(1, 5)])
per = ''.join(details(f'{L(c["n"])} — {c["title"]}' + (" (optional)" if is_bonus(c["n"]) else ""), sdiv(need(c["n"]), work_table(c["n"])), open_=(c["n"] == 0)) for c in CH)
sizes = TEAM.get("sizes", [["5", "One persona each."]])
team = f'''
<h1>Team personas</h1>
<p class="lede">Each team covers five personas. Each task on a challenge page names who does it and the proof they leave in the Evidence Log.</p>
<div class="grid g3">{cards}
<div class="card"><div class="pcard"><span class="av" style="background:#605E5C" aria-hidden="true">CO</span><div><div style="font-weight:600;font-size:15px">Coach</div><div style="font-size:12px;color:var(--fg3)">Not on your team</div></div></div>
<p style="margin-top:10px">Shares the lab files, gives you new files at the right time, checks your work when you say you’re done, and types the code that opens the next challenge.</p>
<p style="font-size:13px"><b>Must not:</b> do the work for you, approve things for you, or share special access.</p></div>
<div class="card"><div class="pcard"><span class="av" style="background:#242424" aria-hidden="true">{icon("bot",18)}</span><div><div style="font-weight:600;font-size:15px">{AGENT["name"]}</div><div style="font-size:12px;color:var(--fg3)">What you build</div></div></div>
<p style="margin-top:10px">Reads your team’s files as the person signed in. It gets new skills as you go, and every skill checks its work before it answers.</p>
<p style="font-size:13px"><b>Must not:</b> {AGENT["cannot"]}</p></div></div>
{h2("people","Covering the personas with fewer people","sizes")}
{table(["Team size","Suggested split"], sizes)}
{callout("warn","shield","Keep jobs apart", f"<p>{TEAM.get('separation_note','The person who approves must not be the person who drafts.')}</p>")}
{h2("map","Work across the challenges","matrix")}
{matrix}
{h2("check","Who does what in each challenge","work")}
{per}
{pager(("index.html","Story &amp; introduction"),("architecture.html","Agent architecture"))}'''
w("team.html", page("team.html","Team personas", team, crumb("Start here","Team personas")))

kpis = ''.join(f'<div class="kpi"><div class="v">{k["v"]}</div><div class="l">{k["l"]}</div></div>' for k in FIN.get("kpis", []))
demo = [[d["minute"], d["show"], "<br>".join(pcell(k) for k in d["personas"])] for d in FIN["demo"]]
fin_states = [(0, arch((1, 2, 3))), (4, arch((1, 2, 3, 4)))] + ([] if spec.bonus2_depends() else [(5, arch((1, 2, 3, 5)))]) + [((4, 5), arch((1, 2, 3, 4, 5)))]
def btile(n):
    c = CH[n]
    dep = f'<span>{icon("info",14)} Do {L(3)} first: this builds on it</span>' if n == 4 and spec.bonus2_depends() else ''
    return f'''<a class="tile bonus" href="{fname(n)}"><div class="t"><span class="ib">{icon("star",20)}</span>{L(n)} — {c["title"]} <span class="badge g" data-when="{n+1}" hidden>Done</span></div>
<div class="d">{c["desc"]}</div><div class="m"><span>{icon("clock",14)} about {minutes(n)} min</span>{dep}</div></a>'''
fin = f'''
<section class="hero">
<div class="chips"><span class="chip">{icon("trophy",14)} Challenges 1–3 done</span><span class="chip">{icon("bot",14)} Agent v3 · {spec.plural(spec.skill_count(2))}</span></div>
<h1>Hack complete!</h1>
<p>{FIN["summary"]}</p>
</section>
<div class="corenote">{icon("trophy",22)}<div><b>Your team solved the main problem.</b> That was the goal of the hack. Well done. Everything below is extra.</div></div>
<div class="kpis">{kpis}</div>
{h2("diagram","The solution you built")}
{slot(fin_states)}
{h2("star","Want more? Try a bonus challenge","bonus")}
<p>Both bonus challenges are open now. They are optional and add extra checks and polish.{" Do them in order: Bonus challenge 2 builds on Bonus challenge 1." if spec.bonus2_depends() else " Do either one, in any order."}</p>
<div class="grid g2">{btile(3)}{btile(4)}</div>
{h2("rocket","Your demo")}
{table(["Minute","Show","Persona"], demo)}
{h2("check","Check these still work before you present")}
{done(FIN["regression"])}
{h2("bulb","Talk it over")}
<ul>{"".join(f"<li>{x}</li>" for x in FIN["debrief"])}</ul>
{h2("lock","Hand off and clean up")}
<p>{FIN.get("cleanup","Keep only sample data. Export your Evidence Log if you want a record. Then follow your coach’s cleanup plan: remove sharing, delete or archive the agent, and leave nothing in public places.")}</p>
{pager((fname(2),L(2)),(fname(3),f"{L(3)} (optional)"))}'''
w("finish.html", page("finish.html","Hack complete", fin, crumb('<a href="index.html">Home</a>','Hack complete'), lvl=3, bp=blueprint.band(done={0,1,2}, now=set(), visible={3,4}, status="Hack complete · main solution built · bonus challenges open")))
