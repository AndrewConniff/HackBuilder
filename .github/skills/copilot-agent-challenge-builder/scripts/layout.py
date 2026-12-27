from icons import icon
CSS = r"""
:root{color-scheme:light dark;
--brand:#0F6CBD;--brand-hover:#115EA3;--brand-pressed:#0C3B5E;--brand-bg:#EBF3FC;--brand-stroke:#B4D6FA;
--bg:#F5F5F5;--surface:#FFFFFF;--surface2:#FAFAFA;--fg:#242424;--fg2:#424242;--fg3:#616161;--stroke:#E0E0E0;--stroke2:#D1D1D1;
--ok:#107C10;--ok-bg:#F1FAF1;--ok-stroke:#9FD89F;--warn:#BC4B09;--warn-bg:#FFF9F5;--warn-stroke:#FDCFB4;--err-bg:#FDF3F4;
--info-bg:#F0F6FF;--purple:#5B5FC7;--purple-bg:#F0F0FF;
--shadow4:0 0 2px rgba(0,0,0,.12),0 2px 4px rgba(0,0,0,.14);--shadow8:0 0 2px rgba(0,0,0,.12),0 4px 8px rgba(0,0,0,.14);
--r:8px;--r-lg:12px;--font:"Segoe UI Variable Text","Segoe UI",system-ui,-apple-system,"Helvetica Neue",Arial,sans-serif;}
@media (prefers-color-scheme:dark){:root{
--brand:#479EF5;--brand-hover:#62ABF5;--brand-pressed:#2886DE;--brand-bg:#0E2A47;--brand-stroke:#115EA3;
--bg:#141414;--surface:#1F1F1F;--surface2:#262626;--fg:#FFFFFF;--fg2:#D6D6D6;--fg3:#ADADAD;--stroke:#333333;--stroke2:#474747;
--ok:#54B054;--ok-bg:#052505;--ok-stroke:#107C10;--warn:#FAA06B;--warn-bg:#3B1A07;--warn-stroke:#8A3707;--err-bg:#3B0509;
--info-bg:#0A2540;--purple:#9299F7;--purple-bg:#24264D;}}
*{box-sizing:border-box}
html,body{margin:0;padding:0}
body{font-family:var(--font);font-size:14px;line-height:1.5;color:var(--fg);background:var(--bg);-webkit-font-smoothing:antialiased}
a{color:var(--brand);text-decoration:none}a:hover{text-decoration:underline;color:var(--brand-hover)}
.ic{flex:none;vertical-align:middle}
.topbar{position:sticky;top:0;z-index:20;height:48px;display:flex;align-items:center;gap:12px;padding-inline:16px;background:var(--brand);color:#fff;box-shadow:var(--shadow4)}
@media (prefers-color-scheme:dark){.topbar{background:#0C3B5E}}
.topbar .title{font-weight:600;font-size:15px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.topbar .sub{opacity:.85;font-size:13px;white-space:nowrap}
.topbar .spacer{flex:1}
.topbar a.tb{color:#fff;display:inline-flex;align-items:center;gap:6px;padding:6px 10px;border-radius:6px;font-size:13px}
.topbar a.tb:hover{background:rgba(255,255,255,.14);text-decoration:none}
.shell{display:flex;min-height:calc(100vh - 48px)}
nav.rail{width:260px;flex:none;background:var(--surface);border-inline-end:1px solid var(--stroke);padding:12px 8px;position:sticky;top:48px;height:calc(100vh - 48px);overflow-y:auto}
nav.rail .grp{font-size:12px;font-weight:600;color:var(--fg3);padding:14px 12px 6px;text-transform:none}
nav.rail a{display:flex;align-items:center;gap:10px;padding:8px 12px;margin:2px 0;border-radius:6px;color:var(--fg2);position:relative}
nav.rail a:hover{background:var(--surface2);text-decoration:none;color:var(--fg)}
nav.rail a.on{background:var(--brand-bg);color:var(--brand);font-weight:600}
nav.rail a.on::before{content:"";position:absolute;inset-inline-start:0;top:8px;bottom:8px;width:3px;border-radius:2px;background:var(--brand)}
nav.rail .num{margin-inline-start:auto;font-size:11px;color:var(--fg3);border:1px solid var(--stroke2);border-radius:10px;padding:0 6px}
main{flex:1;min-width:0;padding:28px 32px 64px}
.wrap{max-width:1040px;margin-inline:auto}
.crumb{font-size:12px;color:var(--fg3);display:flex;gap:6px;align-items:center;margin-bottom:8px}
h1{font-size:28px;line-height:36px;font-weight:600;margin:0 0 8px}
h2{font-size:20px;line-height:28px;font-weight:600;margin:32px 0 12px;display:flex;align-items:center;gap:10px}
h2 .ic{color:var(--brand)}
h3{font-size:16px;line-height:22px;font-weight:600;margin:20px 0 8px}
p{margin:0 0 10px}
.lede{font-size:16px;color:var(--fg2);max-width:820px}
.hero{background:linear-gradient(135deg,var(--brand) 0%,#3D5AFE 55%,var(--purple) 100%);color:#fff;border-radius:var(--r-lg);padding:28px 32px;box-shadow:var(--shadow8);margin-bottom:24px}
.hero h1{color:#fff}.hero p{color:rgba(255,255,255,.92);font-size:15px;max-width:760px}
.hero .chips .chip{background:rgba(255,255,255,.16);color:#fff;border-color:rgba(255,255,255,.35)}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0 4px}
.chip{display:inline-flex;align-items:center;gap:6px;font-size:12px;padding:3px 10px;border-radius:999px;background:var(--surface);border:1px solid var(--stroke2);color:var(--fg2)}
.outcome{border-radius:var(--r);padding:14px 18px;background:var(--brand-bg);border:1px solid var(--brand-stroke);font-weight:600;color:var(--fg);display:flex;gap:12px;align-items:flex-start;margin:16px 0}
.outcome .ic{color:var(--brand);margin-top:2px}
.card{background:var(--surface);border-radius:var(--r);box-shadow:var(--shadow4);padding:18px 20px;margin:12px 0}
.grid{display:grid;gap:14px}
.g2{grid-template-columns:repeat(2,minmax(0,1fr))}.g3{grid-template-columns:repeat(3,minmax(0,1fr))}
@media (max-width:860px){.g2,.g3{grid-template-columns:1fr}}
a.tile{display:block;background:var(--surface);border-radius:var(--r);box-shadow:var(--shadow4);padding:16px 18px;color:var(--fg);border:1px solid transparent;transition:box-shadow .15s,border-color .15s}
a.tile:hover{box-shadow:var(--shadow8);border-color:var(--brand-stroke);text-decoration:none}
a.tile .t{display:flex;align-items:center;gap:10px;font-weight:600;font-size:15px;margin-bottom:6px}
a.tile .t .ib{width:36px;height:36px;border-radius:8px;background:var(--brand-bg);color:var(--brand);display:inline-flex;align-items:center;justify-content:center}
a.tile .d{color:var(--fg2);font-size:13px}
a.tile .m{color:var(--fg3);font-size:12px;margin-top:8px;display:flex;gap:12px}
table{width:100%;border-collapse:collapse;background:var(--surface);border-radius:var(--r);overflow:hidden;box-shadow:var(--shadow4);margin:10px 0 14px;font-size:13px}
th,td{text-align:start;padding:9px 12px;border-bottom:1px solid var(--stroke);vertical-align:top}
th{background:var(--surface2);font-weight:600;color:var(--fg2)}
tr:last-child td{border-bottom:none}
td code,p code,li code{font-family:Consolas,"Cascadia Mono",monospace;font-size:12.5px;background:var(--surface2);border:1px solid var(--stroke);padding:0 4px;border-radius:4px}
ul,ol{margin:4px 0 12px;padding-inline-start:22px}li{margin:3px 0}
.steps{counter-reset:s;list-style:none;padding:0}
.steps>li{counter-increment:s;position:relative;padding-inline-start:44px;margin:14px 0}
.steps>li::before{content:counter(s);position:absolute;inset-inline-start:0;top:0;width:30px;height:30px;border-radius:50%;background:var(--brand);color:#fff;font-weight:600;display:flex;align-items:center;justify-content:center;font-size:13px}
.steps>li h4{margin:4px 0 4px;font-size:15px}
.callout{display:flex;gap:12px;border-radius:var(--r);padding:14px 16px;margin:14px 0;border:1px solid}
.callout .ic{margin-top:2px}
.callout.warn{background:var(--warn-bg);border-color:var(--warn-stroke)}.callout.warn>.ic{color:var(--warn)}
.callout.tip{background:var(--ok-bg);border-color:var(--ok-stroke)}.callout.tip>.ic{color:var(--ok)}
.callout.info{background:var(--info-bg);border-color:var(--brand-stroke)}.callout.info>.ic{color:var(--brand)}
.callout .body{flex:1;min-width:0}.callout .body p:last-child{margin:0}
.callout .h{font-weight:600;margin-bottom:4px}
.done{list-style:none;padding:0}
.done li{display:flex;gap:10px;align-items:flex-start;padding:10px 12px;background:var(--surface);border-radius:6px;box-shadow:var(--shadow4);margin:8px 0}
.done li .ic{color:var(--ok);margin-top:1px}
details{background:var(--surface);border-radius:var(--r);box-shadow:var(--shadow4);margin:8px 0;padding:0 16px}
details>summary{cursor:pointer;padding:12px 0;font-weight:600;list-style:none;display:flex;align-items:center;gap:8px}
details>summary::-webkit-details-marker{display:none}
details>summary::before{content:"";width:8px;height:8px;border-inline-end:2px solid var(--fg3);border-bottom:2px solid var(--fg3);transform:rotate(-45deg);transition:transform .15s;margin-inline-end:4px}
details[open]>summary::before{transform:rotate(45deg)}
details>div{padding:0 0 14px}
.path{border-inline-start:4px solid var(--brand);background:var(--surface);border-radius:var(--r);box-shadow:var(--shadow4);padding:6px 20px 8px;margin:12px 0}
.path.b{border-inline-start-color:var(--purple)}
.path .ph{display:flex;align-items:center;gap:8px;font-weight:600;font-size:15px;padding-top:10px}
.badge{display:inline-block;font-size:11px;font-weight:600;padding:1px 8px;border-radius:4px;background:var(--brand-bg);color:var(--brand);border:1px solid var(--brand-stroke)}
.badge.p{background:var(--purple-bg);color:var(--purple);border-color:var(--purple)}
.badge.w{background:var(--warn-bg);color:var(--warn);border-color:var(--warn-stroke)}
.badge.g{background:var(--ok-bg);color:var(--ok);border-color:var(--ok-stroke)}
.pager{display:flex;justify-content:space-between;gap:12px;margin-top:40px;flex-wrap:wrap}
.pager a{display:inline-flex;align-items:center;gap:8px;padding:10px 16px;border-radius:6px;border:1px solid var(--stroke2);background:var(--surface);color:var(--fg);font-weight:600}
.pager a:hover{border-color:var(--brand);color:var(--brand);text-decoration:none}
.pager a.primary{background:var(--brand);border-color:var(--brand);color:#fff}
.pager a.primary:hover{background:var(--brand-hover);color:#fff}
.diagram{background:var(--surface);border-radius:var(--r);box-shadow:var(--shadow4);padding:16px;margin:12px 0;overflow-x:auto}
.diagram svg{display:block;width:100%;height:auto;min-width:720px}
.diagram img{display:block;max-width:100%;height:auto;margin-inline:auto;background:#fff;border-radius:6px}
.cap{font-size:12px;color:var(--fg3);margin-top:8px;text-align:center}
.quote{font-family:Consolas,"Cascadia Mono",monospace;font-size:12.5px;background:var(--surface2);border:1px solid var(--stroke);border-radius:6px;padding:12px 14px;white-space:pre-wrap;margin:8px 0 12px}
.footer{margin-top:48px;padding-top:16px;border-top:1px solid var(--stroke);font-size:12px;color:var(--fg3)}
.coachband{background:var(--purple-bg);border:1px solid var(--purple);color:var(--fg);border-radius:var(--r);padding:10px 14px;display:flex;gap:10px;align-items:center;margin-bottom:16px;font-size:13px}
.coachband .ic{color:var(--purple)}
.kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:12px 0}
@media (max-width:860px){.kpis{grid-template-columns:repeat(2,minmax(0,1fr))}}
.kpi{background:var(--surface);border-radius:var(--r);box-shadow:var(--shadow4);padding:14px 16px}
.kpi .v{font-size:24px;font-weight:600;color:var(--brand)}.kpi .l{font-size:12px;color:var(--fg3)}
@media (max-width:900px){nav.rail{display:none}main{padding:20px 16px 48px}.topbar .sub{display:none}}
.mobilenav{display:none}
@media (max-width:900px){.mobilenav{display:flex;gap:6px;overflow-x:auto;padding:8px 12px;background:var(--surface);border-bottom:1px solid var(--stroke)}
.mobilenav a{white-space:nowrap;display:inline-flex;align-items:center;gap:6px;padding:6px 10px;border-radius:6px;font-size:13px;color:var(--fg2);border:1px solid var(--stroke)}
.mobilenav a.on{background:var(--brand-bg);color:var(--brand);border-color:var(--brand-stroke)}}
@media print{nav.rail,.topbar,.mobilenav,.pager{display:none}main{padding:0}details{box-shadow:none}details:not([open])>div{display:block}}
"""

