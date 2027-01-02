r"""Deployment templates for every Foundry agent pattern and combination.

    python scripts\pattern_templates.py build                  write one parameter file per pattern and combination
    python scripts\pattern_templates.py check                  compile, check the resource policy and the files
    python scripts\pattern_templates.py check --mark-ready     also set the index status to "ready" when all passes
    python scripts\pattern_templates.py apply <slug>           set the scenario's switch defaults from build-sheet.json

A pattern's template is the existing base (`reusable templates/azure-foundation/infra`, app or agents) plus the switch
values in `reusable templates/pattern-deployments/<ID>.json`. Nothing is copied. The files hold switches only.
Reads and writes local files and runs the local Bicep compiler. It never signs in to Azure or deploys anything.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / ".github" / "skills" / "foundry-agent-patterns"
INDEX = SKILL / "references" / "deployment-index.json"
FOUNDATION = ROOT / "reusable templates" / "azure-foundation"
SCHEMA = "https://schema.management.azure.com/schemas/2019-04-01/deploymentParameters.json#"
# Templates that must compile and pass the policy: every audience and entry point the switches reach.
EXPORTS = (("reference", "foundation"), ("learner", "foundation"), ("coach", "coach"),
           ("reference", "agents"), ("learner", "agents"), ("coach", "coach-agents"))
# Compiled entry points that a parameter file is checked against, by audience.
TARGETS = {"reference": ("foundation", "agents"), "learner": ("foundation", "agents"),
           "coach": ("coach", "coach-agents")}


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def plans():
    return load_module("fbc_pattern_plan", SKILL / "scripts" / "plan.py")


def load_index() -> dict:
    return json.loads(INDEX.read_text(encoding="utf-8"))


def relative(path: str) -> Path:
    return ROOT / path


def entries(index: dict) -> dict[str, dict]:
    """Every pattern and combination by ID; both need a parameter file."""
    return {**index["patterns"], **index["combinations"]}


def switch_values(ids: list[str], index: dict) -> dict:
    """The switch values for patterns or combinations, from the same plan the agents read."""
    merged = plans().plan(ids, "app", index)
    values: dict = {}
    values.update(merged["settings"])
    access: list[str] = []
    for module in merged["modules"]:
        if module["name"] == "access":
            access = module["switches"]
        elif module["name"] == "state":
            values["includeAgentState"] = True
        elif module["name"] == "event-function":
            values["includeEventFunction"] = True
        elif module["name"] == "github-identity":
            values["includeGithubIdentity"] = True
            if "L4" in merged["patterns"]:
                values["githubMonitoringAccess"] = True
    if access:
        values["patternAccess"] = sorted(set(access))
    return dict(sorted(values.items()))


def parameter_file(values: dict) -> str:
    document = {"$schema": SCHEMA, "contentVersion": "1.0.0.0",
                "parameters": {name: {"value": value} for name, value in values.items()}}
    return json.dumps(document, indent=2) + "\n"


def build(index: dict) -> list[str]:
    written = []
    for identifier, entry in entries(index).items():
        path = relative(entry["parameterFile"])
        path.parent.mkdir(parents=True, exist_ok=True)
        text = parameter_file(switch_values([identifier], index))
        if not path.is_file() or path.read_text(encoding="utf-8") != text:
            with path.open("w", encoding="utf-8", newline="\n") as writer:
                writer.write(text)
            written.append(identifier)
    return written


def apply(scenario: Path, index: dict) -> list[str]:
    """Set the scenario's switch defaults from its saved build sheet, so learner, coach and azd all deploy them."""
    sheet = json.loads((scenario / "build-sheet.json").read_text(encoding="utf-8"))
    values = switch_values(sheet["deployment"]["patterns"], index)
    changed = []
    for name in ("main.bicep", "coach.bicep"):
        path = scenario / "infra" / name
        if not path.is_file():
            raise ValueError(f"infra\\{name} is missing; assemble the starter first.")
        original = path.read_text(encoding="utf-8")
        text = original
        for switch, value in values.items():
            pattern = re.compile(rf"(?m)^(param {switch} [\w\[\]]+ = ).*$")
            if not pattern.search(text):
                raise ValueError(f"infra\\{name} has no parameter {switch}; update the scenario from the template.")
            text = pattern.sub(lambda match: match.group(1) + literal(value), text, count=1)
        if text != original:
            with path.open("w", encoding="utf-8", newline="\n") as writer:
                writer.write(text)
            changed.append(name)
    return changed


