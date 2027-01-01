"""Assemble and validate the public Skillable repository without publishing it."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import tempfile
import time
from pathlib import Path, PurePosixPath
from typing import BinaryIO

import hack_spec
import regions
import resource_policy

DELIVERY_FOLDER = "Skillable Repository"
VALIDATION_RECORD = "validation-record.json"
TEMPLATE_NAME = "azuredeploy.json"
TEMPLATE_SCHEMA = "https://schema.management.azure.com/schemas/2019-04-01/deploymentTemplate.json#"
DEPLOY_SCRIPT = (
    Path(__file__).resolve().parents[1] / ".github" / "skills" / "skillable-lod-authoring"
    / "assets" / "deploy-skillable.template.ps1"
)
AUDIENCES = {
    "challenger": ("Challenger Assets", "Challenger Instructions", "hack"),
    "coach": ("Coach Assets", "Coach Instructions", "coach-guide"),
}
INSTRUCTION_ROOT_FILES = {
    "README.md", "index.md", "_config.yml", "_build.yml", "resources.md", "Allfiles/README.md",
}
COACH_GUIDE_FILES = {"solution-overview.md", "deployment-guide.md"}
EXPECTED_CHALLENGE_FILES = (
    "00-secure-foundation.md",
    "01-build-the-agent.md",
    "02-ground-it.md",
    "03-bonus-tools-and-hardening.md",
)
ASSET_FILES = {TEMPLATE_NAME, "Deploy.ps1", "Initialize.ps1", "README.md", "deployment-manifest.json"}
FORBIDDEN_PARTS = {
    ".git", ".azure", ".venv", "node_modules", "__pycache__", "bin", "obj", "secrets", "evidence",
}
FORBIDDEN_FILES = {
    "local.settings.json", "appsettings.development.json", "credentials.json", "secrets.json",
    "workflow-state.json", "scenario-validation.json", "installation-receipt.json",
}
FORBIDDEN_SUFFIXES = {".bicep", ".bicepparam", ".tf", ".tfvars", ".pem", ".key", ".pfx", ".p12"}
SECRET_PATTERN = re.compile(
    r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|"
    r"(?:AccountKey|SharedAccessSignature|client_secret|api[_-]?key|password)\s*[\"']?\s*[:=]\s*[\"']?"
    r"(?!\s|[\"']|\$\{|<|@|null\b|false\b|true\b)[A-Za-z0-9+/=_-]{16,}",
    re.IGNORECASE,
)


def read_object(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(value, dict):
        raise ValueError(f"{path.name} must contain a JSON object.")
    return value


def safe_relative(name: str) -> bool:
    path = PurePosixPath(name)
    return (
        bool(name) and "\\" not in name and ":" not in name and not path.is_absolute()
        and path.as_posix() == name
        and not any(part in {"..", "."} or part.startswith(".") or part.lower() in FORBIDDEN_PARTS
                    for part in path.parts)
        and path.name.lower() not in FORBIDDEN_FILES
        and path.suffix.lower() not in FORBIDDEN_SUFFIXES
    )


def regular_files(root: Path) -> dict[str, Path]:
    if not root.is_dir() or root.is_symlink():
        raise ValueError(f"Missing regular package directory: {root}")
    files = {}
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root).as_posix()
        if path.is_symlink() or path.resolve() != root.resolve() / path.relative_to(root):
            raise ValueError(f"Linked delivery content is not allowed: {relative}")
        if not safe_relative(relative):
            raise ValueError(f"Unsafe or non-deliverable content: {relative}")
        if path.is_file():
            if not path.stat().st_size:
                raise ValueError(f"Empty delivery file: {relative}")
            files[relative] = path
    return files


def checksum(stream: BinaryIO) -> str:
    digest = hashlib.sha256()
    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
        digest.update(chunk)
    return digest.hexdigest()


def repository_fingerprint(repository: Path) -> str:
    digest = hashlib.sha256()
    for name, path in regular_files(repository).items():
        if name == VALIDATION_RECORD:
            continue
        digest.update(name.encode("utf-8") + b"\0")
        with path.open("rb") as stream:
            digest.update(bytes.fromhex(checksum(stream)))
    return digest.hexdigest()


def same_files(actual: dict[str, Path], expected: dict[str, Path], label: str) -> None:
    if actual.keys() != expected.keys():
        raise ValueError(f"{label} must contain exactly the current instruction source files.")
    for name in expected:
        with actual[name].open("rb") as destination, expected[name].open("rb") as source:
            if checksum(destination) != checksum(source):
                raise ValueError(f"{label} is stale or differs from its source: {name}")


COACH_SECTIONS = ("Build this", "Sample prompts", "Agent instructions", "Done when", "Fast track")
PLACEHOLDER = re.compile(r"<[A-Z][A-Z0-9_]*>")


def section_bodies(text: str) -> dict[str, str]:
    parts = re.split(r"^## +(.+?)[ \t]*$", text, flags=re.MULTILINE)
    return {title: body.strip() for title, body in zip(parts[1::2], parts[2::2])}


def check_coach_page(name: str, learner: str, coach: str) -> None:
    """A coach challenge page is a fast track through the learner challenge, never a copy of it."""
    problems = []
    bodies = section_bodies(coach)
    found = [title for title in bodies if title in COACH_SECTIONS]
    if found != list(COACH_SECTIONS) or not all(bodies[title] for title in found):
        problems.append(f"needs these filled sections in order: {', '.join(COACH_SECTIONS)}")
    else:
        if not re.search(r"^- \[[ xX]\] \S", bodies["Done when"], re.MULTILINE):
            problems.append("Done when needs a checklist of what must be complete")
        if not name.startswith("00-") and "```" not in bodies["Agent instructions"]:
            problems.append("Agent instructions needs the instructions in a code block")
        if not re.search(r"^1\. \S", bodies["Fast track"], re.MULTILINE):
            problems.append("Fast track needs numbered steps")
    title = re.search(r"^# .*?— *(.+?)[ \t]*$", learner, re.MULTILINE)
    if title and not re.search(rf"^# .*— *{re.escape(title[1])}[ \t]*$", coach, re.MULTILINE):
        problems.append(f"H1 must end with the challenge title '{title[1]}'")
    if PLACEHOLDER.search(coach):
        problems.append("has unfilled template placeholders")
    if problems:
        raise ValueError(f"Coach fast-track page {name}: {'; '.join(problems)}.")


def instruction_sources(packages: Path) -> dict[str, dict[str, Path]]:
    sources = {}
    industries = set()
    for audience, (_, _, folder) in AUDIENCES.items():
        files = regular_files(packages / folder)
        instruction_industries = {
            PurePosixPath(name).parts[1] for name in files
            if name.startswith("Instructions/") and len(PurePosixPath(name).parts) >= 3
        }
        if len(instruction_industries) != 1:
            raise ValueError(f"The {audience} instructions must contain exactly one industry folder.")
        industry = instruction_industries.pop()
        industries.add(industry)
        prefix = f"Instructions/{industry}/"
        required = INSTRUCTION_ROOT_FILES | {prefix + name for name in EXPECTED_CHALLENGE_FILES}
        if audience == "coach":
            required |= COACH_GUIDE_FILES | {prefix + "99-finale.md"}
        elif any(PurePosixPath(name).name.lower() in COACH_GUIDE_FILES | {"99-finale.md"} for name in files):
            raise ValueError("Challenger instructions must not contain coach guides or Finale notes.")
        missing = required - files.keys()
        if missing:
            raise ValueError(f"Missing {audience} instruction files: {', '.join(sorted(missing))}")
        sources[audience] = files
    if len(industries) != 1:
        raise ValueError("Challenger and coach instructions must use the same industry folder.")
    for name, path in sources["challenger"].items():
        if name == "resources.md" or name.startswith(("Instructions/", "Allfiles/")):
            coach_path = sources["coach"].get(name)
            if coach_path is None:
                raise ValueError(f"Coach instructions must include the challenger file: {name}")
            if PurePosixPath(name).name in EXPECTED_CHALLENGE_FILES:
                check_coach_page(PurePosixPath(name).name, path.read_text(encoding="utf-8-sig"),
                                 coach_path.read_text(encoding="utf-8-sig"))
                continue
            with path.open("rb") as challenger, coach_path.open("rb") as coach:
                if checksum(challenger) != checksum(coach):
                    raise ValueError(f"Coach instructions must match the challenger file byte for byte: {name}")
    return sources


def check_template_structure(template: dict) -> None:
    if template.get("$schema") != TEMPLATE_SCHEMA:
        raise ValueError("Skillable requires a resource-group ARM template, not subscription-scope deployment.")
    if not isinstance(template.get("resources"), (list, dict)):
        raise ValueError("ARM resources must be an array or symbolic-name object.")

    def inspect(value: object) -> None:
        if isinstance(value, dict):
            if any(key.lower() in {"templatelink", "parameterslink"} for key in value):
                raise ValueError("External templateLink/parametersLink is forbidden; embed templates inline.")
            if str(value.get("type", "")).lower() == "microsoft.resources/deployments":
                if any(key in value for key in ("scope", "subscriptionId", "resourceGroup")):
                    raise ValueError("Nested deployments must stay inside the Skillable resource group.")
                properties = value.get("properties")
                if isinstance(properties, dict) and any(
                    key.lower() in {"templatelink", "parameterslink"} for key in properties
                ):
                    raise ValueError("External templateLink/parametersLink is forbidden; embed templates inline.")
                if not isinstance(properties, dict) or not isinstance(properties.get("template"), dict):
                    raise ValueError("Every nested deployment must contain an inline template.")
                check_template_structure(properties["template"])
            for child in value.values():
                inspect(child)
        elif isinstance(value, list):
            for child in value:
                inspect(child)

    inspect(template)


def validate_template(template: dict) -> None:
    check_template_structure(template)
    # The policy check walks nested deployments itself, with the root's parameters and region guard.
    resource_policy.validate_template(template)


def render_deploy_script(template: dict) -> str:
    """The shared wrapper with this template's unsupported regions listed, including its hack-wide guard."""
    blocked = set(regions.blocked(template))
    guard = template.get("variables", {}).get("blockedRegions")
    if guard is not None:
        blocked.update(resource_policy.values(guard, template)[0])
    listed = ", ".join(f"'{region}'" for region in sorted(blocked))
    return DEPLOY_SCRIPT.read_text(encoding="utf-8-sig").replace(
        "$blockedRegions = @()", f"$blockedRegions = @({listed})", 1,
    )