CSS += r"""
:root{--bp-done:#DCEBFA}
@media (prefers-color-scheme:dark){:root{--bp-done:#0E3254}}
.bpband{background:var(--surface);border-radius:var(--r);box-shadow:var(--shadow4);margin:0 0 20px;padding:0 14px;border-top:3px solid var(--brand)}
.bpband>summary{padding:10px 0;font-weight:600;display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.bpband>summary .ic{color:var(--brand)}
.bpband .bps{font-weight:400;font-size:13px;color:var(--fg2)}
.bpband .bplg{margin-inline-start:auto;font-size:12px;font-weight:400;color:var(--fg3);display:inline-flex;align-items:center;gap:6px}
.bpband .lg{display:inline-block;width:14px;height:10px;border-radius:3px;margin-inline-start:8px}
.lg.d{background:var(--bp-done);border:1.5px solid var(--brand)}.lg.n{border:1.5px dashed var(--brand)}.lg.t{border:1.5px dashed var(--stroke2);opacity:.7}
.bpwrap{overflow-x:auto;padding:0 0 12px}.bpwrap svg{display:block;width:100%;height:auto;min-width:760px}
nav.rail a.locked,.mobilenav a.locked,a.tile.locked{opacity:.5;cursor:not-allowed}
nav.rail a.locked:hover,a.tile.locked:hover{background:none;box-shadow:var(--shadow4);border-color:transparent}
.lk{display:none;color:var(--fg3)}a.locked .lk{display:inline-flex}a.locked .num{display:none}
.pager a.locked{background:var(--surface2);border-color:var(--stroke2);color:var(--fg3);cursor:not-allowed}
.pager a.locked .ic{display:none}.pager a.locked .lk,.pager a.locked .lk .ic{display:inline-flex}
.progresspill{font-size:12px;background:rgba(255,255,255,.16);border:1px solid rgba(255,255,255,.35);border-radius:999px;padding:2px 10px;display:inline-flex;gap:6px;align-items:center;white-space:nowrap}
.verify{background:var(--surface);border-radius:var(--r);box-shadow:var(--shadow4);padding:18px 20px;margin:28px 0 0;border-inline-start:4px solid var(--brand)}
.verify h2{margin-top:0}
.verify.verified{border-inline-start-color:var(--ok)}
.verify .vstate{color:var(--ok);font-weight:600;display:flex;gap:8px;align-items:center;margin-bottom:8px}
form.unlock{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-top:8px}
form.unlock input{font:inherit;padding:7px 10px;border:1px solid var(--stroke2);border-bottom:2px solid var(--fg3);border-radius:4px;background:var(--surface);color:var(--fg);min-width:240px}
form.unlock input:focus{outline:none;border-bottom-color:var(--brand)}
form.unlock button{font:inherit;font-weight:600;padding:7px 16px;border-radius:4px;border:1px solid var(--brand);background:var(--brand);color:#fff;cursor:pointer;display:inline-flex;gap:6px;align-items:center}
form.unlock button:hover{background:var(--brand-hover)}
.vmsg{margin-top:8px;font-size:13px;min-height:1em}.vmsg.ok{color:var(--ok);font-weight:600}.vmsg.bad{color:var(--warn);font-weight:600}
.lockscreen{max-width:620px;margin:40px auto;text-align:center;background:var(--surface);border-radius:var(--r-lg);box-shadow:var(--shadow8);padding:36px 32px}
.lockscreen .big{width:64px;height:64px;border-radius:50%;background:var(--brand-bg);color:var(--brand);display:inline-flex;align-items:center;justify-content:center;margin-bottom:12px}
.lockscreen form.unlock{justify-content:center}
.btn{display:inline-flex;align-items:center;gap:8px;padding:8px 16px;border-radius:6px;border:1px solid var(--stroke2);background:var(--surface);color:var(--fg);font-weight:600;margin-top:14px}
.av{flex:none;width:36px;height:36px;border-radius:50%;color:#fff;font-weight:600;font-size:13px;display:inline-flex;align-items:center;justify-content:center}
.av.sm{width:26px;height:26px;font-size:11px}
.pcell{display:flex;gap:8px;align-items:center;font-weight:600;white-space:nowrap}
.pcard{display:flex;gap:14px;align-items:flex-start}
.codebox{display:flex;align-items:center;gap:12px;flex-wrap:wrap;background:var(--brand-bg);border:1px solid var(--brand-stroke);border-radius:var(--r);padding:14px 18px;margin:12px 0}
.codebox .code{font-family:Consolas,"Cascadia Mono",monospace;font-size:22px;font-weight:700;letter-spacing:1px;color:var(--brand)}
.code.hide{filter:blur(7px);user-select:none}
.codebox button{font:inherit;font-weight:600;padding:6px 12px;border-radius:4px;border:1px solid var(--brand);background:var(--surface);color:var(--brand);cursor:pointer}
.chk{list-style:none;padding:0}.chk li{display:flex;gap:10px;align-items:flex-start;padding:10px 12px;background:var(--surface);border-radius:6px;box-shadow:var(--shadow4);margin:8px 0}
.chk input{margin-top:4px;width:16px;height:16px;accent-color:var(--brand);flex:none}
body.coach{--brand:#5B5FC7;--brand-hover:#4F52B2;--brand-pressed:#3D3E78;--brand-bg:#EFEFFC;--brand-stroke:#C5C6F5;--bp-done:#E3E3FA;--info-bg:#F4F4FD}
@media (prefers-color-scheme:dark){body.coach{--brand:#9299F7;--brand-hover:#A3A9F8;--brand-pressed:#7F85F5;--brand-bg:#2B2C59;--brand-stroke:#4F52B2;--bp-done:#33356B;--info-bg:#22234A}}
body.coach .topbar{background:#4F52B2}
@media (prefers-color-scheme:dark){body.coach .topbar{background:#2F2F6B}}
body.coach .hero{background:linear-gradient(135deg,#4F52B2 0%,#8764B8 55%,#038387 100%)}
.draftbanner{display:flex;gap:8px;align-items:center;margin:0 0 16px;padding:10px 14px;border-radius:var(--r);background:var(--warn-bg);border:1px solid var(--warn-stroke);color:var(--fg)}
.draftbanner .ic{color:var(--warn)}
.heldback{background:#038387;color:#fff;font-size:12px;font-weight:600;padding:2px 10px;border-radius:999px;white-space:nowrap}
"""

