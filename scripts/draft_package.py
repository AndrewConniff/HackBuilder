r"""Drafts of the lab package, built while the Azure deployment is still being fixed.

    python scripts\draft_package.py start <slug>          scaffold the pages and build every draft part once
    python scripts\draft_package.py refresh <slug>        rebuild only the parts whose inputs changed
    python scripts\draft_package.py status <slug>         each part: current, outdated or failed; leaks in drafts
    python scripts\draft_package.py mark <slug> <part>    record that an authored part was rewritten for the new inputs
    python scripts\draft_package.py promote <slug>        after approval: move the pages and build the final package

Drafts live in generated-scenarios\<slug>\packages-draft. They are never validated, never uploaded and never count as
proof that anything works. `promote` needs the recorded scenario approval, refuses outdated or leaking drafts, and then
runs the normal package build and its validators. Nothing here deploys, signs in or publishes.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import fast_build
import hack_spec
import package_skillable as packager
import seed_data
import skillable_delivery as delivery
from hack_workflow import check_approval

ROOT = Path(__file__).resolve().parents[1]
DRAFT = "packages-draft"
MANIFEST = "draft-manifest.json"
SCHEMA = 1
TEMPLATES = ROOT / "reusable templates"
# Authored parts are written by an agent. The script scaffolds them and flags them; it never rewrites authored text.
AUTHORED = {"learner-pages": "hack", "coach-guide": "coach-guide"}
ASSET_GROUPS = ("template", "scripts", "data", "app", "spec", "readme")
SKIP = {"bin", "obj", "node_modules", "app_data", ".local", ".private", ".azure", "__pycache__", "testresults"}
APP_INPUTS = ("src", "client", "Dockerfile", "NuGet.Config", "package.json", "package-lock.json",
              "scripts/build-client.mjs", ".dockerignore")
INPUTS = {
    "template": ("infra", "azure.yaml"),
    "scripts": ("@deploy",),
    "data": ("data", seed_data.EXPECTED_FILE),
    "app": APP_INPUTS,
    "spec": ("hack-spec.json",),
    "readme": ("hack-spec.json",),
    "learner-pages": ("hack-spec.json", "build-sheet.json"),
    "coach-guide": ("hack-spec.json", "build-sheet.json", "data", "infra", "src"),
}


def scenario_folder(slug: str) -> Path:
    path = ROOT / "generated-scenarios" / slug
    if not path.is_dir():
        raise ValueError(f"No scenario workspace named {slug}.")
    return path


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def expand(scenario: Path, entry: str) -> dict[str, Path]:
    """Files behind one input entry. `@deploy` means the shared deploy scripts and the Skillable deploy template."""
    if entry == "@deploy":
        files = {f"@deploy/{path.name}": path for path in sorted((TEMPLATES / "azure-foundation" / "deploy").glob("*.py"))}
        return {**files, "@deploy/Deploy.ps1": delivery.DEPLOY_SCRIPT}
    target = scenario / entry
    if target.is_file():
        return {entry: target}
    found = {}
    for path in sorted(target.rglob("*")) if target.is_dir() else []:
        relative = path.relative_to(scenario)
        if path.is_file() and not any(part.lower() in SKIP for part in relative.parts):
            found[relative.as_posix()] = path
    return found


def hash_inputs(scenario: Path, entries: tuple[str, ...]) -> dict[str, str]:
    files: dict[str, Path] = {}
    for entry in entries:
        files.update(expand(scenario, entry))
    return {name: sha(path) for name, path in sorted(files.items())}


def part_names() -> list[str]:
    names = list(AUTHORED)
    for audience in delivery.AUDIENCES:
        names += [f"{audience}-{group}" for group in ASSET_GROUPS]
    return names + ["repository"]


def inputs_for(name: str) -> tuple[str, ...]:
    if name in INPUTS:
        return INPUTS[name]
    return INPUTS[name.split("-", 1)[1]]


def load_manifest(draft: Path) -> dict:
    path = draft / MANIFEST
    if not path.is_file():
        raise ValueError("No drafts yet; run draft_package.py start first.")
    return json.loads(path.read_text(encoding="utf-8"))


def save_manifest(draft: Path, manifest: dict) -> None:
    manifest["updatedUtc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    (draft / MANIFEST).write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def remove_old(draft: Path, files: list[str]) -> None:
    for name in files:
        (draft / name).unlink(missing_ok=True)


def build_asset(scenario: Path, draft: Path, spec: dict, audience: str, group: str, export) -> list[str]:
    folder = delivery.AUDIENCES[audience][0]
    template = packager.template_for(scenario, export, spec, audience) if group == "template" else None
    parts = packager.audience_parts(scenario, audience, spec, template)
    packager.write_files(draft / folder, parts[group])
    (draft / folder / "deployment-manifest.json").write_text(packager.manifest_text(audience, parts), encoding="utf-8")
    return sorted(f"{folder}/{name}" for name in parts[group])


def repository_files(draft: Path, spec: dict, manifest: dict) -> dict[str, str]:
    """Everything for the GitHub upload except the audience assets and pages, which are listed but not copied."""
    listed = []
    for audience, (assets, instructions, source) in delivery.AUDIENCES.items():
        for folder, label in ((assets, assets), (source, instructions)):
            base = draft / folder
            listed += [f"{label}/{path.relative_to(base).as_posix()}" for path in sorted(base.rglob("*")) if path.is_file()]
    states = "\n".join(f"- {part['name']}: {part['state']}" for part in manifest["parts"] if part["name"] != "repository")
    licence = draft.parent / "src" / "FbcHackApp.Web" / "wwwroot" / "images" / "scenario" / "LICENSE-fluentui-emoji.txt"
    photos_file = TEMPLATES.parent / ".github" / "skills" / "industry-solution-library" / "data" / "photos.json"
    if photos_file.is_file():
        photos = json.loads(photos_file.read_text(encoding="utf-8"))
        notice = (f"The pictures in the app are {photos['source']} (photo index {photos['version']}), approved by "
                  f"{photos.get('approvedBy') or 'nobody yet'}. They show no real people, companies or brands. "
                  "Confirm with CELA that AI-generated pictures may be published before the repository is uploaded.")
    else:
        notice = licence.read_text(encoding="utf-8") if licence.is_file() else "No third-party artwork in this draft."
    return {
        "README.md": f"# {spec['title']}\n\n{spec.get('summary', '')}\n\n"
                     "- Learners: `Challenger Instructions` and `Challenger Assets`\n"
                     "- Coaches: `Coach Instructions` and `Coach Assets` (answers; keep away from learners)\n\n"
                     + packager.picture_declaration(draft.parent) + "\nDRAFT: not validated and not ready to upload.\n",
        "RELEASE-NOTES.md": f"# Release notes (draft)\n\nBuilt {datetime.now(timezone.utc).date()} from the canary build.\n\n"
                            f"## Draft parts\n\n{states}\n\nLive results are added after the deployment is confirmed.\n",
        "LICENSE-NOTES.md": "# Licence notes\n\nAll data is synthetic. Pictures come from the industry solution library:\n\n"
                            f"{notice}\n",
        "upload-list.txt": "\n".join(["README.md", *listed]) + "\n",
    }


def build_repository(scenario: Path, draft: Path, spec: dict, manifest: dict) -> list[str]:
    files = repository_files(draft, spec, manifest)
    for name, text in files.items():
        (draft / "repository" / name).parent.mkdir(parents=True, exist_ok=True)
        (draft / "repository" / name).write_text(text, encoding="utf-8")
    return sorted(f"repository/{name}" for name in files)


def record(manifest: dict, name: str, **values) -> dict:
    found = next((part for part in manifest["parts"] if part["name"] == name), None)
    if found is None:
        found = {"name": name}
        manifest["parts"].append(found)
    found.update(values)
    return found


def build_part(scenario: Path, draft: Path, manifest: dict, spec: dict, name: str, export) -> str:
    """Rebuild one asset or repository part. Returns an error text, or an empty string."""
    previous = next((part.get("files", []) for part in manifest["parts"] if part["name"] == name), [])
    try:
        if name == "repository":
            files = build_repository(scenario, draft, spec, manifest)
            record(manifest, name, files=files, inputs={}, state="current", error="")
        else:
            audience, group = name.split("-", 1)
            remove_old(draft, previous)
            files = build_asset(scenario, draft, spec, audience, group, export)
            record(manifest, name, files=files, inputs=hash_inputs(scenario, inputs_for(name)), state="current", error="")
        return ""
    except (OSError, ValueError, KeyError, TypeError) as error:
        record(manifest, name, state="failed", error=str(error)[:300])
        return str(error)


def prefill_pages(scenario: Path, draft: Path, written: list[str]) -> None:
    """Fill the placeholders the build sheet already answers. The story lane completes the rest."""
    sheet = json.loads((scenario / "build-sheet.json").read_text(encoding="utf-8"))
    story, outline = sheet["story"], sheet["challenges"]
    for name in written:
        page = next((index for index, file in enumerate(delivery.EXPECTED_CHALLENGE_FILES) if name.endswith(file)), None)
        path = draft / name
        if page is None or not name.startswith("hack/") or page >= len(outline):
            continue
        goal = outline[page]["goal"]
        values = {
            "<ONE_SENTENCE_DESCRIPTION>": goal,
            "<ONE_SENTENCE_OBSERVABLE_GOAL>": goal,
            "<OBSERVABLE_OUTCOME>": f"you will have done this: {goal[0].lower()}{goal[1:].rstrip('.')}",
            "<USE_THE_UNCHANGED_SCENARIO_TEXT>": f"{story['question']} {story['idea']} A person checks the answer and decides.",
            "<UP_TO_TWO_SENTENCES_EXPLAINING_THE_BUSINESS_VALUE>": f"What good looks like: {story['measure']}.",
        }
        text = path.read_text(encoding="utf-8")
        for token, value in values.items():
            text = text.replace(token, value)
        path.write_text(text, encoding="utf-8")


def scaffold_pages(scenario: Path, draft: Path, manifest: dict) -> str:
    """Write the page scaffolds. A failure (for example no Skillable industry yet) fails only the story lane."""
    try:
        written = fast_build.pages(scenario, draft)
    except (OSError, ValueError, KeyError) as error:
        for name in AUTHORED:
            record(manifest, name, files=[], inputs={}, authored=True, state="failed", error=str(error)[:300])
        return str(error)
    prefill_pages(scenario, draft, written)
    for name, folder in AUTHORED.items():
        files = sorted(f"{folder}/{path.relative_to(draft / folder).as_posix()}"
                       for path in (draft / folder).rglob("*") if path.is_file())
        known = next((part for part in manifest["parts"] if part["name"] == name), None)
        if known and known.get("state") != "failed":
            record(manifest, name, files=files)
        else:
            record(manifest, name, files=files, inputs=hash_inputs(scenario, inputs_for(name)), authored=True,
                   state="current", error="")
    if written:
        print(f"Scaffolded {len(written)} page files; the story lane fills them.")
    return ""


def fresh_states(scenario: Path, manifest: dict) -> None:
    for part in manifest["parts"]:
        if part["name"] == "repository" or part.get("state") == "failed":
            continue
        current = hash_inputs(scenario, inputs_for(part["name"]))
        part["state"] = "current" if current == part.get("inputs") else "outdated"


def sync(scenario: Path, draft: Path, manifest: dict, *, everything: bool) -> tuple[list[str], list[str]]:
    spec = hack_spec.load(scenario)
    export = packager.export_module()
    fresh_states(scenario, manifest)
    rebuilt, authored = [], []
    for name in part_names():
        if name == "repository":
            continue
        part = next((item for item in manifest["parts"] if item["name"] == name), None)
        if name in AUTHORED:
            if part and part["state"] == "outdated":
                authored.append(name)
            elif part and part["state"] == "failed":
                authored.append(f"{name} (failed: {part['error'][:120]})")
            continue
        if everything or part is None or part["state"] in ("outdated", "failed"):
            error = build_part(scenario, draft, manifest, spec, name, export)
            (rebuilt if not error else authored).append(name if not error else f"{name} (failed: {error[:120]})")
    build_part(scenario, draft, manifest, spec, "repository", export)
    manifest["canary"] = hashlib.sha256(json.dumps(
        hash_inputs(scenario, ("infra", "data", "src", "client")), sort_keys=True).encode()).hexdigest()
    return rebuilt, authored


def leaks(scenario: Path, draft: Path) -> list[str]:
    folders = [draft / delivery.AUDIENCES["challenger"][2], draft / delivery.AUDIENCES["challenger"][0]]
    return hack_spec.leak_problems(scenario, folders)


def start(scenario: Path) -> dict:
    draft = scenario / DRAFT
    if (draft / MANIFEST).is_file():
        raise ValueError("Drafts already exist; use refresh.")
    for required in ("hack-spec.json", "build-sheet.json"):
        if not (scenario / required).is_file():
            raise ValueError(f"{required} is missing; the drafts start from the build sheet and the scenario file.")
    draft.mkdir(exist_ok=True)
    manifest = {"schemaVersion": SCHEMA, "status": "draft", "validated": False, "canary": "", "parts": []}
    scaffold_pages(scenario, draft, manifest)
    sync(scenario, draft, manifest, everything=True)
    save_manifest(draft, manifest)
    return manifest


def refresh(scenario: Path) -> tuple[list[str], list[str]]:
    draft = scenario / DRAFT
    manifest = load_manifest(draft)
    scaffold_pages(scenario, draft, manifest)
    rebuilt, authored = sync(scenario, draft, manifest, everything=False)
    save_manifest(draft, manifest)
    return rebuilt, authored


def mark(scenario: Path, name: str) -> None:
    draft = scenario / DRAFT
    manifest = load_manifest(draft)
    if name not in AUTHORED:
        raise ValueError(f"Only authored parts are marked by hand: {', '.join(AUTHORED)}.")
    record(manifest, name, inputs=hash_inputs(scenario, inputs_for(name)), state="current")
    save_manifest(draft, manifest)


def status(scenario: Path) -> dict:
    draft = scenario / DRAFT
    manifest = load_manifest(draft)
    fresh_states(scenario, manifest)
    save_manifest(draft, manifest)
    problems = leaks(scenario, draft)
    return {"status": manifest["status"], "validated": False, "parts": {part["name"]: part["state"]
                                                                        for part in manifest["parts"]},
            "failed": {part["name"]: part["error"] for part in manifest["parts"] if part["state"] == "failed"},
            "leaks": problems}


def promote(scenario: Path) -> Path:
    check_approval(scenario)
    report = status(scenario)
    stale = [name for name, state in report["parts"].items() if state not in ("current",)]
    if stale or report["leaks"]:
        raise ValueError("Drafts are not ready: " + "; ".join(
            [f"{name} is {report['parts'][name]}" for name in stale] + report["leaks"][:3]))
    draft, packages = scenario / DRAFT, scenario / "packages"
    for folder in AUTHORED.values():
        if (packages / folder).exists():
            raise FileExistsError(f"packages\\{folder} already exists; drafts never replace authored pages.")
    for folder in AUTHORED.values():
        target = packages / folder
        target.parent.mkdir(parents=True, exist_ok=True)
        (draft / folder).rename(target)
    return fast_build.package(scenario)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=("start", "refresh", "status", "mark", "promote"))
    parser.add_argument("slug")
    parser.add_argument("part", nargs="?")
    args = parser.parse_args()
    try:
        scenario = scenario_folder(args.slug)
        if args.action == "start":
            manifest = start(scenario)
            print("Drafts built (not validated): " + ", ".join(f"{part['name']}={part['state']}"
                                                              for part in manifest["parts"]))
        elif args.action == "refresh":
            rebuilt, authored = refresh(scenario)
            print("Rebuilt: " + (", ".join(rebuilt) or "nothing, every part is current"))
            if authored:
                print("Needs rewriting or repair: " + ", ".join(authored))
        elif args.action == "status":
            print(json.dumps(status(scenario), indent=2))
        elif args.action == "mark":
            if not args.part:
                raise ValueError("Use: mark <slug> <part>.")
            mark(scenario, args.part)
            print(f"{args.part} recorded as current.")
        else:
            print(f"Validated Skillable repository: {promote(scenario)}")
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"Draft package stopped: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
