"""Generate the Copilot-first learner site using the existing CIE page and gate helpers."""

import os
import sys

import blueprint
import diagrams
import gate
import spec
from layout import crumb, done, explain, page, pager, table

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
CH = spec.CH


def write(name, title, body, level=0, band=None):
    inner = (blueprint.live_band() if band is None else band) + crumb("Home", title) + body
    if level:
        iv, ct = gate.enc(level, inner)
        inner = (
            '<div id="lockscreen" class="lockscreen" hidden><h1>This page is locked</h1>'
            '<p>Ask your coach to check your work.</p><form class="unlock">'
            '<input type="password" aria-label="Coach code" placeholder="Coach types the code">'
            '<button type="submit">Unlock</button></form><div class="vmsg" role="status"></div></div>'
            f'<div id="gated" class="seal" data-l="{gate.lattr(level)}" data-iv="{iv}" data-ct="{ct}" hidden></div>'
        )
    html = page(name, title, inner, site="learner", need=gate.lattr(level) if level else None, script=gate.script())
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as file:
        file.write(html)


def bullets(items):
    return "<ul>" + "".join(f"<li>{item}</li>" for item in items) + "</ul>"


def verify(n):
    return (
        f'<section class="verify" data-verify="{n}"><h2>Coach check</h2>'
        '<div class="vstate" hidden>Checked by your coach.</div>'
        '<p>Ask your coach to check the evidence and enter the code.</p>'
        '<form class="unlock"><input type="password" autocomplete="off" aria-label="Coach code" '
        'placeholder="Coach types the code"><button type="submit">Check and unlock</button></form>'
        '<div class="vmsg" role="status" aria-live="polite"></div></section>'
    )


story = spec.STORY
tiles = "".join(
    f'<li><a href="{spec.fname(c["n"])}"'
    + (f' data-gate="{spec.need(c["n"])}"' if spec.need(c["n"]) else "")
    + f'>{spec.label(c["n"])}: {c["title"]}</a></li>'
    for c in CH
)
states = gate.state_slot(lambda levels: f'<div class="diagram">{diagrams.ladder(levels)}</div>')
write(
    "index.html",
    "Story and introduction",
    f'<section class="hero"><h1>{story["headline"]}</h1><p>{story["hero"]}</p></section>'
    f'<h2>The story</h2><p>{story["lede"]}</p>'
    + "".join(f"<p>{p}</p>" for p in story.get("paragraphs", []))
    + f'<p>{story["scenario"]}</p>{story.get("scope_html", "")}'
    + "<h2>The experience</h2><p>Use Microsoft 365 Copilot Chat and the apps named in each challenge. "
    "Review the results and protect your team's data.</p>"
    "<p>Finish the first three challenges to complete the experience. The two bonus challenges are optional.</p>"
    + f"<h2>Progress</h2>{states}<ul>{tiles}</ul>"
    '<p>Your coach checks the evidence before opening the next challenge.</p>'
    '<p><a href="data/README.md">Lab files</a> | <a href="#" data-reset>Reset progress on this device</a></p>',
)
write(
    "team.html",
    "Team personas",
    "<h1>Team personas</h1>"
    + table(["Persona", "Owns", "Can", "Cannot"], [
        [p["label"], p["owns"], p["can"], p["cannot"]] for p in spec.PERSONAS
    ]),
)
write(
    "architecture.html",
    "Solution architecture",
    "<h1>Solution architecture</h1>"
    + gate.state_slot(lambda levels: f'<div class="diagram">{diagrams.arch(levels)}</div>'),
)
for i, challenge in enumerate(CH):
    name = spec.fname(i)
    requirements = challenge.get("requirements") or challenge.get("build") or []
    reqs = bullets([f"<b>{title}.</b> {text}" for title, text in requirements])
    work = table(
        ["Persona", "Work", "Evidence"],
        [[spec.P[w["persona"]]["label"], w["work"], w["evidence"]] for w in challenge["work"]],
    )
    hints = "".join(f"<details><summary>{title}</summary><p>{text}</p></details>" for title, text in challenge["hints"])
    bonus = "<p>This bonus is optional and is not needed to finish.</p>" if spec.is_bonus(i) else ""
    if i == 4 and spec.bonus2_depends():
        bonus += "<p>Finish Bonus challenge 1 before starting this bonus.</p>"
    next_page = ("finish.html", "Complete") if i == 2 or i == 4 else (spec.fname(i + 1), spec.label(i + 1))
    body = (
        f'<h1>{spec.label(i)}: {challenge["title"]}</h1>{bonus}'
        f'<p>{challenge["goal"]}</p><h2>Outcomes</h2>{bullets(challenge["outcomes"])}'
        f'<h2>What your solution must do</h2>{reqs}{explain(challenge["explain"], f"explain-{i}")}'
        f'<h2>Done when</h2>{done(challenge["doneWhen"])}<h2>Who does what</h2>{work}'
        f'<h2>Hints</h2>{hints}<h2>If you run out of time</h2><p>{challenge.get("fallback", "")}</p>'
        f'{verify(i)}{pager(("index.html", "Home"), next_page, gate=spec.need(i + 1) if i < 4 and i != 2 else 3)}'
    )
    write(name, f'{spec.label(i)}: {challenge["title"]}', body, spec.need(i), blueprint.for_challenge(i))

finish = spec.S["finish"]
bonus_states = gate.slot([(0, "Both bonuses are optional."), (4, "Bonus 1 done."), ((4, 5), "Both bonuses done.")])
write(
    "finish.html",
    "Experience complete",
    f'<h1>Experience complete</h1><p>{finish["summary"]}</p>{bonus_states}'
    + "<h2>Before the demo</h2>"
    + done(finish["regression"])
    + "<h2>Discuss</h2>"
    + bullets(finish["debrief"]),
    3,
    blueprint.band(done={0, 1, 2}, now=set(), visible={3, 4}),
)
