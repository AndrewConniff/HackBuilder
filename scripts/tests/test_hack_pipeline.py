"""The scenario file to packaged hack pipeline; Azure calls are mocked."""

from __future__ import annotations

import csv
import importlib.util
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(Path(__file__).resolve().parent))
DEPLOY = SCRIPTS.parent / "reusable templates" / "azure-foundation" / "deploy"
sys.path.insert(0, str(DEPLOY))

import answer_check
import build_sheet
import build_starter
import coach_fast_track
import deploy_hack
import fast_build
import foundry_setup
import hack_spec
import hack_workflow
import package_skillable
import seed_data
import skillable_delivery as delivery
from test_skillable_delivery import delivery_content

HAS_BICEP = bool(shutil.which("bicep")) or (Path.home() / ".azure" / "bin" / "bicep.exe").is_file()


def scenario_folder(root: Path, data: str | None = None) -> Path:
    scenario = root / "demo-hack"
    (scenario / "input").mkdir(parents=True)
    (scenario / "input" / "brief.md").write_text("Build a support desk hack for the retail team.\n", encoding="utf-8")
    if data:
        (scenario / "input" / "tickets.csv").write_text(data, encoding="utf-8")
    build_starter.build(scenario, "app", False, {"hackType": "fbc"}, resolve_model=False)
    return scenario


class TemporaryScenario(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)


class SeedAndLeakTests(TemporaryScenario):
    def test_imported_data_gets_answers_computed_from_the_rows(self):
        scenario = scenario_folder(self.root, "ticketId,status,owner\nT-1,Open,Ana\nT-2,Closed,Ben\nT-3,Open,Cy\n")
        spec = hack_spec.load(scenario)
        self.assertEqual(("imported", "ticketId"), (spec["data"][0]["source"], spec["data"][0]["key"]))
        results = json.loads((scenario / seed_data.EXPECTED_FILE).read_text(encoding="utf-8"))
        by_type = {test["type"]: result for test, result in zip(spec["tests"], results)}
        self.assertEqual(["2"], by_type["count"]["expect"])
        self.assertEqual("What is the status of ticketId T-3?", by_type["lookup"]["prompt"])
        self.assertTrue(by_type["absent"]["expectAny"])

    def test_missing_data_is_generated_with_edge_cases_held_back_and_never_replaced(self):
        scenario = scenario_folder(self.root)
        path = scenario / "data" / "participant" / "records.json"
        rows = json.loads(path.read_text(encoding="utf-8"))
        held = json.loads((scenario / "data" / "heldback" / "records.json").read_text(encoding="utf-8"))
        self.assertEqual((40, 5), (len(rows), len(held)))
        self.assertEqual((100, 5000, ""), (rows[0]["amount"], rows[1]["amount"], rows[2]["notes"]))
        self.assertEqual(rows[3]["owner"], rows[4]["owner"])
        path.write_text(json.dumps(rows[:10]), encoding="utf-8")
        seed_data.seed(scenario)
        self.assertEqual(10, len(json.loads(path.read_text(encoding="utf-8"))))

    def test_learner_text_cannot_reveal_coach_prompts_or_held_back_records(self):
        scenario = scenario_folder(self.root)
        learner = scenario / "packages" / "hack"
        learner.mkdir(parents=True)
        spec = hack_spec.load(scenario)
        page = learner / "01.md"
        page.write_text("Ask about REC-0041 and then:\n" + spec["tests"][0]["prompt"], encoding="utf-8")
        problems = " ".join(hack_spec.check(scenario))
        self.assertIn("held-back record: REC-0041", problems)
        self.assertIn("coach test prompt", problems)
        spec["learnerPrompts"] = [spec["tests"][0]["prompt"]]
        (scenario / "hack-spec.json").write_text(json.dumps(spec), encoding="utf-8")
        page.write_text(spec["tests"][0]["prompt"], encoding="utf-8")
        self.assertEqual([], hack_spec.check(scenario))

    def test_changing_the_shared_app_needs_a_reason(self):
        scenario = scenario_folder(self.root)
        (scenario / "src" / "FbcHackApp.Web" / "Pages" / "Extra.cshtml").write_text("@page", encoding="utf-8")
        self.assertIn("customAppReason", " ".join(hack_spec.check(scenario)))


