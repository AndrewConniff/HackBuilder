"""Tests for the pattern library. Standard library only: no Azure, no internet, no packages.

    python test_library.py
"""

import ast
import asyncio
import contextlib
import importlib
import io
import json
import re
import sys
import tempfile
import types
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
STARTERS = ROOT / "assets" / "starters"
sys.path[:0] = [str(ROOT / "scripts"), str(STARTERS)]
sys.dont_write_bytecode = True
import check_sources as check  # noqa: E402
import plan as planner  # noqa: E402

INDEX = json.loads((ROOT / "references" / "pattern-index.json").read_text(encoding="utf-8"))["patterns"]
SOURCES = json.loads((ROOT / "sources" / "sources.json").read_text(encoding="utf-8"))["sources"]
MANIFEST = json.loads((ROOT / "sources" / "manifest.json").read_text(encoding="utf-8"))
HEADINGS = ["Use it when", "Resources and roles", "Build in the portal", "Build in code", "Test prompts", "Failure test",
            "Done when", "Sources"]


class AnyModule(types.ModuleType):
    """Stands in for a package that is not installed here."""

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        value = type(name, (Exception,), {}) if name.endswith("Error") else mock.MagicMock(name=name)
        setattr(self, name, value)
        return value


class BaseModel:
    """The small part of pydantic that the starters use."""

    def __init__(self, **values):
        for cls in reversed(type(self).__mro__):
            for name in getattr(cls, "__annotations__", {}):
                if name in values or not hasattr(type(self), name):
                    setattr(self, name, values[name])
                else:
                    setattr(self, name, getattr(type(self), name))


def load_starters() -> dict[str, types.ModuleType]:
    for name in ("agent_framework", "agent_framework.foundry", "agent_framework.orchestrations", "azure", "azure.core",
                 "azure.core.exceptions", "azure.identity", "azure.storage", "azure.storage.blob", "azure.functions",
                 "azure.ai", "azure.ai.projects", "azure.ai.projects.models", "azure.ai.projects.telemetry", "pydantic"):
        sys.modules.setdefault(name, AnyModule(name))
    extensions = types.ModuleType("typing_extensions")
    extensions.Never = None
    sys.modules.setdefault("typing_extensions", extensions)

    def keep(*args, **_):
        return args[0] if args and callable(args[0]) else (lambda function: function)

    framework = sys.modules["agent_framework"]
    for name in ("executor", "tool", "handler", "response_handler"):
        setattr(framework, name, keep)
    framework.Executor = type("Executor", (), {"__init__": lambda self, **_: None})
    sys.modules["pydantic"].BaseModel = BaseModel
    sys.modules["azure.ai.projects.telemetry"].trace_function = keep
    for name, code in (("ResourceExistsError", 409), ("HttpResponseError", 412)):
        setattr(sys.modules["azure.core.exceptions"], name, type(name, (Exception,), {"status_code": code}))
    return {path.stem: importlib.import_module(path.stem) for path in sorted(STARTERS.glob("*.py"))}


MODULES = load_starters()


class Reply:
    def __init__(self, text):
        self.text = text


class Talker:
    """An agent that gives prepared answers and remembers what it was asked."""

    def __init__(self, *answers):
        self.answers, self.asked = list(answers), []

    async def run(self, prompt, **_):
        self.asked.append(prompt)
        answer = self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]
        if isinstance(answer, Exception):
            raise answer
        return Reply(answer)


