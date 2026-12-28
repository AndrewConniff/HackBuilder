# Solution diagram engine. Everything is read from spec["diagram"] (nodes and edges, each tagged with the
# challenge index 0-4 that adds it: 0-2 = Challenges 1-3, the core; 3-4 = the two bonus challenges);
# skill nodes are derived from spec["skills"] so they never drift. The core diagram is complete after
# Challenge 3; bonus parts add to it and are drawn with a "BONUS" tag.
# One renderer feeds three views: the blueprint band (blueprint.py), the architecture page (arch) and the
# agent version ladder (ladder). Parts for challenges above the visible level are REDACTED at build time
# (their text is replaced before the SVG is written); gate.slot then encrypts each per-level variant.
import math
import spec
from icons import ICONS

D = spec.S["diagram"]
# kind -> (column, Fluent icon, Fluent 2 colour)
KIND = {
 "persona":  ("top",    "people",      "#605E5C"),
 "source":   ("left",   "data",        "#0F6CBD"),
 "library":  ("left",   "folder",      "#0F6CBD"),
 "list":     ("left",   "list",        "#038387"),
 "excel":    ("left",   "table",       "#107C41"),
 "review":   ("right",  "personcheck", "#8764B8"),
 "output":   ("right",  "doc",         "#C19C00"),
 "identity": ("bottom", "shield",      "#605E5C"),
 "agent":    ("agent",  "bot",         "#5B5FC7"),
 "copilot":  ("agent",  "sparkle",     "#5B5FC7"),
 "skill":    ("skill",  "sparkle",     "#5B5FC7"),
}
W = 1000; LX, LW = 10, 220; RX, RW = 770, 220; AX, AW = 300, 400
LLANE = (LX + LW + AX) / 2; RLANE = (AX + AW + RX) / 2   # edge lanes in the gaps
Y0 = 74; NH = 56; NG = 10; SH = 30; SG = 6

def nodes():
    ns = [dict(n) for n in D["nodes"] if n["kind"] != "skill"]
    if not any(n["kind"] in ("agent", "copilot") for n in ns):
        if spec.experience_mode(spec.S) == "copilot":
            ns.append({"id": "copilot", "kind": "copilot", "ch": 0, "title": "Microsoft 365 Copilot", "sub": "Chat and apps"})
        else:
            ns.append({"id": "agent", "kind": "agent", "ch": 0, "title": spec.AGENT["name"], "sub": "Agent Builder · read-only"})
    for x in spec.SKILLS:
        ns.append({"id": x["name"], "kind": "skill", "ch": x["challenge"], "title": x["name"],
                   "sub": x.get("validation_short", "validates first")})
    return ns
def edges(): return D.get("edges", [])

def layout():
    ns = nodes(); pos = {}
    col = lambda c: [n for n in ns if KIND[n["kind"]][0] == c]
    top, left, right, sk, bot = col("top"), col("left"), col("right"), col("skill"), col("bottom")
    if top:
        tw = min(190, (W - 20 - 12 * (len(top) - 1)) / len(top)); tx = (W - (tw * len(top) + 12 * (len(top) - 1))) / 2
        for i, n in enumerate(top): pos[n["id"]] = (tx + i * (tw + 12), 10, tw, 48)
    for i, n in enumerate(left): pos[n["id"]] = (LX, Y0 + i * (NH + NG), LW, NH)
    for i, n in enumerate(right): pos[n["id"]] = (RX, Y0 + i * (NH + NG), RW, NH)
    rows = math.ceil(len(sk) / 2)
    ah = max(62 + rows * (SH + SG) + 26, len(left) * (NH + NG) - NG, len(right) * (NH + NG) - NG)
    agent = [n for n in ns if n["kind"] in ("agent", "copilot")][0]
    pos[agent["id"]] = (AX, Y0, AW, ah)
    for i, n in enumerate(sk):
        c, r = i % 2, i // 2
        pos[n["id"]] = (AX + 12 + c * 192, Y0 + 62 + r * (SH + SG), 184, SH)
    by = Y0 + ah + 14
    for n in bot: pos[n["id"]] = (10, by, W - 20, 28)
    height = by + (40 if bot else 6)
    return ns, pos, height, agent

def _set(x):
    if x is None: return set()
    return set(x) if isinstance(x, (set, frozenset, list, tuple)) else set(range(x))
def _state(ch, done, now):
    if done is None: return "s-todo"
    return "s-done" if ch in done else ("s-now" if ch in now else "s-todo")
def from_levels(levels):
    """Unlocked gate levels -> (done, now) challenge-index sets for the learner blueprint."""
    lv = set(levels); c = len([l for l in (1, 2, 3) if l in lv])
    if c < 3: return set(range(c)), {c}
    done = {0, 1, 2} | ({3} if 4 in lv else set()) | ({4} if 5 in lv else set())
    return done, {3, 4} - done