class LookupAndPictureTests(TemporaryScenario):
    LIBRARY = SCRIPTS.parent / ".github" / "skills" / "industry-solution-library"

    def start(self, brief: str, industry: str | None = None) -> Path:
        scenario = self.root / "lookup-hack"
        (scenario / "input").mkdir(parents=True)
        (scenario / "input" / "brief.md").write_text(brief, encoding="utf-8")
        request = {"hackType": "fbc", "prompt": brief, **({"industry": industry} if industry else {})}
        build_starter.build(scenario, "app", False, request, resolve_model=False)
        return scenario

    def picture(self, scenario: Path, slot: str) -> bytes:
        return (scenario / "src" / "FbcHackApp.Web" / "wwwroot" / "images" / "scenario" / f"{slot}.webp").read_bytes()

    def test_the_lookup_is_saved_once_and_every_agent_reads_the_same_sheet(self):
        scenario = self.start("A hotel chain loses time with room repairs")
        first = json.loads((scenario / "build-sheet.json").read_text(encoding="utf-8"))
        self.assertEqual("Hospitality & Travel", first["business"]["industry"])
        with patch.object(build_sheet, "lookup", side_effect=AssertionError("looked up again")):
            self.assertEqual(first, build_sheet.ensure(scenario, brief="A hotel chain loses time with room repairs"))
        build_sheet.save(scenario, {**first, "answers": {"1": "yes"}})
        self.assertEqual({"1": "yes"}, build_sheet.ensure(scenario, brief="A hotel chain loses time with room repairs")["answers"])
        changed = build_sheet.ensure(scenario, brief="A city permit office answers questions about permits")
        self.assertNotEqual(first["business"]["industry"], changed["business"]["industry"])
        self.assertEqual({}, changed["answers"])

    def test_pictures_follow_the_industry_and_the_generic_set_is_the_default(self):
        hotel = self.start("A hotel chain loses time with room repairs")
        hero = json.loads((self.LIBRARY / "assets" / "images.json").read_text(encoding="utf-8"))["images"]
        sheet = json.loads((hotel / "build-sheet.json").read_text(encoding="utf-8"))
        signin = (self.LIBRARY / hero[sheet["pictures"]["signin"]]["card"]).read_bytes()
        self.assertEqual(signin, self.picture(hotel, "signin"))
        self.assertIn("hospitality-travel", sheet["pictures"]["signin"])
        shutil.rmtree(hotel)
        plain = self.start("Help staff answer questions from a folder of documents")
        generic = (self.LIBRARY / hero["photo-people-generic-business"]["hero"]).read_bytes()
        self.assertEqual(generic, self.picture(plain, "hero"))
        self.assertTrue(json.loads((plain / "build-sheet.json").read_text(encoding="utf-8"))["business"]["isDefault"])

    def test_ai_generated_pictures_are_declared_in_the_app_and_the_readmes_and_only_while_they_are_used(self):
        scenario = self.start("A hotel chain loses time with room repairs")
        notice = scenario / "src" / "FbcHackApp.Web" / "wwwroot" / "images" / "scenario" / "AI-GENERATED.txt"
        self.assertIn("AI-generated", notice.read_text(encoding="utf-8"))
        layout = (scenario / "src" / "FbcHackApp.Web" / "Pages" / "Shared" / "_Layout.cshtml").read_text(encoding="utf-8")
        self.assertIn("AI-GENERATED.txt", layout)
        self.assertIn("AI-generated", package_skillable.picture_declaration(scenario))
        written = fast_build.pages(scenario, scenario / "packages-draft")
        self.assertIn("AI-generated", (scenario / "packages-draft" / "hack" / "README.md").read_text(encoding="utf-8"))
        self.assertIn("hack/README.md", written)
        notice.unlink()
        self.assertEqual("", package_skillable.picture_declaration(scenario))

    def test_every_page_with_a_heading_needs_a_marked_picture_from_the_library(self):
        scenario = self.start("A city permit office answers questions about permits")
        self.assertEqual([], hack_spec.picture_problems(scenario))
        pages = scenario / "src" / "FbcHackApp.Web" / "Pages"
        (pages / "Extra.cshtml").write_text("@page\n<h1>Extra</h1>", encoding="utf-8")
        self.assertIn("Extra.cshtml has no picture slot", " ".join(hack_spec.picture_problems(scenario)))
        (pages / "Extra.cshtml").write_text(
            '@page\n<h1>Extra</h1><img src="https://example.com/photo.jpg" alt="">', encoding="utf-8")
        self.assertIn("not from the industry library", " ".join(hack_spec.picture_problems(scenario)))
        (pages / "Extra.cshtml").write_text(
            '@page\n<h1>Extra</h1><img data-picture-slot="story" src="~/images/scenario/story.webp" alt="">',
            encoding="utf-8")
        self.assertEqual([], hack_spec.picture_problems(scenario))