import spec
_CH = spec.CH
def _g(n): return spec.need(n) or None
NAV_LEARNER = [
 ("Start here", [("index.html","home","Story &amp; introduction",None,None),("team.html","people","Team personas",None,None),("architecture.html","diagram","Solution architecture" if spec.experience_mode(spec.S) == "copilot" else "Agent architecture",None,None)]),
 ("The hack: Challenges 1–3", [(spec.fname(c["n"]), c["icon"], c["title"], str(c["n"]+1), _g(c["n"])) for c in _CH if not spec.is_bonus(c["n"])]),
 ("Finish", [("finish.html","trophy","Hack complete",None,3)]),
 ("Bonus (optional)", [(spec.fname(c["n"]), "star", c["title"], f'B{c["n"]-2}', 3) for c in _CH if spec.is_bonus(c["n"])]),
]
NAV_COACH = [
 ("Coach guide", [("index.html","coach","Run the event",None,None),("index.html#codes","key","Unlock codes",None,None),("copy.html","copy","Copy center",None,None),("index.html#personas","people","Personas to check",None,None)]),
 ("Verify Challenges 1–3", [(spec.cfname(c["n"]), c["icon"], c["title"], str(c["n"]+1), None) for c in _CH if not spec.is_bonus(c["n"])]),
 ("Verify bonus challenges", [(spec.cfname(c["n"]), "star", c["title"], f'B{c["n"]-2}', None) for c in _CH if spec.is_bonus(c["n"])]),
 ("Participant site", [(spec.LEARNER_HREF + "index.html","home","Open participant pages",None,None)]),
]