def is_shared_wrapper(script: Path) -> bool:
    """True when only the blocked-region list differs from the shared wrapper."""
    blank = re.sub(r"^\$blockedRegions = @\([^)\r\n]*\)", "$blockedRegions = @()",
                   script.read_text(encoding="utf-8-sig"), flags=re.MULTILINE)
    return blank == DEPLOY_SCRIPT.read_text(encoding="utf-8-sig")


def validate_assets(root: Path, audience: str) -> None:
    files = regular_files(root)
    missing = ASSET_FILES - files.keys()
    if missing:
        raise ValueError(f"Missing {audience} assets: {', '.join(sorted(missing))}")
    if files[TEMPLATE_NAME].stat().st_size > 4 * 1024 * 1024:
        raise ValueError(f"The {audience} ARM template exceeds the 4 MiB template limit.")
    template = read_object(files[TEMPLATE_NAME])
    validate_template(template)
    if files["Deploy.ps1"].read_text(encoding="utf-8-sig") != render_deploy_script(template):
        raise ValueError(
            f"The {audience} Deploy.ps1 must be the shared mandatory-target wrapper with its blocked regions."
        )
    parameters = template.get("parameters", {})
    if not isinstance(parameters, dict) or any(not isinstance(value, dict) for value in parameters.values()):
        raise ValueError("ARM parameters must be an object containing parameter definitions.")
    if str(parameters.get("region", {}).get("type", "")).lower() != "string":
        raise ValueError(f"The {audience} template needs a string 'region' parameter for the deployment region.")
    for name, definition in parameters.items():
        if str(definition.get("type", "")).lower() in {"securestring", "secureobject"}:
            if definition.get("defaultValue") not in (None, "", {}):
                raise ValueError(f"Do not package a secure parameter default: {name}")
    manifest = read_object(files["deployment-manifest.json"])
    declared = manifest.get("requiredFiles")
    if manifest.get("schemaVersion") != 1 or manifest.get("audience") != audience:
        raise ValueError(f"The {audience} deployment manifest must declare its audience and schemaVersion 1.")
    if (not isinstance(declared, list) or any(not isinstance(name, str) or not safe_relative(name) for name in declared)
            or len(declared) != len(set(declared))):
        raise ValueError(f"The {audience} requiredFiles must contain unique safe relative paths.")
    if set(declared) | {"deployment-manifest.json"} != files.keys():
        raise ValueError(f"The {audience} manifest must list every required asset and no missing files.")
    if not (ASSET_FILES - {"deployment-manifest.json"}).issubset(declared):
        raise ValueError(f"The {audience} manifest must include the deployment scripts, template and README.")
    supplied_parameters = set()
    for name, path in files.items():
        if path.suffix.lower() in {".ps1", ".json", ".md", ".txt", ".yaml", ".yml"}:
            if SECRET_PATTERN.search(path.read_text(encoding="utf-8-sig")):
                raise ValueError(f"Potential credential in {audience} asset: {name}")
        if name == TEMPLATE_NAME or path.suffix.lower() != ".json":
            continue
        document = json.loads(path.read_text(encoding="utf-8-sig"))
        if isinstance(document, dict) and (
            "deploymenttemplate.json" in str(document.get("$schema", "")).lower()
            or ("resources" in document and "contentVersion" in document)
        ):
            raise ValueError(f"Only one ARM template may be delivered per audience; found {name}.")
        if name == "azuredeploy.parameters.json":
            values = document.get("parameters") if isinstance(document, dict) else None
            if not isinstance(values, dict):
                raise ValueError("ARM parameter files must contain a parameters object.")
            for parameter, value in values.items():
                if parameter not in parameters or not isinstance(value, dict) or set(value) != {"value"}:
                    raise ValueError(f"Invalid parameter file entry: {parameter}")
                if str(parameters[parameter].get("type", "")).lower() in {"securestring", "secureobject"}:
                    raise ValueError(f"Do not package a secure parameter value: {parameter}")
            supplied_parameters = set(values)
    missing_parameters = {
        name for name, definition in parameters.items()
        if "defaultValue" not in definition and name not in supplied_parameters | {"region"}
    }
    if missing_parameters:
        raise ValueError(
            f"The {audience} template has required parameters not supplied by its deployment assets: "
            f"{', '.join(sorted(missing_parameters))}"
        )