class DeployScriptTests(TemporaryScenario):
    def test_answers_are_graded_on_whole_values_and_not_found_wording(self):
        count = {"expect": ["1200"]}
        self.assertEqual([], answer_check.grade(count, "There are 1,200 records."))
        self.assertTrue(answer_check.grade({"expect": ["3"]}, "See REC-0003."))
        absent = {"expectAny": seed_data.NOT_FOUND, "reject": ["Open"]}
        self.assertEqual([], answer_check.grade(absent, "ZZ-000000 was not found."))
        self.assertTrue(answer_check.grade(absent, "Its status is Open."))

    def test_tabular_files_are_converted_for_file_search(self):
        (self.root / "orders.csv").write_text("id,total\n1,5\n", encoding="utf-8")
        (self.root / "notes.md").write_text("# Notes", encoding="utf-8")
        (self.root / "photo.png").write_bytes(b"png")
        files, skipped = foundry_setup.searchable_files(self.root)
        self.assertEqual(["notes.md", "orders.json"], sorted(name for name, _ in files))
        self.assertEqual([{"id": "1", "total": "5"}], json.loads(dict(files)["orders.json"]))
        self.assertEqual(["photo.png"], skipped)

    def test_learner_deploy_publishes_the_app_without_creating_an_agent(self):
        (self.root / "Dockerfile").write_text("FROM scratch", encoding="utf-8")
        (self.root / "azuredeploy.json").write_text("{}", encoding="utf-8")
        (self.root / "hack-spec.json").write_text(json.dumps({"title": "Desk", "agent": {"name": "a"}}),
                                                  encoding="utf-8")
        outputs = {"azure_storage_account_name": "stabc", "azure_container_registry_name": "acrabc",
                   "app_foundry_project_endpoint": "https://x", "azure_container_apps_environment_id": "/env"}
        sent = {}
        with patch.object(deploy_hack, "foundation", return_value=(outputs, {"region": "eastus2"})), \
             patch.object(deploy_hack, "upload_data"), patch.object(deploy_hack, "initialize_accounts"), \
             patch.object(deploy_hack, "build_image", return_value="a" * 64), \
             patch.object(deploy_hack, "app_url", return_value="https://app"), \
             patch.object(deploy_hack, "redeploy",
                          side_effect=lambda group, template, parameters: sent.update(parameters) or {}), \
             patch.object(foundry_setup, "setup") as agent_setup:
            result = deploy_hack.run(self.root, "rg")
        agent_setup.assert_not_called()
        self.assertEqual(("https://app", "eastus2", "a" * 64, ""),
                         (result["appUrl"], sent["region"], sent["imageDigest"], sent["foundryAgentName"]))

    def test_learner_deploy_creates_the_bare_starter_agent_and_points_the_app_at_it(self):
        (self.root / "Dockerfile").write_text("FROM scratch", encoding="utf-8")
        (self.root / "azuredeploy.json").write_text("{}", encoding="utf-8")
        (self.root / "hack-spec.json").write_text(json.dumps({"title": "Desk", "agent": {"name": "hack-agent",
                                                                                           **hack_spec.BARE_AGENT}}),
                                                  encoding="utf-8")
        outputs = {"azure_storage_account_name": "stabc", "azure_container_registry_name": "acrabc",
                   "app_foundry_project_endpoint": "https://x", "azure_foundry_model_deployment_name": "chat",
                   "azure_container_apps_environment_id": "/env"}
        sent = {}
        with patch.object(deploy_hack, "foundation", return_value=(outputs, {"region": "eastus2"})), \
             patch.object(deploy_hack, "upload_data"), patch.object(deploy_hack, "initialize_accounts"), \
             patch.object(deploy_hack, "build_image", return_value="a" * 64), \
             patch.object(deploy_hack, "app_url", return_value="https://app"), \
             patch.object(deploy_hack, "redeploy",
                          side_effect=lambda group, template, parameters: sent.update(parameters) or {}), \
             patch.object(foundry_setup, "setup", return_value="hack-agent") as agent_setup:
            deploy_hack.run(self.root, "rg")
        self.assertEqual(hack_spec.BARE_AGENT["instructions"], agent_setup.call_args.args[2]["instructions"])
        self.assertEqual([], agent_setup.call_args.args[2]["tools"])
        self.assertEqual("hack-agent", sent["foundryAgentName"])

    def test_azd_folders_roll_the_app_out_through_azd_and_never_deploy_the_template_directly(self):
        (self.root / "Dockerfile").write_text("FROM scratch", encoding="utf-8")
        (self.root / "hack-spec.json").write_text(json.dumps({"title": "Desk", "agent": {"name": "a"}}),
                                                  encoding="utf-8")
        outputs = {"azure_storage_account_name": "stabc", "azure_container_registry_name": "acrabc",
                   "app_foundry_project_endpoint": "https://x", "azure_container_apps_environment_id": "/env"}
        calls = []
        with patch.object(deploy_hack, "foundation", return_value=(outputs, {})), \
             patch.object(deploy_hack, "upload_data"), patch.object(deploy_hack, "initialize_accounts"), \
             patch.object(deploy_hack, "build_image", return_value="b" * 64), \
             patch.object(deploy_hack, "app_url", return_value="https://app"), \
             patch.object(deploy_hack, "redeploy") as direct, \
             patch.object(deploy_hack, "azd",
                          side_effect=lambda root, *args, environment=None: calls.append((args, environment))
                          or "https://rolled-out"):
            result = deploy_hack.run(self.root, "rg")
        direct.assert_not_called()
        self.assertEqual("https://rolled-out", result["appUrl"])
        sets = {args[2]: args[3] for args, _ in calls if args[:2] == ("env", "set")}
        self.assertEqual(("b" * 64, "Desk"), (sets["FBC_IMAGE_DIGEST"], sets["FBC_DISPLAY_NAME"]))
        provision = next(environment for args, environment in calls if args[0] == "provision")
        self.assertEqual("rollout", provision[deploy_hack.HOOK_PHASE])
        with patch.dict(os.environ, {deploy_hack.HOOK_PHASE: "rollout"}), \
             patch.object(sys, "argv", ["deploy_hack.py"]), patch.object(deploy_hack, "run") as rerun:
            self.assertEqual(0, deploy_hack.main())
        rerun.assert_not_called()