def page(fname, title, body, crumb="", site="learner", need=None, bp="", lockscreen="", script=""):
    nav = NAV_LEARNER if site=="learner" else NAV_COACH
    rail=[]; mob=[]
    for grp, items in nav:
        rail.append(f'<div class="grp">{grp}</div>')
        for href, ic, label, num, gate in items:
            on = ' class="on" aria-current="page"' if href==fname else ''
            g = f' data-gate="{gate}"' if gate else ''
            n = f'<span class="num">{num}</span>' if num else ''
            lk = f'<span class="lk" style="margin-inline-start:auto">{icon("lock",14)}</span>' if gate else ''
            rail.append(f'<a href="{href}"{on}{g}>{icon(ic)}<span>{label}</span>{n}{lk}</a>')
            mob.append(f'<a href="{href}"{on}{g}>{icon(ic,16)}{label}</a>')
    if site=="learner":
        brand = spec.EXP["brand"]
        right = f'<span class="progresspill">{icon("check",14)}<span data-progress>0 of 3 challenges done</span></span><a class="tb" href="index.html">{icon("home",18)}Home</a>'
        foot = spec.EXP["footer"]
        bodycls = ""
    else:
        brand = spec.EXP.get("coach_brand", "Coach guide · " + spec.EXP["brand"])
        right = f'<span class="heldback">Held back · coaches only</span><a class="tb" href="index.html">{icon("coach",18)}Coach home</a>'
        foot = spec.EXP.get("coach_footer", "Coach material. Keep this folder restricted to coaches and out of public repositories.")
        bodycls = ' class="coach"'
    needattr = f' data-need="{need}"' if need is not None else ''
    inner = f'{bp}{crumb}{body}'
    if lockscreen:
        inner = f'{lockscreen}<div id="gated">{inner}</div>'
    return f"""<!DOCTYPE html>
<html lang="en" dir="ltr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>{title} · {brand}</title>
<style>{CSS}</style>
</head>
<body{bodycls}{needattr}>
<header class="topbar">
{icon("sparkle",22)}
<span class="title">{brand}</span>
<span class="sub">{spec.EXP["org"]}</span>
<span class="spacer"></span>
{right}
</header>
<div class="mobilenav">{''.join(mob)}</div>
<div class="shell">
<nav class="rail" aria-label="Navigation">{''.join(rail)}</nav>
<main><div class="wrap">
{draft_banner()}{inner}
<div class="footer">{foot}</div>
</div></main>
</div>
{script}
</body>
</html>"""

