# Everything a coach may need to copy, grouped by challenge. All text comes from the content spec.
import html as H
from icons import icon
import spec
from spec import S, CH, SKILLS, AGENT

EVAL_AT = S.get("evaluations_challenge", 3)   # challenge index; default = Bonus challenge 1

def tests(x):
    t = x["tests"]
    return f"Should trigger:      {t['should']}\nShould not trigger:  {t['should_not']}\nMust fail safely:    {t['must_fail']}"

def eval_prompts():
    return "\n".join(f"{e['id']} {e['prompt']}" for e in S.get("evaluations", []))

def eval_rules():
    return "\n\n".join(f"{e['id']} [{e['category']}] {e['prompt']}\n  Required:   {e['required']}\n  Prohibited: {e['prohibited']}\n  Pass rule:  {e['pass_rule']}" for e in S.get("evaluations", []))

def items(n):
    """(id, title, note, text) to copy for challenge n."""
    c = CH[n]["coach"]; out = []
    if c.get("release_message"):
        msg = c["release_message"] + (("\n\nRun these evaluation prompts and record each result in your Evidence Log:\n" + eval_prompts()) if n == EVAL_AT and S.get("evaluations") else "")
        out.append((f"msg{n}", "Release message for teams", "Paste into the event chat", msg))
    if spec.experience_mode(S) == "agent" and n == 0:
        out.append(("v1", "Agent v1 setup (Challenge 1)", "What a correct v1 looks like: one knowledge source, no skills", AGENT["instructions_v1"]))
    if spec.experience_mode(S) == "agent" and n == 1 and AGENT.get("instructions_v2"):
        out.append(("v2", "Agent instructions v2 (Challenge 2)", "Share only after hint 3", AGENT["instructions_v2"]))
    if n == 2 and AGENT.get("instructions_v3"):
        out.append(("v3", "Agent instructions v3 (end of the hack)", "Share only after hint 3", AGENT["instructions_v3"]))
    for k, it in enumerate(c.get("copy", [])):
        out.append((it.get("id", f"x{k}"), it["title"], it.get("note", ""), it["text"]))
    for x in [s for s in SKILLS if s["challenge"] == n]:
        out.append((f"sk-{x['name']}", f"Skill: {x['name']}", "Paste into Agent Builder · share only after hint 3", x["paste"]))
        out.append((f"t-{x['name']}", f"Test prompts: {x['name']}", "", tests(x)))
    if n == EVAL_AT and S.get("evaluations"):
        out.append(("evp", "Evaluation prompts (share with teams)", "Prompts only — never the pass rules", eval_prompts()))
        out.append(("evr", "Evaluation pass rules (coach only)", "Never share with teams", eval_rules()))
    return out

def block(i, title, note, text):
    n = f'<span class="cbd">{note}</span>' if note else ''
    return f'''<div class="copyblk"><div class="cbh">{icon("copy",16)}<span>{title}</span>{n}<button type="button" data-copy-from="#cp-{i}">{icon("copy",14)}Copy</button></div><pre id="cp-{i}">{H.escape(text)}</pre></div>'''
