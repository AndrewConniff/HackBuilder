# Generate gate secrets for ONE experience and keep a record of every delivery.
#   First run : per-experience salt, five WORD-NNNN unlock codes (after Challenge 1, 2, 3, Bonus 1, Bonus 2), a master
#               coach preview code, a versioned localStorage key, five fresh AES level keys (.levelkeys.json) and the
#               delivery record (deliveries.json) with delivery 1. The Challenge 3 code opens BOTH bonus challenges.
#   New delivery (--new-delivery, alias --rotate): issues a NEW code set for the next cohort (new codes, salt, storage
#               key AND level keys), marks the previous delivery retired in deliveries.json (its codes are kept there so
#               test_unlock.js can prove they no longer open anything), records the new delivery (id, date, code set id)
#               and, with --out, rebuilds both packs so the learner pages, coach site stamp and coach pack match.
# All files sit beside the spec (spec/gate.json, spec/.levelkeys.json, spec/deliveries.json) and are copied ONLY into
# the coach pack (coach/build/spec/). Never into the learner pack, a public repository or another experience.
# Usage (from the run folder, S=<skill>/scripts):
#   python3 $S/new_gate.py --spec spec/content-spec.json [--delivery-id D1] [--date YYYY-MM-DD]
#   python3 $S/new_gate.py --spec spec/content-spec.json --new-delivery [--delivery-id D2] [--date YYYY-MM-DD] [--note "..."] \
#           [--out pack --zips zips]
import argparse, base64, datetime, json, os, re, secrets, subprocess, sys
LABELS = ["Challenge 1", "Challenge 2", "Challenge 3", "Bonus challenge 1", "Bonus challenge 2"]
OPENS = ["opens Challenge 2", "opens Challenge 3", "opens both bonus challenges + Hack complete", "marks Bonus 1 done", "marks Bonus 2 done"]
FALLBACK = ["FOUNDATION", "SKILLED", "COMPLETE", "BONUSONE", "BONUSTWO"]
HERE = os.path.dirname(os.path.abspath(__file__))

def word(c, i):
    w = c.get("code_word") or (c.get("title", "").split() or [FALLBACK[i]])[0]
    w = re.sub(r"[^A-Z]", "", w.upper())
    return w if len(w) >= 4 else FALLBACK[i]

def now(): return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", default=os.environ.get("CHALLENGE_SPEC") or os.path.join("spec", "content-spec.json"))
    ap.add_argument("--new-delivery", "--rotate", dest="new", action="store_true", help="issue a new code set for a new cohort and record the delivery")
    ap.add_argument("--force", action="store_true", help="same as --new-delivery (kept for older notes)")
    ap.add_argument("--delivery-id", default=None, help="delivery id to record (default D<n>)")
    ap.add_argument("--date", default=None, help="delivery date YYYY-MM-DD (default today)")
    ap.add_argument("--note", default="", help="optional note for the delivery record (no learner data)")
    ap.add_argument("--out", default=None, help="with --new-delivery: rebuild both packs into this folder")
    ap.add_argument("--zips", default=None, help="with --out: also write the two zips into this folder")
    a = ap.parse_args(); new = a.new or a.force
    d = os.path.dirname(os.path.abspath(a.spec)); out = os.path.join(d, "gate.json")
    kf = os.path.join(d, ".levelkeys.json"); df = os.path.join(d, "deliveries.json")
    if os.path.exists(out) and not new:
        raise SystemExit(f"{out} exists; keeping it so issued codes keep working. For a new cohort use --new-delivery.")
    date = a.date or datetime.date.today().isoformat()
    try: datetime.date.fromisoformat(date)
    except ValueError: raise SystemExit(f"--date {date}: use YYYY-MM-DD")
    s = json.load(open(a.spec, encoding="utf-8"))
    slug = re.sub(r"[^a-z0-9]+", "-", s["experience"].get("slug", s["experience"]["name"]).lower()).strip("-")
    rec = json.load(open(df, encoding="utf-8")) if os.path.exists(df) else {"deliveries": []}
    dl = rec.setdefault("deliveries", [])
    if os.path.exists(out):    # retire the current code set (gate.json made before 1.3.0 has no delivery: record it now)
        old = json.load(open(out, encoding="utf-8"))
        cur = next((x for x in dl if x.get("status") == "current"), None)
        if cur is None:
            cur = {"id": (old.get("delivery") or {}).get("id") or f"D{len(dl) + 1}", "date": (old.get("delivery") or {}).get("date", "not recorded"),
                   "code_set_id": old.get("code_set_id") or "pre-1.3", "issued_at": "not recorded"}
            dl.append(cur)
        cur.update({"status": "retired", "retired_at": now(), "codes": old["codes"], "master": old["master"]})
    did = a.delivery_id or f"D{len(dl) + 1}"
    if any(x.get("id") == did for x in dl): raise SystemExit(f"delivery id {did} is already recorded in {df}; pick another --delivery-id")
    used = {c for x in dl for c in x.get("codes", []) + ([x["master"]] if x.get("master") else [])}
    def code(w):
        while True:
            c = f"{w}-{1000 + secrets.randbelow(9000)}"
            if c not in used: used.add(c); return c
    # code k is given after challenge index k is checked: word from that challenge's theme
    codes = [code(word(c, i)) for i, c in enumerate(s["challenges"][:5])]
    csid = secrets.token_hex(4)
    g = {"salt": f"{slug}-{secrets.token_hex(8)}", "iterations": 200000, "codes": codes,
         "master": code("COACH-PREVIEW"), "storage_key": f"{slug}-keys-v3-{secrets.token_hex(3)}",
         "code_set_id": csid, "delivery": {"id": did, "date": date}}
    json.dump(g, open(out, "w", encoding="utf-8"), indent=2)
    json.dump([base64.b64encode(os.urandom(32)).decode() for _ in range(5)], open(kf, "w"))   # fresh level keys every code set
    dl.append({"id": did, "date": date, "code_set_id": csid, "issued_at": now(), "status": "current", "note": a.note})
    json.dump(rec, open(df, "w", encoding="utf-8"), indent=2)
    print(f"wrote {out}, {kf} and {df} (delivery {did}, {date}, code set {csid})\n"
          + "\n".join(f"  after {LABELS[k]}: {c}  ({OPENS[k]})" for k, c in enumerate(codes)) + f"\n  master: {g['master']}")
    if new and a.out:
        cmd = [sys.executable, os.path.join(HERE, "pack.py"), "--spec", a.spec, "--out", a.out] + (["--zips", a.zips] if a.zips else [])
        print("rebuilding both packs: " + " ".join(cmd)); subprocess.run(cmd, check=True)
    if new:
        print("Next: run check_build.py and test_unlock.js (pass spec/deliveries.json so the retired codes are proven locked), then hand over the new packs.")

if __name__ == "__main__":
    main()