def draft_banner():
    """Review drafts (intake.review_draft): a banner on EVERY learner and coach page, outside any encrypted part."""
    if not spec.review_draft(): return ""
    return (f'<div class="draftbanner" role="note">{icon("warning",18)}<span><b>{spec.draft_label()}</b>. '
            'Review draft: not for delivery until the scenario is approved.</span></div>')

def crumb(*parts):
    out=[]
    for p in parts:
        out.append(p)
    return '<div class="crumb">'+f' {icon("chevright",12)} '.join(out)+'</div>'

def callout(kind, ic, head, body):
    return f'<div class="callout {kind}">{icon(ic)}<div class="body"><div class="h">{head}</div>{body}</div></div>'

def table(headers, rows):
    h=''.join(f'<th>{x}</th>' for x in headers)
    r=''.join('<tr>'+''.join(f'<td>{c}</td>' for c in row)+'</tr>' for row in rows)
    return f'<table><thead><tr>{h}</tr></thead><tbody>{r}</tbody></table>'

def done(items):
    return '<ul class="done">'+''.join(f'<li>{icon("check")}<span>{i}</span></li>' for i in items)+'</ul>'

def details(summary, body, open_=False):
    o=' open' if open_ else ''
    return f'<details{o}><summary>{summary}</summary><div>{body}</div></details>'

