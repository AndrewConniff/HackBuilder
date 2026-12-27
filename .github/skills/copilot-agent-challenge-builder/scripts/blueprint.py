# Solution blueprint band at the top of every page: the full finished solution (diagrams.solution),
# sized for the whole diagram, filled in challenge by challenge. The CORE solution is complete after
# Challenge 3; the two bonus challenges add to it. Later parts are redacted at build time and each
# per-state variant is encrypted (gate.state_slot), so they appear only after a code unlocks them.
from icons import icon
import spec, diagrams
L = spec.label

def _status(done, now):
    if done >= {0, 1, 2, 3, 4}:
        return "Hack complete · both bonus challenges done"
    if done >= {0, 1, 2}:
        b = sorted(done & {3, 4})
        return "Hack complete · main solution built" + (f" · {', '.join(L(x) for x in b)} done" if b else " · bonus challenges open")
    cur = min(now) if now else 0
    if not done:
        return f"Building {L(cur)} of 3 — {spec.CHT[cur]}"
    return f"Done: {', '.join(L(x) for x in sorted(done))} · building {L(cur)} — {spec.CHT[cur]}"

def band(done=None, now=None, redact=True, visible=None, status=None):
    d = diagrams._set(done); n = diagrams._set(now) if isinstance(now, (set, frozenset, list, tuple)) else ({now} if now is not None else set())
    st = status or _status(d, n)
    return f'''<details class="bpband" open><summary>{icon("diagram",18)}<span class="bpt">Solution blueprint</span><span class="bps">{st}</span>
<span class="bplg"><i class="lg d"></i>Done <i class="lg n"></i>Building now <i class="lg t"></i>Later</span></summary>
<div class="bpwrap">{diagrams.solution(done=d, now=n, redact=redact, visible=visible)}</div></details>'''

def for_challenge(n, redact=True):
    """Band shown on challenge n's own page: earlier core parts done, this challenge highlighted."""
    if spec.is_bonus(n):
        return band(done={0, 1, 2}, now={n}, visible={3, 4}, redact=redact,
                    status=f"Hack complete · now working on {L(n)} (optional)")
    return band(done=set(range(n)), now={n}, redact=redact)

def live_band():
    """Pages that are always open (index, team, architecture): one encrypted variant per progress state."""
    import gate
    return gate.state_slot(lambda lv: band(*diagrams.from_levels(lv)))

def full(title="Full solution — core (Challenges 1–3) plus both bonus challenges"):
    """Coach view: the whole diagram, nothing redacted."""
    return f'<div class="diagram">{diagrams.solution(redact=False, label=title)}<div class="cap">{title}</div></div>'