def _ic(name, x, y, size, color):
    return f'<svg x="{x}" y="{y}" width="{size}" height="{size}" viewBox="0 0 24 24" style="color:{color}">{ICONS[name]}</svg>'
def _esc(t): return str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def _colof(r):
    x = r[0]
    return "top" if r[1] < Y0 else ("left" if x == LX else ("right" if x == RX else ("bottom" if r[2] > W / 2 else "agent")))

def _route(a, b):
    """Orthogonal routes through the gap lanes so edges never cross node boxes. Returns (path d, label x, label y)."""
    ca, cb = _colof(a), _colof(b)
    ax, ay, aw, ah = a; bx, by, bw, bh = b
    amy, bmy = ay + ah / 2, by + bh / 2
    def inner(r, c): return (r[0] + r[2]) if c == "left" else r[0]
    if ca == "top":
        px = ax + aw / 2
        if cb in ("left", "right"):
            lane = LLANE if cb == "left" else RLANE
            return f"M{px:.0f} {ay+ah:.0f} L{px:.0f} {Y0-8} L{lane:.0f} {Y0-8} L{lane:.0f} {bmy:.0f} L{inner(b, cb):.0f} {bmy:.0f}", lane, bmy - 5
        tx = min(max(px, bx + 20), bx + bw - 20)
        return f"M{px:.0f} {ay+ah:.0f} L{px:.0f} {Y0-8} L{tx:.0f} {Y0-8} L{tx:.0f} {by:.0f}", tx, Y0 - 11
    if {ca, cb} <= {"left", "agent"} and ca != cb or {ca, cb} <= {"right", "agent"} and ca != cb:
        side = "left" if "left" in (ca, cb) else "right"
        y = amy if ca == side else bmy
        x1 = inner(a, ca) if ca == side else (AX if side == "left" else AX + AW)
        x2 = inner(b, cb) if cb == side else (AX if side == "left" else AX + AW)
        return f"M{x1:.0f} {y:.0f} L{x2:.0f} {y:.0f}", (x1 + x2) / 2, y - 5
    if ca == cb and ca in ("left", "right"):
        lane = LLANE if ca == "left" else RLANE
        return f"M{inner(a, ca):.0f} {amy:.0f} L{lane:.0f} {amy:.0f} L{lane:.0f} {bmy:.0f} L{inner(b, cb):.0f} {bmy:.0f}", lane, (amy + bmy) / 2
    if ca == "skill" or cb == "skill":
        return "", 0, 0      # skills sit inside the agent; draw their flow as agent edges instead
    # anything else (e.g. left <-> right, to the identity bar): straight line between centres
    return f"M{ax+aw/2:.0f} {ay+ah:.0f} L{bx+bw/2:.0f} {by:.0f}", (ax + aw / 2 + bx + bw / 2) / 2, (ay + ah + by) / 2

STYLE = """<style>
.sol text{font-family:var(--font)}.sol .t{font-size:12.5px;font-weight:600}.sol .s{font-size:10.5px}.sol .tag{font-size:9.5px;font-weight:700}
.sol .bx{stroke-width:1.3}.sol .el{font-size:10px;font-style:italic;paint-order:stroke;stroke:var(--surface);stroke-width:3px}
.sol .s-done .bx{fill:var(--bp-done);stroke:var(--brand)}.sol .s-done .t{fill:var(--fg)}.sol .s-done .s,.sol .s-done .el{fill:var(--fg2)}.sol .s-done .tag{fill:var(--brand)}
.sol .s-now .bx{fill:var(--surface);stroke:var(--brand);stroke-width:2;stroke-dasharray:6 4;animation:bpdash 1.6s linear infinite}
.sol .s-now .t{fill:var(--fg)}.sol .s-now .s,.sol .s-now .el{fill:var(--fg2)}.sol .s-now .tag{fill:var(--brand)}
.sol .s-todo .bx{fill:none;stroke:var(--stroke2);stroke-dasharray:3 4}.sol .s-todo .t,.sol .s-todo .s,.sol .s-todo .tag,.sol .s-todo .el{fill:var(--fg3)}.sol .s-todo{opacity:.6}
.sol .ln{fill:none;stroke-width:1.5}.sol .s-done .ln{stroke:var(--brand)}.sol .s-now .ln{stroke:var(--brand);stroke-dasharray:5 4}.sol .s-todo .ln{stroke:var(--stroke2);stroke-dasharray:2 4}
.sol .ok{display:none;fill:var(--ok)}.sol .s-done .ok{display:inline}
@keyframes bpdash{to{stroke-dashoffset:-20}}@media (prefers-reduced-motion:reduce){.sol .s-now .bx{animation:none}}
</style>"""