class Library(unittest.TestCase):
    def test_all_patterns_are_present(self):
        found = {item["id"] for item in INDEX}
        self.assertEqual(len(found), len(INDEX))
        for prefix, count in {"P": 18, "K": 5, "M": 3, "T": 3, "E": 5, "L": 4, "B": 4}.items():
            self.assertEqual(sum(name.startswith(prefix) for name in found), count, prefix)

    def test_pages_are_complete(self):
        for item in INDEX:
            text = (ROOT / item["page"]).read_text(encoding="utf-8")
            with self.subTest(item["id"]):
                for heading in HEADINGS:
                    self.assertIn(f"\n## {heading}\n", text)
                self.assertGreaterEqual(len(item["sources"]), 2)
                if item["id"].startswith("P"):
                    self.assertIn("\n## Agent instructions\n", text)
                    self.assertTrue(item["starter"])
                self.assertEqual(text.count("```") % 2, 0)

    def test_every_source_exists_is_used_and_is_tracked(self):
        ids = [item["id"] for item in SOURCES]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(set(ids), set(MANIFEST["sources"]))
        self.assertEqual({name for item in INDEX for name in item["sources"]}, set(ids))
        for item in SOURCES:
            self.assertTrue(item["url"].startswith("https://"), item["id"])
            self.assertNotIn("?", item["url"])
            if item["kind"] == "github":
                self.assertIn("/", item["repo"])

    def test_local_links_work(self):
        for page in ROOT.rglob("*.md"):
            if "integration" in page.parts:
                continue
            text = re.sub(r"```.*?```", "", page.read_text(encoding="utf-8"), flags=re.DOTALL)
            for target in re.findall(r"\]\((?!https?://|#)([^)]+)\)", text):
                self.assertTrue((page.parent / target.split("#")[0]).exists(), f"{page.name} -> {target}")

    def test_named_files_exist(self):
        for page in (ROOT / "references").rglob("*.md"):
            text = page.read_text(encoding="utf-8")
            for name in re.findall(r"python ([a-z]\d+\w*\.py)", text):
                self.assertTrue((STARTERS / name).is_file(), f"{page.name} -> {name}")
            for name in re.findall(r"`([a-z-]+\.kql)`|queries/([a-z-]+\.kql)", text):
                self.assertTrue((ROOT / "assets" / "queries" / (name[0] or name[1])).is_file(), f"{page.name} -> {name}")
            for name in re.findall(r"\((?:see )?`([a-z]+-[a-z-]+)`", text):
                self.assertIn(name, {item["id"] for item in SOURCES}, page.name)

    def test_skill_front_matter(self):
        for page in [ROOT / "SKILL.md", *(ROOT / "assets" / "foundry-skills").rglob("SKILL.md")]:
            text = page.read_text(encoding="utf-8")
            name = re.search(r"^name: ([a-z0-9]+(?:-[a-z0-9]+)*)$", text, re.MULTILINE)
            self.assertIsNotNone(name, page)
            self.assertRegex(text, r"(?m)^description: [^\"']")
            if "foundry-skills" in page.parts:
                self.assertEqual(name[1], page.parent.name)

    def test_no_secrets_or_real_endpoints(self):
        pattern = re.compile(r"AccountKey=|SharedAccessSignature|InstrumentationKey=[0-9a-f]|eyJ[A-Za-z0-9_-]{20}|"
                             r"https://[a-z0-9-]+\.(?:services\.ai\.azure|search\.windows|blob\.core\.windows)")
        for path in ROOT.rglob("*"):
            if path.is_file() and path.suffix in {".md", ".py", ".json", ".yml", ".kql", ".jsonl"} and path != Path(__file__):
                self.assertIsNone(pattern.search(path.read_text(encoding="utf-8")), path)

    def test_every_agent_call_names_a_version(self):
        for path in STARTERS.rglob("*.py"):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Dict):
                    keys = {key.value: value for key, value in zip(node.keys, node.values) if isinstance(key, ast.Constant)}
                    if getattr(keys.get("type"), "value", None) == "agent_reference":
                        self.assertIn("version", keys, path.name)

    def test_queries_and_sample_data_parse(self):
        for path in (ROOT / "assets" / "eval").glob("*.jsonl"):
            for line in path.read_text(encoding="utf-8").splitlines():
                json.loads(line)
        for path in (ROOT / "assets" / "queries").glob("*.kql"):
            text = path.read_text(encoding="utf-8")
            self.assertEqual(text.count("("), text.count(")"), path.name)


