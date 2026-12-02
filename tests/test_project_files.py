"""Public template consistency; does not inspect personal config or article state."""

import json
from pathlib import Path
import re
import shutil
import subprocess
import unittest


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/feishu-wechat-knowledge"
INTEGRATION = ROOT / "integrations/windows-codex"
STATUS_EXAMPLE = SKILL / "assets/article-status.example.json"
PUBLIC_DOCS = [
    ROOT / "README.md", ROOT / "AGENTS.md",
    ROOT / "docs/windows-setup.md", ROOT / "docs/security.md",
    SKILL / "SKILL.md", SKILL / "references/migration-and-cleanup.md",
]


class ProjectFileTests(unittest.TestCase):
    def test_local_document_links_exist(self):
        for document in PUBLIC_DOCS:
            text = document.read_text(encoding="utf-8")
            for link in re.findall(r"\]\(([^)]+)\)", text):
                if "://" in link or link.startswith("#"):
                    continue
                target = link.split("#", 1)[0]
                self.assertTrue((document.parent / target).exists(),
                                f"Broken local link in {document.relative_to(ROOT)}: {target}")

    def test_skill_links_stay_inside_the_installable_directory(self):
        for document in [SKILL / "SKILL.md", *sorted((SKILL / "references").glob("*.md"))]:
            text = document.read_text(encoding="utf-8")
            for link in re.findall(r"\]\(([^)]+)\)", text):
                if "://" in link or link.startswith("#"):
                    continue
                target = (document.parent / link.split("#", 1)[0]).resolve()
                self.assertTrue(target.is_relative_to(SKILL), f"Link escapes skill: {link}")
                self.assertTrue(target.exists(), f"Missing bundled resource: {link}")
        self.assertRegex((SKILL / "SKILL.md").read_text(encoding="utf-8"),
                         rf"(?m)^name: {re.escape(SKILL.name)}$")

    def test_mit_license_and_package_metadata_agree(self):
        license_text = (ROOT / "LICENSE").read_text(encoding="utf-8")
        self.assertTrue(license_text.startswith("MIT License\n"))
        self.assertIn("Copyright (c)", license_text)
        self.assertEqual((SKILL / "LICENSE").read_text(encoding="utf-8"), license_text)
        self.assertIn("Permission is hereby granted, free of charge", license_text)
        self.assertIn('THE SOFTWARE IS PROVIDED "AS IS"', license_text)
        for filename in ("package.json", "package-lock.json"):
            metadata = json.loads((INTEGRATION / filename).read_text(encoding="utf-8"))
            root_package = metadata["packages"][""] if filename == "package-lock.json" else metadata
            self.assertEqual(root_package["license"], "MIT", filename)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("[MIT License](LICENSE)", readme)
        self.assertIn("第三方依赖遵循各自许可证", readme)

    def test_status_example_is_empty_and_not_premarked_successful(self):
        example = json.loads(STATUS_EXAMPLE.read_text(encoding="utf-8"))
        self.assertEqual(example["index"]["document_url"], "")
        self.assertEqual(example["articles"], [])
        self.assertNotIn("status", example["index"])

    def test_public_examples_do_not_pin_personal_resources(self):
        examples = [INTEGRATION / "config.conf.example", INTEGRATION / "codex-config.toml.example",
                    STATUS_EXAMPLE]
        for document in PUBLIC_DOCS + examples:
            text = document.read_text(encoding="utf-8")
            self.assertNotRegex(text, r"https://[\w.-]+\.feishu\.cn/(?:wiki|docx)/[A-Za-z0-9]{15,}")
            self.assertNotRegex(text, r"[A-Za-z]:[/\\](?:Users|Desktop)[/\\]")
        config = (INTEGRATION / "config.conf.example").read_text(encoding="utf-8")
        self.assertIn("APP_ID=cli_your_app_id", config)
        self.assertIn("APP_SECRET=your_app_secret", config)

    @unittest.skipUnless(shutil.which("git") and (ROOT / ".git").exists(), "requires a Git checkout")
    def test_personal_files_are_ignored_even_if_index_needs_manual_cleanup(self):
        for relative in (
            "config.conf", "article-status.json", ".codex/config.toml", ".runtime/test.txt", "TODO.md",
            ".agents/skills/feishu-wechat-knowledge/SKILL.md",
            "integrations/windows-codex/node_modules/example/index.js",
        ):
            result = subprocess.run([shutil.which("git"), "check-ignore", "--no-index", relative],
                                    cwd=ROOT, capture_output=True, timeout=10)
            self.assertEqual(result.returncode, 0, f"Missing ignore rule: {relative}")
