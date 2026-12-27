"""Create M365 Skillable pages and a CIE folder from the same learner content spec."""

import json
import shutil
from pathlib import Path


def build(site, content, draft_note):
    root = Path(site)
    cie = root / "CIE"
    cie.mkdir()
    for path in root.glob("*.html"):
        shutil.copy2(path, cie / path.name)
    shutil.copytree(root / "data", cie / "data")

    learner = root / "Challenger Instructions"
    coach = root / "Coach Instructions"
    learner.mkdir()
    coach.mkdir()
    challenger_assets = root / "Challenger Assets"
    coach_assets = root / "Coach Assets"
    challenger_assets.mkdir()
    coach_assets.mkdir()
    shutil.copytree(root / "data", challenger_assets / "data")
    for assets in (challenger_assets, coach_assets):
        (assets / "README.md").write_text(
            (f"> **{draft_note}**\n\n" if draft_note else "") + "# Microsoft 365 prerequisites\n\n"
            "The event organizer must provide a Microsoft 365 tenant, participant accounts, "
            "licenses and access to the selected features. This package does not provision them.\n",
            encoding="utf-8",
        )
    names = []
    for challenge in content["challenges"]:
        n = challenge["n"]
        label = f"Challenge {n + 1}" if n < 3 else f"Bonus challenge {n - 2}"
        filename = f"{n:02d}-{'challenge' if n < 3 else 'bonus'}-{n + 1 if n < 3 else n - 2}.md"
        names.append((filename, label, challenge))
        title = f"{label}: {challenge['title']}"
        front = {
            "title": title,
            "module": content["experience"]["brand"],
            "description": challenge["desc"],
            "duration": f'{challenge.get("minutes", content["experience"].get("challenge_minutes", 40))} minutes',
        }
        lines = ["---", "lab:"]
        lines.extend(f"  {key}: {json.dumps(value, ensure_ascii=False)}" for key, value in front.items())
        lines += ["  level: 100", "  islab: true", "  primarytopics:", "    - Microsoft 365 Copilot", "---", ""]
        if draft_note:
            lines += [f"> **{draft_note}**", ""]
        lines += [f"# {title}", ""]
        if n >= 3:
            lines += ["> This bonus is optional. Challenge 3 completes the main experience.", ""]
        if n == 4 and content.get("bonus", {}).get("bonus2_builds_on_bonus1"):
            lines += ["> Finish Bonus challenge 1 before starting this bonus.", ""]
        lines += [
            "## Scenario", "", challenge.get("recap", content["story"]["scenario"]), "",
            "## Goal", "", challenge["goal"], "", "## Outcomes", "",
        ]
        lines += [f"- {outcome}" for outcome in challenge["outcomes"]]
        if content.get("features"):
            lines += ["", "## Prerequisites", ""]
            lines += [
                f'- {feature["name"]}: {feature["license"]}. {feature["availability"]}'
                for feature in content["features"]
            ]
        lines += ["", "## What your solution must do", ""]
        lines += [f"- **{title}:** {text}" for title, text in challenge.get("requirements", challenge.get("build", []))]
        for skill in content.get("skills", []):
            if skill["challenge"] == n:
                lines += ["", "### Capability to add", "", skill["purpose"],
                          f'Check first: {skill["validation"]}', f'Output: {skill["output"]}']
        lines += ["", "## In plain terms", ""]
        for item in challenge["explain"]:
            lines += [f"**{item['term']}:** {item['what']} {item.get('why', '')}".strip(), ""]
        lines += ["## Done when", ""]
        lines += [f"- [ ] {item}" for item in challenge["doneWhen"]]
        if challenge.get("start") or challenge.get("keep"):
            lines += ["", "## Build on what works", "", f"Starting checkpoint: {challenge.get('start', '')}", "",
                      f"Keep working: {challenge.get('keep', '')}"]
        lines += ["", "## Hints", ""]
        lines += [f"- **{title}:** {text}" for title, text in challenge.get("hints", [])]
        lines += ["", "## Fallback", "", challenge.get("fallback", ""), ""]
        text = "\n".join(lines)
        (learner / filename).write_text(text, encoding="utf-8")
        (coach / filename).write_text(text, encoding="utf-8")
    finale = ([f"> **{draft_note}**", ""] if draft_note else []) + [
        "# Facilitation checklist", "", "This file is public. Do not add credentials or private answers.", "",
    ]
    for _, label, challenge in names:
        finale += [f"## {label}: {challenge['title']}", ""]
        finale += [f"- [ ] {item}" for item in challenge["doneWhen"]]
        finale.append("")
    (coach / "99-finale.md").write_text("\n".join(finale), encoding="utf-8")