def pager(prev, nxt, gate=None):
    a = f'<a href="{prev[0]}">{icon("chevleft",18)}{prev[1]}</a>' if prev else '<span></span>'
    g = f' data-gate="{gate}"' if gate else ''
    lk = f'<span class="lk">{icon("lock",16)}</span>' if gate else ''
    b = f'<a class="primary" href="{nxt[0]}"{g}>{lk}{nxt[1]}{icon("chevright",18)}</a>' if nxt else '<span></span>'
    return f'<div class="pager">{a}{b}</div>'

CSS += r"""
.sealph{color:var(--fg3);font-style:italic;display:inline-flex;gap:6px;align-items:center}
.sealph.blk,td.sealph{display:flex;padding:12px 14px;border:1px dashed var(--stroke2);border-radius:6px;background:var(--surface2);margin:4px 0}
td.sealph{display:table-cell;border-radius:0}
.slot>.var{display:none}.slot>.var.show{display:block}
.slot:not(:has(.var.show))>.var[data-v="0"]{display:block}
.copyblk{background:var(--surface);border-radius:var(--r);box-shadow:var(--shadow4);margin:12px 0;overflow:hidden}
.copyblk .cbh{display:flex;align-items:center;gap:10px;padding:10px 14px;background:var(--brand-bg);border-bottom:1px solid var(--brand-stroke);font-weight:600}
.copyblk .cbh .cbd{font-weight:400;font-size:12px;color:var(--fg3)}
.copyblk .cbh button{margin-inline-start:auto;font:inherit;font-weight:600;font-size:13px;padding:5px 12px;border-radius:4px;border:1px solid var(--brand);background:var(--brand);color:#fff;cursor:pointer;display:inline-flex;gap:6px;align-items:center}
.copyblk .cbh button.done{background:var(--ok);border-color:var(--ok)}
.copyblk pre{margin:0;padding:12px 14px;font-family:Consolas,"Cascadia Mono",monospace;font-size:12.5px;white-space:pre-wrap;max-height:420px;overflow:auto}
"""

