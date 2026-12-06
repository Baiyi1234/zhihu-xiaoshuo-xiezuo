"""Offline regression and CLI coverage for the packaged skill."""

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

from common import InputError, object_json, write_json
from document import parse, read_source, sentences
from deviations import locate
from extract_style import fingerprint
from incremental_check import changes
from metrics import DISTRIBUTIONS, FEATURES, measure
from mix_profiles import mix
from overlap import scan_overlap, sketches, topic_comparison
from profile_model import build, load_profile
from scoring import manuscript_report
from validate_revision import validate

PROFILE = ROOT / "profiles" / "style_profile.json"
FIXTURES = ROOT / "tests" / "fixtures"
DEMO = ROOT / "tests" / "demo"
PUBLIC_TOOLS = (
    "extract_style.py", "build_profile.py", "compare_style.py", "detect_deviation.py",
    "incremental_check.py", "validate_revision.py", "manage_versions.py", "mix_profiles.py",
)


def cli(script, *args, expected=0):
    result = subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, args)], cwd=ROOT,
                            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8"},
                            capture_output=True, encoding="utf-8")
    if result.returncode != expected:
        raise AssertionError(f"{script}: expected {expected}, got {result.returncode}\n{result.stdout}\n{result.stderr}")
    return result


class FeaturesTest(unittest.TestCase):
    def test_exact_chinese_counts(self):
        doc = parse("# 一章\n\n甲说：“你来吗？”\n\n乙答：“来了！”\n\n风停了。\n")
        result = measure(doc.paragraphs)
        self.assertEqual(result.support["chars"], 12)
        self.assertEqual(result.features["han_count"], 12)
        self.assertEqual(result.features["sent_count"], 3)
        self.assertEqual(result.features["sentence_mean"], 4)
        self.assertEqual(result.features["sentence_median"], 4)
        self.assertAlmostEqual(result.features["sentence_std"], 0.816497)
        self.assertEqual(result.features["single_sentence_para_share"], 1)
        self.assertEqual(result.features["dialogue_turns"], 2)
        self.assertEqual(result.features["dialogue_char_count"], 5)
        self.assertAlmostEqual(result.features["punct_question"], 1000 / 12, places=5)
        self.assertAlmostEqual(result.features["punct_exclamation"], 1000 / 12, places=5)
        self.assertAlmostEqual(result.features["punct_period"], 1000 / 12, places=5)
        self.assertEqual(result.distributions["sentence_length"], {"short": 3})
        self.assertEqual(result.distributions["dialogue_modal"], {"吗": 1})
        self.assertEqual(result.channels["narration"]["support"]["chars"], 7)

    def test_registered_features_match_actual_measurements(self):
        result = measure(parse("公交在巷口停下。\n天气很好，试试看。").paragraphs)
        self.assertEqual(set(result.features), set(FEATURES))
        self.assertEqual(set(result.distributions), set(DISTRIBUTIONS))
        self.assertGreaterEqual(len(FEATURES), 100)
        self.assertIsNone(result.features["dialogue_mean"])
        self.assertEqual(result.features["dialogue_share"], 0)

    def test_markdown_structure_and_source_offsets(self):
        doc = parse("---\ntitle: 不入正文\n---\n# 第一章\n\n  甲在门口。\n### 场景二\n\n“你好。”\n\n## 第二章\n\n乙没回来。\n")
        self.assertEqual([row.text for row in doc.paragraphs], ["甲在门口。", "“你好。”", "乙没回来。"])
        self.assertEqual([row.line for row in doc.paragraphs], [6, 9, 13])
        self.assertEqual(len({row.chapter for row in doc.paragraphs}), 2)
        self.assertEqual(len({row.scene for row in doc.paragraphs}), 3)
        for row in doc.paragraphs:
            self.assertEqual(doc.text[row.start:row.end], row.text)
        self.assertEqual(len(sentences("她花了3.5元。后来又来过。")), 2)

    def test_work_docx_and_utf8_bom(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "用户 文档.docx"
            with ZipFile(path, "w") as archive:
                archive.writestr("word/document.xml", """<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>篇名</w:t></w:r></w:p><w:p><w:r><w:t>有人推门。</w:t></w:r></w:p></w:body></w:document>""")
            txt = Path(directory) / "中文.txt"
            txt.write_text("有人推门。", encoding="utf-8-sig")
            self.assertEqual(parse(read_source(path)).paragraphs[0].text, read_source(txt))
            out = Path(directory) / "批量结果"
            cli("extract_style.py", "--input", directory, "--output", out)
            self.assertEqual(len(list(out.glob("*.json"))), 2)

    def test_dialogue_across_lines_and_quoted_label(self):
        doc = parse('“这台机器早就拆了。\n你先别开灯。”\n\n我在牌子上看见了“暂停”两个字。')
        result = measure(doc.paragraphs)
        self.assertEqual(result.features["dialogue_turns"], 1)
        self.assertEqual(result.support["dialogue_chars"], 13)
        self.assertEqual(result.features["dialogue_standalone_share"], 0.666667)

    def test_moved_and_edited_paragraph_ids(self):
        one = parse("第一个人走了。\n第二个人到了。\n第三个人推门。")
        two = parse("第三个人推门。\n第一个人走了。\n第二个人晚到了。\n第四个人在等。",
                    one.layout()["paragraphs"], one.next_id)
        before = {row.text: row.id for row in one.paragraphs}
        after = {row.text: row.id for row in two.paragraphs}
        self.assertEqual(after["第三个人推门。"], before["第三个人推门。"])
        self.assertEqual(after["第一个人走了。"], before["第一个人走了。"])
        self.assertEqual(len(set(after.values())), 4)
        self.assertIn(after["第四个人在等。"], changes(one.layout()["paragraphs"], two.layout()["paragraphs"])["added"])


class ProfilesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reference = load_profile(PROFILE)

    def test_short_text_does_not_get_composite_score(self):
        report = manuscript_report(parse("他没来。"), self.reference)
        self.assertEqual(report["language"]["index"]["status"], "insufficient")
        self.assertIsNone(report["language"]["index"]["score"])

    def test_distinguish_three_styles_on_independent_texts(self):
        scores = {}
        for label, source in {
            "市井原创": DEMO / "write" / "final.md",
            "抒情": FIXTURES / "references" / "distinct" / "抒情.md",
            "纪实": FIXTURES / "references" / "distinct" / "纪实.md",
        }.items():
            report = manuscript_report(parse(read_source(source)), self.reference)
            scores[label] = report["language"]["index"]["score"]
        self.assertGreater(scores["市井原创"], scores["抒情"] + 20)
        self.assertGreater(scores["市井原创"], scores["纪实"] + 20)
        self.assertNotEqual(scores["抒情"], scores["纪实"])

    def test_source_aggregation_and_editors_evidence(self):
        items = [fingerprint(parse(read_source(path)), path.name) for path in
                 sorted((FIXTURES / "references/conversational").glob("*.md"))]
        analysis = object_json(DEMO / "learn" / "semantic.json")
        profile = build([*items, items[0]], analysis)
        self.assertEqual(profile["source_count"], 3)
        self.assertEqual(len(profile["confidence"]["semantic_dimensions"]), 5)
        self.assertTrue(profile["confidence"]["provisional"])
        self.assertIn("p90", profile["feature_distributions"]["numeric"]["sentence_mean"])
        self.assertEqual(profile["semantic_features"][0]["coverage"]["observed_sources"], 2)
        self.assertNotIn("character_trigrams", profile["feature_distributions"]["categorical"])
        analysis["semantic_features"][0]["evidence"][0]["source_id"] = "inexistent"
        with self.assertRaises(InputError):
            build(items, analysis)

    def test_topic_similarity_and_literal_overlap_use_separate_data(self):
        source = parse("阿陈提着旧箱子绕到河埠边准备把湿麻绳拿回店里晾干。回去路上又撞见邮差。")
        candidate = parse("阿陈提着旧箱子，绕到河埠边准备把湿麻绳拿回店里晾干！另外一件事他还没说。")
        target = sketches(source, ["阿陈", "河埠"])
        literal = scan_overlap(candidate, {"ref": target})
        content = topic_comparison(sketches(candidate, ["阿陈", "河埠"]), target)
        self.assertGreaterEqual(literal["longest_run"], 20)
        self.assertGreater(content["weighted_jaccard"], 0.3)
        self.assertEqual(topic_comparison(sketches(candidate), target)["status"], "incompatible_topic_filters")

    def test_mixing_picks_and_creative_range_provenance(self):
        path = FIXTURES / "references/distinct/纪实.md"
        procedural = build([fingerprint(parse(read_source(path)), path.name)], name="纪实")
        combination = mix([self.reference, procedural], [2, 1], {
            "objective_dimensions": {"dialogue": 1, "time_density": 2},
            "semantic_dimensions": {"narrator": 1},
            "creative_ranges": {"sentence_mean": {"low": 6, "high": 25, "reason": "节奏允许口语与长动作"}},
        }, name="组合档案")
        self.assertEqual(combination["source_count"], 4)
        self.assertEqual(combination["mix"]["objective_picks"]["time_density"], procedural["profile_id"])
        self.assertEqual(combination["mix"]["creative_adjustments"]["sentence_mean"]["chosen_interval"], [6, 25])
        self.assertEqual(combination["feature_distributions"]["numeric"]["sentence_mean"]["high"], 25)
        self.assertNotEqual(combination["profile_id"], self.reference["profile_id"])


class RevisionTest(unittest.TestCase):
    def test_long_sentence_is_anchored_and_recomputed(self):
        source = parse(read_source(FIXTURES / "rewrite-source.md"))
        profile = load_profile(PROFILE)
        report = locate(source, profile, full=True)
        long = next(task for task in report["tasks"] if task["observed_feature"]["feature_id"] == "sentence_max")
        previous = source.paragraphs[0]
        self.assertEqual(previous.id, long["paragraph_id"])
        self.assertEqual(source.text[slice(*long["range"])], long["original_text"])
        after = parse(read_source(DEMO / "rewrite/final.md"), source.layout()["paragraphs"], source.next_id)
        result = validate(source, after, profile, report, [long["task_id"]])
        self.assertEqual(result["decision"], "needs_editor")
        self.assertTrue(result["language"]["selected_tasks"][0]["improved"])

    def test_semantic_tasks_require_current_anchor(self):
        source = parse("第一个问题一直摆在那个地方。我去问了他。\n\n这回我听见他说了实话。")
        row = source.paragraphs[0]
        task = {**row.locator(), "document_version": source.version, "deviation_type": "editor_scope",
                "severity": "review", "observation": "反复解释视角", "revision_instruction": "删除反复的解释",
                "acceptance_criteria": "保留他做了什么"}
        profile = load_profile(PROFILE)
        self.assertEqual(locate(source, profile, editor_tasks=[task])["tasks"][0]["deviation_type"], "editor_scope")
        task["document_version"] = "0" * 64
        with self.assertRaises(InputError):
            locate(source, profile, editor_tasks=[task])

    def test_real_draft_evidence_and_factual_rejection(self):
        learned = load_profile(PROFILE)
        first = object_json(DEMO / "write/reports/01-scene-one.json")
        later = object_json(DEMO / "write/reports/02-scene-two.json")
        final = object_json(DEMO / "write/reports/03-full.json")
        self.assertEqual(first["checked_fingerprint"]["support"]["chars"], 500)
        self.assertGreaterEqual(len(later["delta"]["added"]), 10)
        self.assertLess(len(later["checked_paragraph_ids"]), len(later["layout"]["paragraphs"]))
        self.assertEqual(final["full_comparison"]["support"]["chars"], 1011)
        self.assertEqual(final["full_comparison"]["literal_overlap"]["longest_run"], 0)
        self.assertEqual(parse(read_source(DEMO / "write/final.md")).version, final["document_version"])
        original = parse(read_source(DEMO / "rewrite/final.md"))
        rejected = object_json(DEMO / "rewrite/reports/02-rejected-validation.json")
        bad_input = DEMO / "rewrite/versions" / f"v-{rejected['after_version']}.md"
        recomputed = validate(original, parse(read_source(bad_input)), learned, protected=object_json(DEMO / "rewrite/preserve.json"))
        self.assertEqual(recomputed["decision"], "reject")
        self.assertEqual(recomputed["preservation"]["missing_exact_phrases"], ["搪瓷饭盒"])
        self.assertGreaterEqual(recomputed["originality"]["after"]["longest_run"], 28)

    def test_cli_resume_patch_rollback_and_zip(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            root = base / "写作 空格"
            cli("manage_versions.py", "--session", root, "init", "--mode", "REWRITE", "--source", FIXTURES / "rewrite-source.md",
                "--profile", PROFILE)
            current, state = root / "current.md", root / "session_state.json"
            self.assertEqual(object_json(root / "preserve.json"), {"must_include": [], "plot_facts": []})
            output = root / "reports" / "step-1.json"
            cli("incremental_check.py", "--input", current, "--profile", root / "style_profile.json",
                "--state", state, "--output", output, "--chapter-complete", "latest")
            report = object_json(output)
            row = report["layout"]["paragraphs"][0]
            old_hash = report["document_version"]
            args = {"document_version": old_hash, "edits": [{**row, "replacement": "店门口有推车。\n\n司机叫我快点。"}]}
            patch_path = root / "revisions" / "1.json"
            write_json(patch_path, args)
            patched = json.loads(cli("manage_versions.py", "--session", root, "apply", "--edits", patch_path).stdout)
            self.assertNotEqual(patched["after_version"], old_hash)
            cli("manage_versions.py", "--session", root, "apply", "--edits", patch_path, expected=2)
            self.assertTrue(json.loads(cli("manage_versions.py", "--session", root, "status").stdout)["needs_recheck"])
            cli("manage_versions.py", "--session", root, "rollback", "--version", old_hash,
                "--expect-version", patched["after_version"])
            self.assertEqual((root / "original.md").read_bytes(), current.read_bytes())
            zip_path = base / "resume.zip"
            cli("manage_versions.py", "--session", root, "export", "--output", zip_path)
            moved = base / "moved"
            with ZipFile(zip_path) as archive:
                self.assertNotIn(f"{root.name}/.style-dna.lock", archive.namelist())
                archive.extractall(moved)
            copied = moved / root.name
            state_after = json.loads(cli("manage_versions.py", "--session", copied, "status").stdout)
            self.assertEqual(state_after["completed_chapters"], ["c001"])
            self.assertFalse(state_after["needs_recheck"])
            with (copied / "current.md").open("a", encoding="utf-8") as handle:
                handle.write("\n## 后来\n\n后来车停在桥边。\n")
            persisted = copied / "reports" / "new.json"
            cli("incremental_check.py", "--input", copied / "current.md", "--profile", copied / "style_profile.json",
                "--state", copied / "session_state.json", "--output", persisted)
            changes_after = object_json(persisted)["delta"]
            self.assertEqual(len(changes_after["added"]), 1)
            self.assertEqual(changes_after["edited"], [])


class CompatibilityTest(unittest.TestCase):
    def test_links_and_manifest(self):
        entry = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertRegex(entry, r"(?m)^name: novel-style-dna$")
        self.assertRegex(entry, r"(?m)^description: .{10,1024}$")
        self.assertLess(len(entry.splitlines()), 500)
        for path in [ROOT / "SKILL.md", ROOT / "README.md", *(ROOT / "references").glob("*.md")]:
            content = path.read_text(encoding="utf-8")
            for link in re.findall(r"\]\(([^)]+)\)", content):
                if not link.startswith(("http:", "https:", "#")):
                    self.assertTrue((path.parent / link).exists(), f"{path.name}: missing {link}")

    def test_cli_help(self):
        for tool in PUBLIC_TOOLS:
            with self.subTest(tool=tool):
                self.assertIn("usage:", cli(tool, "--help").stdout)

    def test_input_collision_and_missing_path_exit_cleanly(self):
        with tempfile.TemporaryDirectory() as directory:
            missing = Path(directory) / " missing.md"
            failure = cli("extract_style.py", "--input", missing, "--output", Path(directory) / "out.json", expected=2)
            self.assertNotIn("Traceback", failure.stderr)
            source = FIXTURES / "rewrite-source.md"
            failure = cli("compare_style.py", "--input", source, "--profile", PROFILE, "--output", source, expected=2)
            self.assertNotIn("Traceback", failure.stderr)

    def test_generated_fingerprint_profile_and_compare_entrypoints(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            fps = base / "fp"
            cli("extract_style.py", "--input", FIXTURES / "references/conversational", "--output", fps, "--layout")
            output = base / "profile" / "style_profile.json"
            cli("build_profile.py", "--input", fps, "--semantic-analysis", DEMO / "learn" / "semantic.json",
                "--preferences", DEMO / "learn" / "preferences.json", "--output", output)
            self.assertEqual(load_profile(output), load_profile(PROFILE))
            for guide in ("style_summary.md", "learning_report.md", "writing_rules.md", "revision_rules.md"):
                self.assertTrue((output.parent / guide).is_file())
            pairwise = base / "compare.json"
            cli("compare_style.py", "--input", FIXTURES / "references/distinct", "--output", pairwise)
            comparison = object_json(pairwise)
            self.assertEqual(len(comparison["pairs"]), 1)
            self.assertIsNotNone(comparison["pairs"][0]["symmetric_language_index"])
            second_fp, second_profile = base / "second.json", base / "second" / "style_profile.json"
            cli("extract_style.py", "--input", FIXTURES / "references/distinct/纪实.md", "--output", second_fp)
            cli("build_profile.py", "--input", second_fp, "--output", second_profile)
            mixed = base / "mixed" / "style_profile.json"
            cli("mix_profiles.py", "--profiles", output, second_profile, "--weights", "3", "1", "--output", mixed)
            self.assertEqual(load_profile(mixed)["source_count"], 4)
            pair_profiles = base / "profile-pairs.json"
            cli("compare_style.py", "--profiles", output, mixed, "--output", pair_profiles)
            self.assertEqual(len(object_json(pair_profiles)["pairs"]), 1)

    def test_json_schemas(self):
        try:
            import jsonschema
        except ImportError:
            self.skipTest("jsonschema 只用于开发期离线模式/schema 交叉验收")
        assets = ROOT / "assets"
        for schema in assets.glob("*.schema.json"):
            jsonschema.Draft202012Validator.check_schema(object_json(schema))
        jsonschema.validate(object_json(PROFILE), object_json(assets / "style_profile.schema.json"))
        jsonschema.validate(object_json(DEMO / "learn" / "semantic.json"), object_json(assets / "semantic-analysis.schema.json"))
        for folder in ("write", "rewrite"):
            jsonschema.validate(object_json(DEMO / folder / "session_state.json"), object_json(assets / "session_state.schema.json"))
            for report in (DEMO / folder / "reports").glob("*.json"):
                payload = object_json(report)
                if "kind" in payload:
                    jsonschema.validate(payload, object_json(assets / "reports.schema.json"))


if __name__ == "__main__":
    unittest.main()