def _validate_repository_content(repository: Path, sources: dict[str, dict[str, Path]]) -> Path:
    if not (repository / "README.md").is_file():
        raise ValueError("The Skillable repository requires a root README.md.")
    for name, path in regular_files(repository).items():
        if path.suffix.lower() in {".ps1", ".json", ".md", ".txt", ".yaml", ".yml"}:
            if SECRET_PATTERN.search(path.read_text(encoding="utf-8-sig")):
                raise ValueError(f"Potential credential in public repository file: {name}")
    for audience, (_, instruction_folder, _) in AUDIENCES.items():
        same_files(regular_files(repository / instruction_folder), sources[audience], instruction_folder)
    return repository


def check_challenge_data(packages: Path) -> None:
    """Later data is useless unless its learner challenge page says to load it."""
    folder = packages / DELIVERY_FOLDER / "Challenger Assets" / "data"
    for later in sorted(folder.glob("challenge-*")) if folder.is_dir() else []:
        number = int(later.name.rsplit("-", 1)[1])
        if number >= len(EXPECTED_CHALLENGE_FILES):
            raise ValueError(f"{later.name}: data can only arrive in challenges 1 to 3.")
        page = EXPECTED_CHALLENGE_FILES[number]
        pages = list((packages / "hack" / "Instructions").glob(f"*/{page}"))
        if not pages or later.name not in pages[0].read_text(encoding="utf-8-sig"):
            raise ValueError(f"The learner page {page} must tell teams to run data\\{later.name}\\Upload-Data.ps1.")