@unittest.skipUnless(HAS_BICEP, "Bicep compiler not installed")
class PackageTests(TemporaryScenario):
    def test_approved_scenario_packages_and_validates_with_answers_for_coaches_only(self):
        scenario = scenario_folder(self.root, "ticketId,status,owner\nT-1,Open,Ana\nT-2,Closed,Ben\n")
        packages = scenario / "packages"
        shutil.rmtree(delivery_content(packages))
        with patch.object(package_skillable, "check_approval"):
            repository = package_skillable.package(scenario)
        learner = repository / "Challenger Assets"
        coach = repository / "Coach Assets"
        spec = json.loads((coach / "hack-spec.json").read_text())
        self.assertEqual({"name": "hack-agent", **hack_spec.BARE_AGENT},
                         json.loads((learner / "hack-spec.json").read_text())["agent"])
        for line in spec["agent"]["instructions"].splitlines():
            if len(line) >= 30:
                self.assertNotIn(line, (learner / "hack-spec.json").read_text(encoding="utf-8"))
        self.assertFalse((learner / "tests").exists() or (learner / "deploy" / "answer_check.py").exists())
        self.assertTrue((coach / seed_data.EXPECTED_FILE).is_file())
        template = json.loads((learner / delivery.TEMPLATE_NAME).read_text())
        self.assertNotIn("SecurityControl", json.dumps(template))
        self.assertEqual(["", "hack-agent"], template["parameters"]["foundryAgentName"]["allowedValues"])
        self.assertEqual("hack-agent", template["parameters"]["foundryAgentName"]["defaultValue"])
        self.assertTrue(template["parameters"]["includeProject"]["defaultValue"])
        coach_template = json.loads((coach / delivery.TEMPLATE_NAME).read_text())
        self.assertEqual("coach", coach_template["metadata"]["fbcPhase"])
        self.assertNotIn("includeProject", coach_template["parameters"])
        self.assertNotIn("SecurityControl", json.dumps(coach_template))
        with (coach / "data" / "participant" / "tickets.csv").open(newline="") as handle:
            self.assertEqual(2, len(list(csv.DictReader(handle))))


    def package_with(self, **changes) -> Path:
        scenario = scenario_folder(self.root, "ticketId,status,owner\nT-1,Open,Ana\nT-2,Closed,Ben\n")
        spec = hack_spec.load(scenario)
        spec.update(changes)
        (scenario / "hack-spec.json").write_text(json.dumps(spec), encoding="utf-8")
        shutil.rmtree(delivery_content(scenario / "packages"))
        with patch.object(package_skillable, "check_approval"):
            return package_skillable.package(scenario)

    def test_learners_can_start_with_only_a_project_or_only_the_account(self):
        repository = self.package_with(learnerStarts="project")
        learner = repository / "Challenger Assets"
        self.assertEqual({"name": "hack-agent"}, json.loads((learner / "hack-spec.json").read_text())["agent"])
        template = json.loads((learner / delivery.TEMPLATE_NAME).read_text())
        self.assertEqual([""], template["parameters"]["foundryAgentName"]["allowedValues"])
        self.assertTrue(template["parameters"]["includeProject"]["defaultValue"])
        self.assertIn("project with no agent", (learner / "README.md").read_text(encoding="utf-8"))

    def test_when_learners_create_the_project_the_app_can_still_call_it(self) -> None:
        repository = self.package_with(learnerStarts="account")
        template = json.loads((repository / "Challenger Assets" / delivery.TEMPLATE_NAME).read_text())
        self.assertFalse(template["parameters"]["includeProject"]["defaultValue"])
        self.assertIn("appAccount", json.dumps(template))
        self.assertIn("No project and no agent", (repository / "Challenger Assets" / "README.md").read_text(encoding="utf-8"))

    def test_a_hack_about_writing_the_connection_ships_a_stub_client_to_learners_only(self) -> None:
        repository = self.package_with(learnerConnects="code")
        client = Path("src/FbcHackApp.Web/Services/FoundryAgentClient.cs")
        self.assertIn("NotImplementedException", (repository / "Challenger Assets" / client).read_text(encoding="utf-8"))
        self.assertNotIn("NotImplementedException", (repository / "Coach Assets" / client).read_text(encoding="utf-8"))
        self.assertIn("FoundryAgentClient.AskAsync", (repository / "Challenger Assets" / "README.md").read_text(encoding="utf-8"))
        self.assertEqual("code", json.loads((repository / "Challenger Assets" / "hack-spec.json").read_text())["learnerConnects"])

    def test_prebuilt_connection_is_the_default(self) -> None:
        repository = self.package_with()
        client = Path("src/FbcHackApp.Web/Services/FoundryAgentClient.cs")
        self.assertNotIn("NotImplementedException", (repository / "Challenger Assets" / client).read_text(encoding="utf-8"))
        self.assertIn("already connected", (repository / "Challenger Assets" / "README.md").read_text(encoding="utf-8"))

    def test_an_unknown_learner_start_is_a_spec_problem(self) -> None:
        scenario = scenario_folder(self.root)
        spec = hack_spec.load(scenario)
        self.assertEqual("agent", spec["learnerStarts"])
        spec.update(learnerStarts="everything", learnerConnects="magic")
        (scenario / "hack-spec.json").write_text(json.dumps(spec), encoding="utf-8")
        problems = " ".join(hack_spec.check(scenario))
        self.assertIn("learnerStarts must be one of", problems)
        self.assertIn("learnerConnects must be one of", problems)

    def test_agent_only_hacks_also_get_their_own_coach_template(self):
        scenario = self.root / "agent-hack"
        (scenario / "input").mkdir(parents=True)
        (scenario / "input" / "brief.md").write_text("Learners only build agents.\n", encoding="utf-8")
        build_starter.build(scenario, "agents", False, {"hackType": "fbc"}, resolve_model=False)
        shutil.rmtree(delivery_content(scenario / "packages"))
        with patch.object(package_skillable, "check_approval"):
            repository = package_skillable.package(scenario)
        coach = json.loads((repository / "Coach Assets" / delivery.TEMPLATE_NAME).read_text())
        self.assertEqual("coach", coach["metadata"]["fbcPhase"])