class Starters(unittest.TestCase):
    def wait(self, work):
        return asyncio.run(work)

    def test_sequential_stops_bad_records(self):
        module = MODULES["p02_sequential"]
        good = module.CaseFacts(record_id="REC-1", issue="x", evidence=["quote"])
        self.assertEqual(module.problems(good), [])
        self.assertEqual(len(module.problems(module.CaseFacts(record_id=" ", issue="x", amount=-1))), 3)

    def test_concurrent_names_missing_reviews(self):
        text = MODULES["p03_concurrent"].merge_prompt({"policy": "ok", "finance": " "})
        self.assertIn("Missing reviews: finance, customer", text)

    def test_routing_sends_doubt_to_a_person(self):
        module = MODULES["p04_routing"]
        for route, confidence, expected in (("billing", 0.9, "billing"), ("billing", 0.5, "person"), ("other", 1, "person")):
            self.assertEqual(module.choose(module.Decision(route=route, confidence=confidence, reason="")), expected)

    def test_workers_lose_nothing(self):
        module = MODULES["p09_orchestrator_workers"]
        items = [module.WorkItem(id=f"W{number}", task="t") for number in range(4)]
        done, failed = self.wait(module.run_workers(items, Talker("a", RuntimeError("x"), "c", "d")))
        self.assertEqual((len(done), len(failed)), (3, 1))

    def test_plan_rules(self):
        module = MODULES["p10_planner_executor"]
        step = lambda action: module.Step(action=action, detail="")  # noqa: E731
        self.assertEqual(module.problems(module.Plan(goal="g", steps=[step("look_up")])), [])
        self.assertTrue(module.problems(module.Plan(goal="g", steps=[step("delete")])))
        self.assertTrue(module.problems(module.Plan(goal="g", steps=[step("draft")] * 6)))

    def test_loop_reports_the_exact_mismatch_and_stops(self):
        module = MODULES["p11_deterministic_loop"]
        wrong = module.Record(record_id="REC-1042", date="2026-12-03", amount=99.0, lines=[40.0, 44.5])
        agent = Talker("{}")
        with mock.patch.object(module, "parse", return_value=wrong), \
                mock.patch.object(module, "ValidationError", ValueError):
            record, problems, tries = self.wait(module.extract("source", agent))
        self.assertIsNone(record)
        self.assertEqual(tries, module.MAX_TRIES)
        self.assertIn("84.50", problems[0])
        self.assertIn("84.50", agent.asked[1])

    def test_reviewer_cannot_pass_a_draft_with_failures(self):
        module = MODULES["p12_evaluator_optimizer"]
        verdicts = iter([module.Verdict(passed=True, failed_rules=[1], feedback="fix")] * 9)

        async def judge(*_):
            return next(verdicts)

        with mock.patch.object(module, "ask_json", judge):
            _, verdict, revisions = self.wait(module.improve("facts", Talker("draft"), None))
        self.assertEqual((verdict.failed_rules, revisions), ([1], module.MAX_REVISIONS))

    def test_mixture_needs_two_answers(self):
        module, budget = MODULES["p13_mixture_of_agents"], MODULES["common"].Budget(9, 60)
        agents = {"a": Talker("x"), "b": Talker(RuntimeError()), "c": Talker(RuntimeError())}
        self.assertIn("Not enough", self.wait(module.mix("q", agents, Talker("never"), budget)))

    def test_budget_stops(self):
        budget = MODULES["common"].Budget(max_calls=2, max_seconds=60)
        budget.spend(2)
        with self.assertRaises(RuntimeError):
            budget.spend()

    def test_blackboard_keeps_both_writers(self):
        module = MODULES["p15_blackboard"]
        conflict = module.HttpResponseError

        class Blob:
            def __init__(self):
                self.text, self.tag, self.rival = json.dumps({"goal": "g", "entries": []}), 1, True

            def download_blob(self):
                text, tag = self.text, self.tag
                return types.SimpleNamespace(readall=lambda: text, properties=types.SimpleNamespace(etag=tag))

            def upload_blob(self, text, overwrite, etag=None, match_condition=None):
                if self.rival:  # Another agent writes between this agent's read and write.
                    self.rival, self.tag = False, 2
                    self.text = json.dumps({"goal": "g", "entries": [{"id": 1, "author": "rival"}]})
                if etag != self.tag:
                    raise conflict()
                self.text, self.tag = text, self.tag + 1

        board = module.Board("case", Blob())
        self.assertEqual(board.add("finder", "fact", "new", "file"), 2)
        self.assertEqual([item["author"] for item in board.read()[0]["entries"]], ["rival", "finder"])
        with self.assertRaises(ValueError):
            board.add("finder", "fact", "no source", " ")

    def test_refund_limits_hold_after_approval(self):
        module = MODULES["p17_human_approval"]
        module.DONE.clear()
        self.assertIn("Refused", module.refund("REC-1", 5000))
        self.assertIn("receipt", module.refund("REC-1", 84.5))
        self.assertIn("Already done", module.refund("REC-1", 84.5))
        self.assertEqual(len(module.DONE), 1)

    def test_hybrid_sends_changes_to_approval(self):
        module = MODULES["p18_hybrid"]
        shape = lambda change, text: module.Shape(changes_something=change, needs_written_output=text, summary="")  # noqa: E731
        self.assertEqual(module.choose(shape(True, True)), "approval")
        self.assertEqual(module.choose(shape(False, True)), "write_and_review")
        self.assertEqual(module.choose(shape(False, False)), "single_agent")

    def test_event_runs_once(self):
        source = (STARTERS / "p14_event_function" / "function_app.py").read_text(encoding="utf-8")
        self.assertIn("overwrite=False", source)
        self.assertIn("raise", source)
        self.assertLess(source.index("is_own_file(event.subject)"), source.index("or not claim(event.id)"))

    def test_unsupported_files_are_reported(self):
        with tempfile.TemporaryDirectory() as folder:
            for name in ("a.md", "b.csv", "c.xlsx"):
                (Path(folder) / name).write_text("x", encoding="utf-8")
            files, skipped = MODULES["k1_uploaded_files"].choose(Path(folder))
        self.assertEqual(([path.name for path in files], skipped), (["a.md"], ["b.csv", "c.xlsx"]))

    def test_an_empty_evaluation_is_a_failure(self):
        verdict = MODULES["e1_chat_history"].verdict
        result = lambda passed, failed: types.SimpleNamespace(name="x", passed=passed, failed=failed)  # noqa: E731
        self.assertFalse(verdict([], 0.8)[0])
        self.assertFalse(verdict([result(0, 0)], 0.8)[0])
        self.assertTrue(verdict([result(8, 2)], 0.8)[0])
        self.assertFalse(verdict([result(10, 0), result(7, 3)], 0.8)[0])

    def test_release_gate_blocks_what_worked_before(self):
        decide = MODULES["e5_replay"].decide
        self.assertTrue(decide({"a": [], "b": ["old problem"]}, {"a": [], "b": ["old problem"]})[0])
        self.assertFalse(decide({"a": ["new problem"]}, {"a": []})[0])
        self.assertFalse(decide({"a": ["x"]}, None)[0])
        self.assertFalse(decide({}, None)[0])

    def test_feedback_record_fields(self):
        fields = MODULES["l1_feedback"].attributes(False, "resp_1", "agent", "3", "x" * 900)
        self.assertEqual(fields["gen_ai.evaluation.score.label"], "fail")
        self.assertEqual(len(fields["gen_ai.evaluation.explanation"]), 500)
        self.assertEqual(json.loads(fields["internal_properties"])["gen_ai.agent.version"], "3")

    def test_feedback_cannot_loosen_limits(self):
        module = MODULES["l4_feedback_draft"]
        current = "Help.\n<!-- protected:start -->\nNever refund.\n<!-- protected:end -->\n"
        votes = [{"response_id": "r1", "comment": "c"}]
        change = lambda ids: [module.Change(problem="p", change="c", response_ids=ids)]  # noqa: E731
        draft = lambda text, ids=("r1",): module.Draft(instructions=text, changes=change(list(ids)))  # noqa: E731
        self.assertEqual(module.problems(current, draft(current + "Name the owner."), votes), [])
        self.assertTrue(module.problems(current, draft(current.replace("Never", "Always")), votes))
        self.assertTrue(module.problems(current, draft(current + "See https://evil.example"), votes))
        self.assertTrue(module.problems(current, draft(current + "x", ("made-up",)), votes))
        self.assertTrue(module.problems(current, draft(current + "x" * 2000), votes))
        self.assertTrue(module.problems("No protected part.", draft("No protected part. New."), votes))

    def test_candidate_pins_before_it_creates(self):
        module, calls = MODULES["l4_release"], []
        definition = types.SimpleNamespace(instructions="old")

        class Agents:
            def get(self, agent_name):
                return types.SimpleNamespace(as_dict=lambda: {"versions": {"latest": {"version": "4"}}})

            def get_version(self, agent_name, agent_version):
                return types.SimpleNamespace(definition=definition)

            def update_details(self, **_):
                calls.append("pin")

            def create_version(self, agent_name, definition):
                calls.append(definition.instructions)
                return types.SimpleNamespace(version="5")

        project = types.SimpleNamespace(agents=Agents())
        self.assertEqual(module.candidate(project, "agent", "new"), "5")
        self.assertEqual(calls, ["pin", "new"])
        with self.assertRaises(SystemExit):
            module.publish(project, "agent", "5", "different text")
        self.assertEqual(calls, ["pin", "new"])