def explain(items, uid="explain"):
    """The 'In plain terms' box under a challenge's main text: what each technical idea is and why it matters
    (never how to do it). Visible, tinted, semantic <aside>; people who already understood can skip it."""
    if not items: return ""
    rows = "".join(f'<dt>{x["term"]}</dt><dd>{x["what"]}' + (f'<span class="why"><b>Why it matters:</b> {x["why"]}</span>' if x.get("why") else "") + '</dd>' for x in items)
    return (f'<aside class="explain" aria-labelledby="{uid}"><h3 class="explain-h" id="{uid}">{icon("bulb",20)}In plain terms</h3>'
            f'<p class="explain-skip">Already clear? You can skip this box.</p><dl>{rows}</dl></aside>')

CSS += r"""
:root{--explain-bg:#E6F4F4;--explain-stroke:#038387;--explain-fg:#024A4C}
@media (prefers-color-scheme:dark){:root{--explain-bg:#0B2A2B;--explain-stroke:#4BB4B7;--explain-fg:#A6E3E5}}
.explain{background:var(--explain-bg);border:1px solid var(--explain-stroke);border-inline-start:5px solid var(--explain-stroke);border-radius:var(--r);padding:14px 18px 12px;margin:18px 0 10px;max-width:860px;color:var(--fg)}
.explain .explain-h{margin:0 0 2px;font-size:16px;line-height:22px;color:var(--explain-fg);display:flex;gap:8px;align-items:center}
.explain .explain-h .ic{color:var(--explain-stroke)}
.explain .explain-skip{font-size:12.5px;color:var(--fg2);margin:0 0 10px}
.explain dl{margin:0;display:grid;grid-template-columns:minmax(120px,max-content) 1fr;gap:8px 18px}
.explain dt{font-weight:600;color:var(--fg)}
.explain dd{margin:0;color:var(--fg)}
.explain .why{display:block;color:var(--fg2);margin-top:2px}
@media (max-width:640px){.explain dl{grid-template-columns:1fr;gap:2px}.explain dd{margin-bottom:8px}}
@media print{.explain{break-inside:avoid;border-color:#038387}}
a.tile.bonus .t .ib{background:var(--purple-bg);color:var(--purple)}
.badge.bonus{background:var(--purple-bg);color:var(--purple);border-color:var(--purple)}
.corenote{display:flex;gap:12px;align-items:flex-start;border-radius:var(--r);padding:12px 16px;margin:14px 0;background:var(--ok-bg);border:1px solid var(--ok-stroke)}
.corenote .ic{color:var(--ok);margin-top:2px}
"""