class LaterDataTests(TemporaryScenario):
    def test_pack_metadata_is_never_learner_data_and_guides_beside_the_data_travel_with_it(self):
        pack = self.root / "pack-hack" / "input" / "pack"
        for name, text in {
            "scenario_request.json": "{}", "coordinator-run/proposals.json": "{}",
            "coordinator-run/matrix.csv": "id\n1\n", "demo-deploy-intake/01-requirements.md": "# Brief\n",
            "README_sample_data.md": "# Readme\n", "start/orders.csv": "id,total\n1,5\n",
            "start/brand_voice.md": "Be kind.\n", "start/README.md": "# Readme\n",
            "protected/answer_key.csv": "id\n1\n", "protected/notes.md": "Answers\n",
        }.items():
            path = pack / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        included, excluded = build_starter.select_data(self.root / "pack-hack" / "input")
        self.assertEqual({"pack/start/orders.csv", "pack/start/brand_voice.md"}, {item["path"] for item in included})
        self.assertEqual(["pack/start/brand_voice.md"],
                         [item["path"] for item in included if item.get("grounding")])
        reasons = {item["path"]: item["reason"] for item in excluded}
        self.assertEqual("Intake metadata", reasons["pack/scenario_request.json"])
        self.assertEqual("Intake metadata", reasons["pack/coordinator-run/matrix.csv"])

    def test_challenger_assets_use_the_composed_starter_and_coach_uses_the_reference(self):
        scenario = self.root / "starter-hack"
        (scenario / "packages" / "participant" / "infra").mkdir(parents=True)
        (scenario / "packages" / "participant" / "infra" / "main.bicep").write_text("", encoding="utf-8")
        starter = scenario / "packages" / "participant"
        self.assertEqual(starter, package_skillable.learner_source(scenario, "challenger"))
        self.assertEqual(scenario, package_skillable.learner_source(scenario, "coach"))

    def staged_scenario(self) -> Path:
        scenario = self.root / "staged-hack"
        (scenario / "input" / "challenge-2").mkdir(parents=True)
        (scenario / "input" / "brief.md").write_text("Build a support desk hack.\n", encoding="utf-8")
        tickets = {"$schema": "https://json-schema.org/draft/2020-12/schema", "type": "array", "title": "tickets",
                   "items": {"type": "object", "properties": {
                       "ticketId": {"type": "string"}, "customerId": {"type": "string"},
                       "status": {"type": "string", "enum": ["Open", "Closed"]}}}}
        (scenario / "input" / "tickets.schema.json").write_text(json.dumps(tickets), encoding="utf-8")
        (scenario / "input" / "customers-dictionary.csv").write_text(
            "field,type\ncustomerId,id\nname,person\n", encoding="utf-8")
        (scenario / "input" / "challenge-2" / "tickets.csv").write_text("ticketId,customerId,status\n",
                                                                       encoding="utf-8")
        build_starter.build(scenario, "app", False, {"hackType": "fbc"}, resolve_model=False)
        return scenario

    def read(self, scenario: Path, folder: str, file: str) -> list[dict]:
        return hack_spec.records(scenario / "data" / folder / file)

    def test_schemas_become_data_and_later_rows_wait_for_their_challenge(self):
        scenario = self.staged_scenario()
        first = self.read(scenario, "participant", "tickets.json")
        later = self.read(scenario, "challenge-02", "tickets-challenge-02.csv")
        self.assertEqual((40, 10), (len(first), len(later)))
        self.assertFalse((scenario / "data" / "participant" / "tickets.schema.json").exists())
        held = self.read(scenario, "heldback", "tickets.json")
        keys = [row["ticketId"] for row in first + held + later]
        self.assertEqual(len(keys), len(set(keys)))
        customers = {row["customerId"] for row in self.read(scenario, "participant", "customers.json")}
        self.assertLessEqual({row["customerId"] for row in later}, customers)
        self.assertIn("--challenge', '2'", (scenario / "data" / "challenge-02" / "Upload-Data.ps1").read_text())
        self.assertEqual([], hack_spec.check(scenario))
        results = json.loads((scenario / seed_data.EXPECTED_FILE).read_text(encoding="utf-8"))
        open_now = sum(row["status"] == "Open" for row in first + later)
        self.assertIn([str(open_now)], [item["expect"] for item in results])

    def test_counts_include_later_rows_only_in_the_coach_environment(self):
        scenario = self.staged_scenario()
        spec = hack_spec.load(scenario)
        spec["tests"] = [{"id": "T1", "challenge": 1, "type": "count", "dataset": "tickets",
                          "where": {}, "prompt": "How many tickets?"}]
        result = seed_data.expected_results(scenario, spec)[0]
        self.assertEqual((["40"], ["50"]), (result["expect"], result["expectAll"]))

    def test_coach_loads_everything_and_learners_load_a_challenge_on_request(self):
        scenario = self.staged_scenario()
        outputs = {"azure_storage_account_name": "stabc", "app_foundry_project_endpoint": "https://x",
                   "azure_foundry_model_deployment_name": "m"}
        uploaded = []
        with patch.object(deploy_hack, "foundation", return_value=(outputs, {})), \
             patch.object(deploy_hack, "upload_data"), \
             patch.object(deploy_hack, "retry_access", side_effect=lambda *args: uploaded.append(args[8])), \
             patch.object(foundry_setup, "setup", return_value="a") as agent_setup, \
             patch.object(foundry_setup, "add_files", return_value=True) as add_files:
            (scenario / "hack-spec.json").write_text(json.dumps(
                {"title": "Desk", "agent": {"name": "a", "instructions": "Answer."}}), encoding="utf-8")
            deploy_hack.run(scenario, "rg", skip_app=True)
            self.assertEqual([], uploaded)
            deploy_hack.run(scenario, "rg", skip_app=True, all_challenges=True)
            self.assertEqual(["challenge-02/tickets-challenge-02.csv"], uploaded)
            self.assertEqual(["", "challenge-02-"], [prefix for prefix, _ in agent_setup.call_args.args[3]])
            deploy_hack.load_challenge(scenario, "rg", 2)
        add_files.assert_called_once_with("https://x", "a", scenario / "data" / "challenge-02", "challenge-02-")

    def test_learner_page_must_announce_later_data(self):
        packages = self.root / "packages"
        shutil.rmtree(delivery_content(packages))
        later = packages / delivery.DELIVERY_FOLDER / "Challenger Assets" / "data" / "challenge-02"
        later.mkdir(parents=True)
        with self.assertRaisesRegex(ValueError, "02-ground-it.md"):
            delivery.check_challenge_data(packages)
        page = packages / "hack" / "Instructions" / "retail" / "02-ground-it.md"
        page.write_text("Run data\\challenge-02\\Upload-Data.ps1\n", encoding="utf-8")
        delivery.check_challenge_data(packages)