_MID = [0]
def solution(done=None, now=None, redact=True, label="Solution blueprint", visible=None):
    """done / now = sets of challenge indexes (an int n means 0..n-1 done). Parts outside done | now | visible are redacted."""
    _MID[0] += 1; mid = f"solar{_MID[0]}"    # one arrow-marker id per drawing: ids stay unique when a page shows several
    full = done is None and now is None
    done = set(range(5)) if full else _set(done); now = _set(now) if isinstance(now, (set, frozenset, list, tuple)) else ({now} if now is not None else set())
    vis = set(range(5)) if (full or not redact) else (done | now | _set(visible))
    hide = lambda ch: redact and ch not in vis
    ns, pos, H, agent = layout(); byid = {n["id"]: n for n in ns}
    p = [f'<svg class="sol bp" viewBox="0 0 {W} {H}" role="img" aria-label="{_esc(label)}: finished parts are filled in, the part you are building has a moving outline, later parts are locked">',
         STYLE, f'<defs><marker id="{mid}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" style="fill:var(--fg3)"/></marker></defs>']
    for e in edges():
        a, b = pos.get(e["from"]), pos.get(e["to"])
        if not a or not b: continue
        ch = max(e.get("ch", 0), byid[e["from"]]["ch"], byid[e["to"]]["ch"])
        d, lx, ly = _route(a, b)
        if not d: continue
        lab = "" if hide(ch) else _esc(e.get("label", ""))
        p.append(f'<g class="{_state(ch, done, now)}" data-ch="{ch}"><path class="ln" d="{d}" marker-end="url(#{mid})"/>'
                 + (f'<text class="el" x="{lx:.0f}" y="{ly:.0f}" text-anchor="middle">{lab}</text>' if lab else "") + '</g>')
    order = sorted(ns, key=lambda n: (n["kind"] == "skill", n["kind"] not in ("agent", "copilot")))
    for n in order:
        x, y, w, h = pos[n["id"]]; ch = n["ch"]; _col, ic, color = KIND[n["kind"]]
        st = _state(ch, done, now)
        if n["kind"] in ("agent", "copilot"):
            seen = vis if redact else set(range(5))
            v = f"Agent v{min(3, max([c for c in seen if c < 3] or [0]) + 1)}" + (" + bonus" if seen & {3, 4} else "")
            k = len([x for x in spec.SKILLS if x["challenge"] in seen])
            subtitle = f'{v} · {spec.plural(k)} · {_esc(n.get("sub",""))}' if n["kind"] == "agent" else _esc(n.get("sub", ""))
            note = D.get("agent_note","Every skill validates before it answers · no write actions") if n["kind"] == "agent" else D.get("copilot_note", "Review outputs before use")
            p.append(f'<g class="{st}" data-ch="{ch}"><rect class="bx" x="{x}" y="{y}" width="{w}" height="{h}" rx="10"/>'
                     f'{_ic(ic, x+12, y+10, 22, color)}<text class="t" x="{x+42}" y="{y+22}" style="font-size:14px">{_esc(n["title"])}</text>'
                     f'<text class="s" x="{x+42}" y="{y+38}">{subtitle}</text>'
                     f'<text class="tag" x="{x+w-10}" y="{y+18}" text-anchor="end">{spec.tag(ch)}</text>'
                     f'<text class="s" x="{x+w/2}" y="{y+h-10}" text-anchor="middle">{_esc(note)}</text></g>')
            continue
        t = "🔒 Locked" if hide(ch) else _esc(n["title"])
        sub = f"shown in {spec.label(ch)}" if hide(ch) else _esc(n.get("sub", ""))
        if n["kind"] == "skill":
            p.append(f'<g class="{st}" data-ch="{ch}"><rect class="bx" x="{x}" y="{y}" width="{w}" height="{h}" rx="6"/>'
                     f'{_ic("sparkle", x+6, y+7, 16, color)}<text class="t" x="{x+26}" y="{y+13}" style="font-size:11.5px">{t}</text>'
                     f'<text class="s" x="{x+26}" y="{y+25}" style="font-size:9.5px">{sub}</text>'
                     f'<text class="tag" x="{x+w-6}" y="{y+13}" text-anchor="end">{"B" + str(ch-2) if spec.is_bonus(ch) else "v" + str(ch+1)}</text></g>')
            continue
        if n["kind"] == "identity":
            p.append(f'<g class="{st}" data-ch="{ch}"><rect class="bx" x="{x}" y="{y}" width="{w}" height="{h}" rx="6"/>'
                     f'{_ic("shield", x+8, y+5, 18, color)}<text class="s" x="{x+w/2}" y="{y+18}" text-anchor="middle" style="font-weight:600">{t}{(" — " + sub) if sub and not hide(ch) else ""}</text>'
                     f'<text class="tag" x="{x+w-8}" y="{y+18}" text-anchor="end">{spec.tag(ch)}</text></g>')
            continue
        p.append(f'<g class="{st}" data-ch="{ch}"><rect class="bx" x="{x}" y="{y}" width="{w}" height="{h}" rx="8"/>'
                 f'{_ic("lock" if hide(ch) else ic, x+10, y+10, 20, color)}<text class="t" x="{x+38}" y="{y+22}">{t}</text>'
                 f'<text class="s" x="{x+38}" y="{y+38}">{sub}</text><text class="tag" x="{x+w-8}" y="{y+h-8}" text-anchor="end">{spec.tag(ch)}</text>'
                 f'<text class="ok" x="{x+w-8}" y="{y+18}" text-anchor="end" style="font-size:13px;font-weight:700">✓</text></g>')
    p.append('</svg>')
    return ''.join(p)