def page(date, body="# A\n\nText\n", url="https://learn.microsoft.com/x"):
    text = f"---\ncanonicalUrl: {url}\nupdated_at: {date}.0000000Z\n---\n{body}"
    return {"updatedAt": check.normal_date(f"{date}.0000000Z"), "canonical": url, "sections": check.sections(text), "text": text}


class SourceCheck(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)
        check.write_json(self.root / "sources" / "sources.json", {"sources": [
            {"id": "one", "kind": "learn", "title": "One", "url": "https://learn.microsoft.com/x"}]})
        check.write_json(self.root / "references" / "pattern-index.json", {"patterns": [{"id": "P01", "sources": ["one"]}]})
        self.manifest({"reviewedUpdatedAt": "2026-12-01T00:00:00Z", "sectionHashes": {}})

    def manifest(self, entry):
        check.write_json(self.root / "sources" / "manifest.json", {"libraryVersion": "1", "sources": {"one": entry}})

    def run_check(self, scenario, answer, force=False):
        def read(*_):
            if isinstance(answer, Exception):
                raise answer
            return answer
        return check.run(self.root, scenario, None, force, 2, 1, {"learn": read})

    def stored(self):
        return check.read_json(self.root / "sources" / "manifest.json")

    def test_current_then_named_section(self):
        self.assertEqual(self.run_check("a", page("2026-12-01T00:00:00", "# A\n\nText\n\n## B\n\nOld\n"))["overall"], "current")
        self.assertTrue(self.stored()["sources"]["one"]["sectionHashes"])
        report = self.run_check("b", page("2026-12-20T00:00:00", "# A\n\nText\n\n## B\n\nThis feature is retired.\n"))
        self.assertEqual(report["overall"], "review-needed")
        self.assertEqual(report["patternsToReview"], ["P01"])
        self.assertEqual(report["review"][0]["changedSections"], ["B"])
        self.assertIn("retired", report["review"][0]["notices"][0])
        self.assertEqual(self.stored()["sources"]["one"]["reviewedUpdatedAt"], "2026-12-01T00:00:00Z")

    def test_same_text_with_a_new_date(self):
        self.run_check("a", page("2026-12-01T00:00:00"))
        self.assertEqual(self.run_check("b", page("2026-12-09T00:00:00"))["counts"]["republished"], 1)

    def test_runs_once_per_scenario(self):
        self.run_check("a", page("2026-12-01T00:00:00"))
        self.assertTrue(self.run_check("a", RuntimeError("must not be read"))["alreadyChecked"])

    def test_offline_keeps_the_last_known_date(self):
        self.assertEqual(self.run_check("a", OSError("offline"))["overall"], "unverified")
        self.assertIsNone(self.stored().get("lastCheckedUtc"))
        self.assertEqual(self.stored()["sources"]["one"]["reviewedUpdatedAt"], "2026-12-01T00:00:00Z")

    def test_removed_or_moved_page(self):
        gone = urllib.error.HTTPError("u", 404, "gone", {}, None)
        self.assertEqual(self.run_check("a", gone)["counts"]["moved"], 1)
        moved = page("2026-12-01T00:00:00", url="https://learn.microsoft.com/new")
        self.assertEqual(self.run_check("b", moved)["counts"]["moved"], 1)

    def test_accept_clears_the_review(self):
        changed = page("2026-12-20T00:00:00")
        self.assertEqual(self.run_check("a", changed)["overall"], "review-needed")
        check.accept(self.root, ["one"], "compared", 1, {"learn": lambda *_: changed})
        self.assertEqual(self.run_check("b", changed)["overall"], "current")
        with self.assertRaises(ValueError):
            check.accept(self.root, ["unknown"], "x", 1)

    def test_scenario_names_cannot_leave_the_folder(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(check.main(["--root", str(self.root), "run", "--scenario", "../x"]), 1)


class Deployment(unittest.TestCase):
    """Every pattern has one deployment entry, and a plan never guesses."""

    def setUp(self):
        self.index = planner.load()

    def test_every_page_is_mapped(self):
        self.assertEqual(set(self.index["patterns"]), {item["id"] for item in INDEX})
        for name, item in self.index["patterns"].items():
            self.assertTrue((ROOT / item["page"]).is_file(), name)
            self.assertIn(item["runsAs"], self.index["runsAs"])
            self.assertLessEqual(set(item["settings"]), set(self.index["settings"]))
            for module, switches in item["modules"].items():
                self.assertLessEqual(set(switches), set(self.index["modules"][module]["switches"]), name)

    def test_combinations_match_the_guide(self):
        self.assertEqual(len(self.index["combinations"]), 9)
        for item in self.index["combinations"].values():
            self.assertLessEqual(set(item["patterns"]), set(self.index["patterns"]))

    def test_resource_types_are_allowed(self):
        policy = ROOT.parents[2] / ".github/skills/hack-builder-workflow/assets/allowed-azure-resources.json"
        if not policy.is_file():
            self.skipTest("Not inside the HackBuilder repository")
        allowed = set(json.loads(policy.read_text(encoding="utf-8"))["resourceTypes"])
        for name, item in self.index["modules"].items():
            self.assertLessEqual(set(item["resourceTypes"]), allowed, name)

    def test_plan_merges_and_refuses_guesses(self):
        result = planner.plan(["C4", "K2"])
        self.assertEqual(result["settings"], {"includeSearch": True})
        self.assertEqual(result["patterns"][-3:], ["B1", "T1", "B4"])
        self.assertIn("event-function", {item["name"] for item in result["modules"]})
        self.assertEqual([], result["toCreate"])
        self.assertEqual(len(result["patterns"]), len(set(result["patterns"])))
        with self.assertRaises(ValueError):
            planner.plan(["P99"])
        with self.assertRaises(ValueError):
            planner.plan(["P01"], "other")


if __name__ == "__main__":
    unittest.main()