class FastBuildTests(TemporaryScenario):
    def test_docs_live_checks_approval_and_packaging_without_specialist_handoffs(self):
        scenario = scenario_folder(self.root, "ticketId,status,owner\nT-1,Open,Ana\nT-2,Closed,Ben\n")
        (scenario / "input" / "request.json").write_text(
            json.dumps({"prompt": "Help a hotel desk.", "industry": "Hospitality & Travel"}), encoding="utf-8")
        with patch.object(fast_build.subprocess, "run") as diagrams:
            diagrams.side_effect = lambda command, cwd, **_: (
                (Path(cwd) / f"{Path(command[1]).stem}.png").write_bytes(b"png") and None) or \
                type("Done", (), {"returncode": 0})()
            fast_build.docs(scenario)
        evidence = {"url": "https://app.example", "endpoint": "https://x",
                    "checks": {name: True for name in hack_workflow.REQUIRED_CHECKS}, "tests": []}
        with patch.object(fast_build, "live_checks", return_value=evidence):
            self.assertEqual("passed", fast_build.verify(scenario, "rg")["status"])
        hack_workflow.record_decision(scenario, "Looks good, approved.", "approved")
        written = fast_build.pages(scenario)
        self.assertIn("hack/Instructions/hospitality-travel/02-ground-it.md", written)
        with self.assertRaisesRegex(ValueError, "Fill the learner pages"):
            fast_build.package(scenario)
        for page in (scenario / "packages" / "hack" / "Instructions").rglob("*.md"):
            page.write_text(delivery.PLACEHOLDER.sub("ready", page.read_text(encoding="utf-8")), encoding="utf-8")
        real_draft = coach_fast_track.draft
        with patch.object(coach_fast_track, "draft",
                          side_effect=lambda *args: delivery.PLACEHOLDER.sub("ready", real_draft(*args))):
            repository = fast_build.package(scenario)
        self.assertTrue((repository / "Coach Assets" / delivery.TEMPLATE_NAME).is_file())

    def test_a_failed_live_check_is_recorded_and_never_ready_for_review(self):
        scenario = scenario_folder(self.root)
        evidence = {"url": "https://app.example", "endpoint": "https://x",
                    "checks": {**{name: True for name in hack_workflow.REQUIRED_CHECKS}, "applicationChat": False},
                    "tests": []}
        with patch.object(fast_build, "live_checks", return_value=evidence):
            self.assertEqual("failed", fast_build.verify(scenario, "rg")["status"])
        self.assertFalse((scenario / hack_workflow.STATE_FILE).exists())


class ImportModeTests(TemporaryScenario):
    def test_agents_only_brief_selects_the_agent_foundation(self):
        (self.root / "brief.md").write_text("Participants only build agents.", encoding="utf-8")
        self.assertEqual("agents", build_starter.detect_mode(self.root))
        (self.root / "brief.md").write_text("Build a support app.", encoding="utf-8")
        self.assertEqual("app", build_starter.detect_mode(self.root))


if __name__ == "__main__":
    unittest.main()