def compiler_version() -> str:
    found = shutil.which("bicep") or str(Path.home() / ".azure" / "bin" / ("bicep.exe" if os.name == "nt" else "bicep"))
    result = subprocess.run([found, "--version"], text=True, capture_output=True)
    return result.stdout.strip() or result.stderr.strip()


def compile_all(keep: Path | None = None) -> tuple[dict, list[str]]:
    """Compile every audience and entry point and run the resource policy on each. Returns templates and problems."""
    export = load_module("fbc_export", FOUNDATION / "export.py")
    folder = keep or Path(tempfile.mkdtemp(prefix="fbc-patterns-"))
    folder.mkdir(parents=True, exist_ok=True)
    templates, problems = {}, []
    for audience, phase in EXPORTS:
        output = folder / f"{audience}-{phase}.json"
        output.unlink(missing_ok=True)
        try:
            export.export_template(audience, phase, output, ROOT / "scripts" / "resource_policy.py")
            templates[(audience, phase)] = json.loads(output.read_text(encoding="utf-8"))
        except (subprocess.CalledProcessError, FileNotFoundError, ValueError, OSError) as error:
            problems.append(f"{audience}/{phase} did not compile or failed the resource policy: {str(error)[:200]}")
    return templates, problems


def matches_type(value: object, declared: str) -> bool:
    return {"bool": isinstance(value, bool), "array": isinstance(value, list),
            "string": isinstance(value, str)}.get(declared, True)


def parameter_problems(identifier: str, values: dict, templates: dict) -> tuple[list[str], list[str]]:
    """Problems with a switch set, and the audiences that can take it."""
    problems, audiences = [], []
    for audience, phases in TARGETS.items():
        refused = []
        for phase in phases:
            template = templates.get((audience, phase))
            if template is None:
                continue
            declared = template["parameters"]
            for name, value in values.items():
                if name not in declared:
                    if name != "includeQueue" or phase in ("agents", "coach-agents"):
                        problems.append(f"{identifier}: {name} is not a parameter of {audience}/{phase}.")
                    continue
                if not matches_type(value, declared[name]["type"]):
                    problems.append(f"{identifier}: {name} must be {declared[name]['type']} for {audience}/{phase}.")
                elif "allowedValues" in declared[name] and value not in declared[name]["allowedValues"]:
                    refused.append(name)
        if not refused:
            audiences.append(audience)
    return problems, audiences


def literal(value: object) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, list):
        return "[" + ", ".join(literal(item) for item in value) + "]"
    return "'" + str(value).replace("'", "\\'") + "'"


def compile_parameters(identifier: str, values: dict, base: str, folder: Path) -> str | None:
    """Evaluate the switch values against the real base template with the Bicep compiler."""
    template = relative(base).resolve()
    lines = [f"using '{Path(os.path.relpath(template, folder)).as_posix()}'", "param region = 'westus3'"]
    lines += [f"param {name} = {literal(value)}" for name, value in values.items()]
    source = folder / f"{identifier}-{template.stem}.bicepparam"
    source.write_text("\n".join(lines) + "\n", encoding="utf-8")
    found = shutil.which("bicep") or str(Path.home() / ".azure" / "bin" / ("bicep.exe" if os.name == "nt" else "bicep"))
    result = subprocess.run([found, "build-params", str(source), "--stdout"], text=True, capture_output=True)
    return None if result.returncode == 0 else (result.stderr or result.stdout).strip().splitlines()[0][:200]