def arch(levels=(1, 2, 3, 4, 5)):
    """Architecture page: every unlocked part plus the current challenge; later parts redacted."""
    done, now = from_levels(levels)
    return solution(done=done, now=now, redact=len(done) < 5, label="Solution architecture")

LSTYLE = """<style>.dg-t{fill:var(--fg);font:600 13px var(--font)}.dg-s{fill:var(--fg2);font:12px var(--font)}.dg-e{fill:var(--fg3);font:italic 11px var(--font)}
.dg-ln{stroke:var(--fg3);stroke-width:1.4;fill:none}.dg-grp2{fill:var(--surface2);stroke:var(--stroke2);stroke-dasharray:4 3}</style>"""
def ladder(levels=(1, 2, 3, 4, 5)):
    """Agent versions: Challenge 1-3 (v1-v3, the core) then Bonus 1 and Bonus 2; skills of locked challenges are redacted."""
    if spec.experience_mode(spec.S) == "copilot":
        done, now = from_levels(levels)
        seen = done | now
        parts = ['<svg viewBox="0 0 1000 100" role="img" aria-label="Challenge progression">', LSTYLE]
        for i in range(5):
            x = 20 + i * 195
            title = _esc(spec.CHT[i][:26]) if i in seen else "Locked"
            parts.append(f'<text class="dg-t" x="{x}" y="35">{spec.label(i)}</text>')
            parts.append(f'<text class="dg-s" x="{x}" y="60">{title}</text>')
        return "".join(parts) + "</svg>"
    P = "#5B5FC7"; done, now = from_levels(levels); seen = done | now
    cols = [spec.skills_on(n) for n in range(5)]; top = max(len(c) for c in cols)
    base = max(300, 60 + top * 42)
    p = [f'<svg viewBox="0 0 1000 {base+56}" role="img" aria-label="The agent grows from version 1 with no skills to version 3 with {len(cols[2])} skills; the bonus challenges add more">', LSTYLE]
    for i in range(5):
        x = 30 + i * 194; w = 180; sk = cols[i]; k = len(sk)
        if i == 3: p.append(f'<line x1="{x-8}" y1="20" x2="{x-8}" y2="{base+44}" style="stroke:var(--stroke2);stroke-dasharray:4 4"/><text class="dg-e" x="{x-4}" y="16">optional bonus</text>')
        p.append(f'<text class="dg-t" x="{x+w/2}" y="{base+22}" text-anchor="middle">{spec.label(i)} · {spec.plural(k)}</text>')
        p.append(f'<text class="dg-s" x="{x+w/2}" y="{base+40}" text-anchor="middle">{"🔒 locked" if i not in seen else _esc(spec.CHT[i])[:26]}</text>')
        p.append(f'<line x1="{x}" y1="{base}" x2="{x+w}" y2="{base}" class="dg-ln"/>')
        if k == 0:
            p.append(f'<rect class="dg-grp2" x="{x+6}" y="{base-40}" width="{w-12}" height="34" rx="6"/><text class="dg-e" x="{x+w/2}" y="{base-18}" text-anchor="middle">name + 1 knowledge source</text>')
        for j, s in enumerate(sk):
            n, ch = s["name"], s["challenge"]; new = ch == i
            n = "🔒 locked skill" if ch not in seen else n
            y = base - 6 - (j + 1) * 42
            p.append(f'<rect x="{x+6}" y="{y}" width="{w-12}" height="36" rx="6" fill="{P}" fill-opacity="{".85" if new else ".16"}" stroke="{P}" stroke-opacity=".5"/>')
            p.append(f'<text x="{x+w/2}" y="{y+23}" text-anchor="middle" style="font:600 12px var(--font);fill:{"#fff" if new else "var(--fg)"}">{_esc(n)}</text>')
    p.append('</svg>')
    return ''.join(p)
