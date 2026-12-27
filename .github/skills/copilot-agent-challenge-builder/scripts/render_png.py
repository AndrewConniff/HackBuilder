# Render every diagram view to PNG so it can be checked by eye before publishing, and run a built-in SVG check on every view.
# Usage (from the run folder, S=<skill>/scripts): python3 $S/render_png.py [diagrams] [--spec spec/content-spec.json]
# SVG check (always runs; it is the only check when no PNG renderer is available - then the result says
# "checked on SVG, not rendered"): in every learner view the parts of later challenges are redacted (no locked node,
# skill or challenge title is shown) and every unlocked part is shown; no two node boxes partly overlap; every label sits
# inside the drawing (FAIL) and every node title fits its box (WARN). Exit 1 on any FAIL.
# Writes one learner variant per progress state (s0 = start ... s3 = hack complete, s3b1 / s3b2 / s3b12 = bonus done):
# blueprint-*, arch-*, ladder-*; plus coach-full and coach-<challenge> views.
# CSS variables are resolved to the light Fluent theme so the SVGs render outside the page.
import os, re, sys, shutil, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import diagrams, layout, spec
_args = [a for i, a in enumerate(sys.argv[1:], 1) if not a.startswith("--spec") and sys.argv[i-1] != "--spec"]
out = _args[0] if _args else os.path.join(spec.RUN, "diagrams")
os.makedirs(out, exist_ok=True)
VARS = {}
for k, v in re.findall(r"--([\w-]+)\s*:\s*([^;}]+)[;}]", layout.CSS): VARS.setdefault(k, v.strip())   # first = light theme
VARS.setdefault("font", "'Segoe UI', Arial, sans-serif")
VARS = {k: v.replace('"', "'") for k, v in VARS.items()}   # values land inside style="..." attributes: no double quotes
def resolve(svg):
    for _ in range(3): svg = re.sub(r"var\(--([\w-]+)\)", lambda m: VARS.get(m.group(1), "#888"), svg)
    svg = svg.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ', 1)
    return svg.replace("<style>", "<style>svg{background:#fff}", 1)
views = {}
STATES = {"s0": (), "s1": (1,), "s2": (1, 2), "s3": (1, 2, 3), "s3b1": (1, 2, 3, 4), "s3b2": (1, 2, 3, 5), "s3b12": (1, 2, 3, 4, 5)}
for k, lv in STATES.items():
    d, n = diagrams.from_levels(lv)
    views[f"blueprint-{k}"] = diagrams.solution(done=d, now=n)
    views[f"arch-{k}"] = diagrams.arch(lv)
    views[f"ladder-{k}"] = diagrams.ladder(lv)
views["coach-full"] = diagrams.solution(redact=False)
for n in range(5):
    views["coach-" + spec.fname(n)[:-5]] = diagrams.solution(done=(set(range(n)) if n < 3 else {0, 1, 2}), now={n}, redact=False)
def to_png(svgp, pngp):
    try:
        import cairosvg; cairosvg.svg2png(url=svgp, write_to=pngp, output_width=1600); return "cairosvg"
    except Exception: pass
    if shutil.which("rsvg-convert"):
        subprocess.run(["rsvg-convert", "-w", "1600", "-o", pngp, svgp], check=True); return "rsvg-convert"
    for b in ("msedge", "microsoft-edge", "google-chrome", "chromium", "chromium-browser"):
        if shutil.which(b):
            subprocess.run([b, "--headless", "--disable-gpu", f"--screenshot={os.path.abspath(pngp)}", "--window-size=1600,1000", "file://" + os.path.abspath(svgp)], check=True, capture_output=True); return b
    return None
used = None
for name, svg in views.items():
    sp = os.path.join(out, name + ".svg"); open(sp, "w", encoding="utf-8").write(resolve(svg))
    used = to_png(sp, os.path.join(out, name + ".png")) or used
print(f"{len(views)} views written to {out} " + (f"(PNG via {used})" if used else "(SVG only: install cairosvg, rsvg-convert or a Chromium browser for PNG)"))

# ---- built-in SVG check
import xml.etree.ElementTree as ET
NS = "{http://www.w3.org/2000/svg}"
FS = {"t": 12.5, "s": 10.5, "tag": 9.5, "el": 10, "ok": 13, "dg-t": 13, "dg-s": 12, "dg-e": 11}
def walk(el, inside_icon=False, depth=0):
    """Yield (element, group) for elements of the top-level drawing; nested icon <svg>s are skipped."""
    for ch in el:
        tag = ch.tag.replace(NS, "")
        if tag == "svg": continue
        yield ch, el
        yield from walk(ch, inside_icon, depth + 1)