def static_problems(index: dict) -> list[str]:
    """Missing templates, parameter files and pages, and parameter files that differ from the index. No compiler."""
    problems: list[str] = []
    for name, module in index["modules"].items():
        if not relative(module["file"]).is_file():
            if module["status"] != "optional":
                problems.append(f"Module {name} names {module['file']}, which does not exist.")
    for identifier, entry in entries(index).items():
        if not relative(entry["parameterFile"]).is_file():
            problems.append(f"{identifier} has no parameter file {entry['parameterFile']}.")
        for key in ("page", "starter"):
            target = entry.get(key)
            if target and not (SKILL / target).exists():
                problems.append(f"{identifier} names {key} {target}, which does not exist.")
    for base, item in index["bases"].items():
        if not relative(item["template"]).is_file():
            problems.append(f"Base {base} names {item['template']}, which does not exist.")
    for identifier, entry in entries(index).items():
        path = relative(entry["parameterFile"])
        if path.is_file():
            actual = {key: value["value"] for key, value in json.loads(path.read_text(encoding="utf-8")).get("parameters", {}).items()}
            if parameter_file(switch_values([identifier], index)) != parameter_file(actual):
                problems.append(f"{identifier}: the parameter file differs from the index; run pattern_templates.py build.")
    return problems


def check(index: dict, *, mark_ready: bool = False, keep: Path | None = None) -> list[str]:
    problems = static_problems(index)
    if problems:
        return problems
    templates, compile_problems = compile_all(keep)
    problems += compile_problems
    audiences: dict[str, list[str]] = {}
    scratch = Path(tempfile.mkdtemp(prefix="fbc-params-"))
    for identifier in entries(index):
        expected = switch_values([identifier], index)
        found, audiences[identifier] = parameter_problems(identifier, expected, templates)
        problems += found
        for base in index["bases"].values():
            error = compile_parameters(identifier, expected, base["template"], scratch)
            if error:
                problems.append(f"{identifier}: the switches do not compile against {base['template']}: {error}")
        if not audiences[identifier]:
            problems.append(f"{identifier}: no audience accepts these switches.")
    if problems or not mark_ready:
        return problems
    policy = load_module("fbc_resource_policy", ROOT / "scripts" / "resource_policy.py")
    evidence = {"compiler": compiler_version(), "policyFingerprint": policy.policy_fingerprint()}
    for module in index["modules"].values():
        if module["status"] in ("to-create", "ready"):
            module["status"] = "ready"
    for identifier, entry in entries(index).items():
        if "needs" not in entry and identifier in index["patterns"]:
            entry["needs"] = entry.get("status", "roles-only")
        entry["status"] = "ready"
        entry["audiences"] = audiences[identifier]
    index["templateEvidence"] = {**evidence, "note": "ready means compiled and allowed by the policy above. "
                                 "proven means a real deployment also passed the page's test."}
    with INDEX.open("w", encoding="utf-8", newline="\n") as writer:
        writer.write(json.dumps(index, indent=1, ensure_ascii=False) + "\n")
    return []


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=("build", "check", "apply"))
    parser.add_argument("slug", nargs="?", help="Scenario folder name, for apply")
    parser.add_argument("--mark-ready", action="store_true")
    parser.add_argument("--keep", type=Path, help="Keep the compiled templates in this folder")
    args = parser.parse_args(argv)
    sys.path.insert(0, str(ROOT / "scripts"))
    index = load_index()
    try:
        if args.action == "build":
            written = build(index)
            print(f"Wrote {len(written)} parameter files." if written else "Parameter files are already current.")
            return 0
        if args.action == "apply":
            if not args.slug:
                raise ValueError("Use: apply <slug>.")
            changed = apply(ROOT / "generated-scenarios" / args.slug, index)
            print(f"Set the pattern switches in {', '.join(changed)}." if changed else "The switches are already set.")
            return 0
        problems = check(index, mark_ready=args.mark_ready, keep=args.keep)
    except (OSError, ValueError, KeyError) as error:
        print(f"pattern_templates: {error}", file=sys.stderr)
        return 1
    for problem in problems:
        print(f"- {problem}", file=sys.stderr)
    if not problems:
        print(f"All {len(entries(index))} patterns and combinations compile and pass the resource policy"
              f"{'; status set to ready' if args.mark_ready else ''}.")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