def check_learner_leaks(packages: Path) -> None:
    """With a hack spec, learner material must not contain coach prompts, held-back records or agent instructions."""
    scenario = packages.parent
    if not (scenario / hack_spec.SPEC_FILE).is_file():
        return
    folders = [packages / "hack", packages / "participant", packages / DELIVERY_FOLDER / "Challenger Assets"]
    problems = hack_spec.leak_problems(scenario, folders)
    if problems:
        raise ValueError(f"Learner material reveals coach answers: {'; '.join(problems[:5])}")


def validate_delivery(packages: Path) -> Path:
    repository = packages / DELIVERY_FOLDER
    sources = instruction_sources(packages)
    check_learner_leaks(packages)
    check_challenge_data(packages)
    for audience, (asset_folder, _, _) in AUDIENCES.items():
        validate_assets(repository / asset_folder, audience)
    return _validate_repository_content(repository, sources)


def build_delivery(packages: Path) -> Path:
    repository = packages / DELIVERY_FOLDER
    if not repository.is_dir() or repository.is_symlink():
        raise ValueError(f"Author the Skillable repository assets first: {repository}")
    sources = instruction_sources(packages)
    check_learner_leaks(packages)
    check_challenge_data(packages)
    for audience, (asset_folder, _, _) in AUDIENCES.items():
        folder = repository / asset_folder
        script = folder / "Deploy.ps1"
        if (folder / TEMPLATE_NAME).is_file() and script.is_file() and is_shared_wrapper(script):
            regular_files(folder)
            script.write_text(render_deploy_script(read_object(folder / TEMPLATE_NAME)), encoding="utf-8")
        validate_assets(folder, audience)
    for audience, (_, instruction_folder, _) in AUDIENCES.items():
        destination = repository / instruction_folder
        if destination.exists():
            same_files(regular_files(destination), sources[audience], instruction_folder)
            continue
        with tempfile.TemporaryDirectory(prefix="skillable-instructions-", dir=repository) as temporary:
            staged = Path(temporary) / "instructions"
            for name, source in sources[audience].items():
                target = staged.joinpath(*PurePosixPath(name).parts)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
            rename_when_unlocked(staged, destination)
    return _validate_repository_content(repository, sources)


def rename_when_unlocked(source: Path, destination: Path, attempts: int = 10) -> None:
    """Antivirus and OneDrive briefly lock new files on Windows; wait for them rather than fail the package."""
    for attempt in range(attempts):
        try:
            source.rename(destination)
            return
        except PermissionError:
            if attempt == attempts - 1:
                raise
            time.sleep(0.5 * (attempt + 1))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("build", "validate"))
    parser.add_argument("scenario", type=Path)
    args = parser.parse_args()
    try:
        from hack_workflow import check_approval

        scenario = args.scenario.resolve()
        check_approval(scenario)
        action = build_delivery if args.command == "build" else validate_delivery
        repository = action(scenario / "packages")
    except (OSError, ValueError, TypeError) as error:
        parser.exit(1, f"Skillable delivery blocked: {error}\n")
    print(f"Skillable delivery {args.command}: passed; repository: {repository}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