def tsize(t):
    m = re.search(r"font-size:\s*([\d.]+)px", t.get("style", "")) or re.search(r"font:[^;]*?([\d.]+)px", t.get("style", ""))
    if m: return float(m.group(1))
    return FS.get((t.get("class") or "").split(" ")[0], 12.0)
def extent(t):
    s = "".join(t.itertext()); fs = tsize(t); w = len(s) * fs * 0.55
    x = float(t.get("x", 0)); y = float(t.get("y", 0)); a = t.get("text-anchor", "start")
    x0 = x - w / 2 if a == "middle" else (x - w if a == "end" else x)
    return s, x0, x0 + w, y - fs, y
fails, warns = [], []
node_titles = {n["title"]: n["ch"] for n in spec.S["diagram"]["nodes"] if n["kind"] not in ("agent", "copilot")}
node_titles.update({x["name"]: x["challenge"] for x in spec.SKILLS})
for name, svg in views.items():
    root = ET.fromstring(resolve(svg).encode("utf-8"))
    vb = [float(v) for v in root.get("viewBox", "0 0 0 0").split()]; W, H = vb[2], vb[3]
    texts, boxes = [], []
    for el, parent in walk(root):
        tag = el.tag.replace(NS, "")
        if tag == "text":
            s, x0, x1, y0, y1 = extent(el); texts.append(s.strip())
            if s.strip() and (x0 < -2 or x1 > W + 2 or y0 < -2 or y1 > H + 2): fails.append(f"{name}: label '{s.strip()[:30]}' runs outside the drawing")
        if tag == "g" and el.get("data-ch") is not None:
            r = next((c for c in el if c.tag.replace(NS, "") == "rect" and "bx" in (c.get("class") or "")), None)
            if r is None: continue
            b = tuple(float(r.get(k)) for k in ("x", "y", "width", "height")); boxes.append((b, el))
            t = next((c for c in el if c.tag.replace(NS, "") == "text" and (c.get("class") or "") == "t"), None)
            if t is not None:
                s, x0, x1, _, _ = extent(t)
                if x1 > b[0] + b[2] + 4: warns.append(f"{name}: title '{s[:30]}' may not fit its box (check it by eye)")
    for i in range(len(boxes)):
        (ax, ay, aw, ah), _ = boxes[i]
        for j in range(i + 1, len(boxes)):
            (bx, by, bw, bh), _ = boxes[j]
            ix = min(ax + aw, bx + bw) - max(ax, bx); iy = min(ay + ah, by + bh) - max(ay, by)
            inside = (ax <= bx and ay <= by and ax + aw >= bx + bw and ay + ah >= by + bh) or (bx <= ax and by <= ay and bx + bw >= ax + aw and by + bh >= ay + ah)
            if ix > 1 and iy > 1 and not inside: fails.append(f"{name}: two node boxes overlap at ({max(ax, bx):.0f}, {max(ay, by):.0f})")
    m = re.match(r"(blueprint|arch|ladder)-(s\w+)$", name)
    if not m: continue
    lv = STATES[m.group(2)]; done, now = diagrams.from_levels(lv); seen = done | now
    if m.group(1) == "arch" and len(done) >= 5: seen = set(range(5))
    shown = set(texts) | {t.split(" — ")[0] for t in texts}
    locked = {t for t, ch in node_titles.items() if ch not in seen}
    if m.group(1) == "ladder": locked |= {spec.CHT[i][:26] for i in range(5) if i not in seen}
    for t in sorted(locked):
        if t in shown and not any(node_titles.get(t) == c for c in seen): fails.append(f"{name}: locked part '{t}' is visible before its challenge opens")
    if m.group(1) != "ladder":
        for t, ch in node_titles.items():
            if ch in seen and t not in shown: fails.append(f"{name}: unlocked part '{t}' is missing")
for w in sorted(set(warns)): print("WARN", w)
for f in dict.fromkeys(fails): print("FAIL", f)
print(f"SVG check on {len(views)} views ({len([v for v in views if not v.startswith('coach')])} learner, {len([v for v in views if v.startswith('coach')])} coach): "
      + ("FAIL" if fails else "PASS") + ("" if used else " - checked on SVG, not rendered: no PNG renderer is available, so look at the SVGs in a browser when you can"))
sys.exit(1 if fails else 0)
