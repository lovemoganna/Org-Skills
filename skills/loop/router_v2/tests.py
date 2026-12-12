#!/usr/bin/env python3
"""Contract and real-local-action tests. No model A/B claims."""
import json
import tempfile
import unittest
from pathlib import Path
from engine import discover, match_skills, plan, run, recheck, safe_path, validate_task

ROOT = Path(__file__).resolve().parent
def fixture(name="demo_write.json"):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))

class RouterV2Tests(unittest.TestCase):
    def test_chain_and_direct(self):
        self.assertEqual(plan(fixture())["mode"], "chain")
        self.assertEqual(plan(fixture("demo_replace.json"))["mode"], "chain")
        t = fixture()
        t["actions"] = t["actions"][:1]
        t["acceptance"] = t["acceptance"][:1]
        self.assertEqual(plan(t)["mode"], "direct")
        self.assertEqual(plan(t)["steps"], [])

    def test_discovery_does_not_execute(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "case" / "SKILL.md"
            f.parent.mkdir()
            f.write_text('---\nname: risk-investigation\ndescription: "Investigate AML alerts"\n---\n')
            got = discover(Path(tmp))
            self.assertEqual(got[0]["name"], "risk-investigation")
            self.assertEqual(got[0]["execution_binding"], "UNREGISTERED")
            self.assertTrue(match_skills("risk-investigation", got)[0]["exact_name"])

    def test_folded_description_real_skill(self):
        # Frozen header from llm-wiki-maintainer at 45c0b389.
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "SKILL.md"
            f.write_text(
                "---\nname: llm-wiki-maintainer\n"
                "description: >-\n"
                "  维护持久 Org Wiki：录入新证据、更新已有实体/概念/综合页面、管理跨页关联、\n"
                "  检测冲突与过期知识、按授权维护仍存在的导航、基于知识库回答并提供可追溯引用。\n"
                "  固定调用：用 llm-wiki-maintainer 维护知识库：<来源/问题/检查范围>。\n"
                "---\n# LLM Wiki Maintainer\n", encoding="utf-8")
            got = discover(Path(tmp))
            self.assertEqual(got[0]["description"],
                "维护持久 Org Wiki：录入新证据、更新已有实体/概念/综合页面、管理跨页关联、 "
                "检测冲突与过期知识、按授权维护仍存在的导航、基于知识库回答并提供可追溯引用。 "
                "固定调用：用 llm-wiki-maintainer 维护知识库：<来源/问题/检查范围>。")
            self.assertEqual([x["name"] for x in match_skills("检测冲突与过期知识", got)],
                             ["llm-wiki-maintainer"])
            self.assertEqual(match_skills("quantum mechanics", got), [])
            self.assertEqual(got[0]["execution_binding"], "UNREGISTERED")
            from hashlib import sha256
            self.assertEqual(got[0]["source_sha256"], sha256(f.read_bytes()).hexdigest())

    def test_description_scalar_boundaries(self):
        cases = [
            ('description: "Investigate AML alerts"\n', "Investigate AML alerts"),
            ("description: Plain text\n", "Plain text"),
            ("description: |\n  Analyze incidents\n\n  Verify sources\nmetadata:\n  owner: example\n",
             "Analyze incidents Verify sources"),
            ("description: >+\n  Review inputs\n  Produce output\n", "Review inputs Produce output"),
            ("description:\nmetadata: value\n", ""),
            ('description: ">-"\n', ">-"),
        ]
        for header, expected in cases:
            with self.subTest(header=header), tempfile.TemporaryDirectory() as tmp:
                f = Path(tmp) / "SKILL.md"
                f.write_text("---\nname: example\n" + header + "---\n", encoding="utf-8")
                self.assertEqual(discover(Path(tmp))[0]["description"], expected)

    def test_discovery_uses_one_snapshot(self):
        from hashlib import sha256
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "SKILL.md"
            initial = b"---\nname: example\ndescription: Original capability\n---\n"
            changed = initial.replace(b"Original", b"Changed")
            f.write_bytes(initial)
            original_text, original_bytes = Path.read_text, Path.read_bytes
            reads = []

            def read_text_then_change(path, *args, **kwargs):
                result = original_text(path, *args, **kwargs)
                reads.append("text")
                path.write_bytes(changed)
                return result

            def read_bytes_then_change(path, *args, **kwargs):
                result = original_bytes(path, *args, **kwargs)
                reads.append("bytes")
                path.write_bytes(changed)
                return result

            with patch.object(Path, "read_text", read_text_then_change), \
                 patch.object(Path, "read_bytes", read_bytes_then_change):
                item = discover(Path(tmp))[0]
            self.assertEqual(reads, ["bytes"])
            self.assertEqual(item["description"], "Original capability")
            self.assertEqual(item["source_sha256"], sha256(initial).hexdigest())
            self.assertNotEqual(item["source_sha256"], sha256(f.read_bytes()).hexdigest())
            self.assertEqual(item["execution_binding"], "UNREGISTERED")

    def test_discovery_newlines_preserve_raw_digest(self):
        from hashlib import sha256
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "SKILL.md"
            for newline in (b"\n", b"\r\n", b"\r"):
                with self.subTest(newline=newline):
                    raw = newline.join((b"---", b"name: example",
                                        b"description: >-", b"  First line",
                                        b"  Second line", b"---", b"")) + b"\xff"
                    f.write_bytes(raw)
                    item = discover(Path(tmp))[0]
                    self.assertEqual(item["description"], "First line Second line")
                    self.assertEqual(item["source_sha256"], sha256(raw).hexdigest())

    def test_work_catalog_skips_nested_files_without_changing_entries(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as outside:
            root = Path(tmp)
            fixtures = {
                "sql-business-thinking/SKILL.md": "---\nname: sql-business-thinking\ndescription: Current router\n---\n",
                "sql-business-thinking/legacy/SKILL.md": "---\nname: sql-business-thinking\ndescription: Old implementation\n---\n",
                "wrong/SKILL.md": "---\nname: other\n---\n",
                "SKILL.md": "---\nname: root\n---\n",
                "invalid/SKILL.md": "# invalid",
            }
            for path, content in fixtures.items():
                f = root / path
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_text(content, encoding="utf-8")
            (root / "alias").symlink_to(root / "sql-business-thinking", target_is_directory=True)
            (Path(outside) / "SKILL.md").write_text("---\nname: external\n---\n")
            (root / "external").symlink_to(Path(outside), target_is_directory=True)
            (root / "linked").mkdir()
            (root / "linked/SKILL.md").symlink_to(root / "sql-business-thinking/SKILL.md")
            def canonical(items):
                return [item for item in items if item["path"] == f'{item["name"]}/SKILL.md']
            baseline = discover(root)
            self.assertEqual(canonical(discover(root, top_level_only=True)), canonical(baseline))
            self.assertEqual([item["name"] for item in canonical(baseline)], ["sql-business-thinking"])
            self.assertIn("sql-business-thinking/legacy/SKILL.md", [item["path"] for item in baseline])
            read = Path.read_bytes
            observed = []
            def counted(path):
                observed.append(path.relative_to(root).as_posix())
                if "legacy" in path.parts:
                    raise PermissionError("injected unreadable archived Skill")
                return read(path)
            with patch.object(Path, "read_bytes", counted):
                with self.assertRaises(PermissionError):
                    discover(root)
                observed.clear()
                self.assertEqual(canonical(discover(root, top_level_only=True)), canonical(baseline))
            self.assertEqual(observed, ["invalid/SKILL.md", "sql-business-thinking/SKILL.md", "wrong/SKILL.md"])

    def test_no_frontmatter(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "SKILL.md").write_text("# no metadata")
            self.assertEqual(discover(Path(tmp)), [])

    def test_discovered_skill_without_executor_blocks(self):
        t = fixture()
        t["required_skills"] = ["risk-investigation"]
        cat = [{"name": "risk-investigation", "description": "risk", "source_sha256": "abc"}]
        self.assertEqual(plan(t, cat)["status"], "BLOCKED_SKILL_EXECUTOR")

    def test_missing_skill_blocks(self):
        t = fixture()
        t["required_skills"] = ["nonexistent"]
        self.assertEqual(plan(t, [])["status"], "BLOCKED_SKILL_NOT_FOUND")

    def test_missing_authorization_never_writes(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "workspace").mkdir()
            r = run(fixture(), base / "workspace", base / "run", authorize_write=False)
            self.assertEqual(r["status"], "BLOCKED")
            self.assertEqual(r["reason"], "WRITE_AUTHORIZATION_REQUIRED")
            self.assertFalse((base / "workspace/cases/risk-note.md").exists())
            self.assertTrue((base / "run/trace.jsonl").exists())

    def test_live_write_and_local_recheck(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "workspace").mkdir()
            r = run(fixture(), base / "workspace", base / "run", authorize_write=True)
            self.assertEqual(r["status"], "COMPLETED_UNVERIFIED")
            self.assertEqual(len(r["receipts"]), 2)
            self.assertTrue((base / "workspace/cases/risk-note.md").is_file())
            self.assertEqual(recheck(fixture(), base / "workspace", r)["status"], "PASS_LOCAL_RECHECK")
            self.assertEqual(r["independence"], "self-check only")

    def test_multistep_transform_does_not_confuse_old_receipt_with_current_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "workspace").mkdir()
            t = fixture("demo_replace.json")
            r = run(t, base / "workspace", base / "run", authorize_write=True)
            self.assertEqual(r["status"], "COMPLETED_UNVERIFIED")
            c = recheck(t, base / "workspace", r)
            self.assertEqual(c["status"], "PASS_LOCAL_RECHECK")
            self.assertTrue(c["receipt_integrity"][0]["superseded"])

    def test_mutating_artifact_invalidates_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "workspace").mkdir()
            t = fixture()
            r = run(t, base / "workspace", base / "run", authorize_write=True)
            (base / "workspace/cases/risk-note.md").write_text("changed")
            self.assertEqual(recheck(t, base / "workspace", r)["status"], "FAIL_LOCAL_RECHECK")

    def test_missing_needle_must_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "workspace").mkdir()
            t = fixture()
            t["actions"][1]["needle"] = "NEVER_PRESENT"
            r = run(t, base / "workspace", base / "run", authorize_write=True)
            self.assertEqual(r["status"], "FAILED")
            self.assertEqual(len(r["receipts"]), 1)

    def test_failed_acceptance_must_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "workspace").mkdir()
            t = fixture()
            t["acceptance"][1]["value"] = "NEVER_PRESENT"
            r = run(t, base / "workspace", base / "run", authorize_write=True)
            self.assertEqual((r["status"], r["reason"]), ("FAILED", "ACCEPTANCE_FAILED"))

    def test_traversal_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            for p in ["../outside", "/etc/passwd", "a/../../out", "a\\b", "./a"]:
                with self.subTest(p=p), self.assertRaises(ValueError):
                    safe_path(Path(tmp), p)

    def test_external_symlink_rejected(self):
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as outside:
            root = Path(tmp)
            (root / "escape").symlink_to(outside, target_is_directory=True)
            with self.assertRaises(ValueError):
                safe_path(root, "escape/out.txt")

    def test_unregistered_operation(self):
        t = fixture()
        t["actions"][0]["operation"] = "shell"
        with self.assertRaises(ValueError):
            validate_task(t)

    def test_forward_dependency(self):
        t = fixture()
        t["actions"][0]["depends_on"] = ["check"]
        with self.assertRaises(ValueError):
            validate_task(t)

    def test_duplicate_acceptance(self):
        t = fixture()
        t["acceptance"][1]["id"] = t["acceptance"][0]["id"]
        with self.assertRaises(ValueError):
            validate_task(t)

    def test_at_most_six_steps(self):
        t = fixture()
        t["actions"] = [{"id": str(i), "operation": "read_text", "path": "a"} for i in range(7)]
        with self.assertRaises(ValueError):
            validate_task(t)

    def test_blocked_run_cannot_recheck_as_success_even_if_file_exists(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "workspace").mkdir()
            t = fixture()
            success = run(t, base / "workspace", base / "ok", authorize_write=True)
            self.assertEqual(success["status"], "COMPLETED_UNVERIFIED")
            blocked = run(t, base / "workspace", base / "blocked", authorize_write=False)
            self.assertEqual(blocked["status"], "BLOCKED")
            check = recheck(t, base / "workspace", blocked)
            self.assertEqual(check["status"], "FAIL_LOCAL_RECHECK")
            self.assertEqual(check["reason"], "RUN_NOT_COMPLETED")

    def test_manifest_change_invalidates_execution_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "workspace").mkdir()
            t = fixture()
            result = run(t, base / "workspace", base / "run", authorize_write=True)
            changed = fixture()
            changed["goal"] = "another goal"
            with self.assertRaises(ValueError):
                recheck(changed, base / "workspace", result)

    def test_no_self_promotion(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "workspace").mkdir()
            r = run(fixture(), base / "workspace", base / "run", authorize_write=True)
            self.assertEqual(r["goal_check"], "NOT_INDEPENDENTLY_VERIFIED")
            self.assertEqual(r["status"], "COMPLETED_UNVERIFIED")

    def test_skill_task_cannot_silently_be_replaced_with_file_actions(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "workspace").mkdir()
            t = fixture()
            t["required_skills"] = ["causal-net-loop"]
            catalog = [{"name": "causal-net-loop", "description": "", "source_sha256": "abc"}]
            r = run(t, base / "workspace", base / "run", authorize_write=True, catalog=catalog)
            self.assertEqual(r["status"], "BLOCKED")
            self.assertFalse((base / "workspace/cases/risk-note.md").exists())

if __name__ == "__main__":
    unittest.main(verbosity=2)
