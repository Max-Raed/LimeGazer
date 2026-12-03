"""Automated verification tests for the LimeGazer LimeSurvey theme and scripts."""

from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent

FORBIDDEN_AUTHOR_TOKENS = (
    "colley",
    "raedler",
    "rädler",
    "jansen",
    "hartwig",
    "rukzio",
)


def test_config_xml_valid_and_files_exist() -> None:
    cfg_path = REPO_ROOT / "config.xml"
    assert cfg_path.exists()
    root = ET.parse(cfg_path).getroot()
    assert root.tag == "config"
    assert root.findtext("./metadata/name") == "fruity_webgazer"
    assert root.findtext("./metadata/extends") == "fruity"

    js_adds = [el.text.strip() for el in root.findall("./files/js/add") if el.text]
    assert "./files/webgazer.js" in js_adds
    for rel in js_adds:
        assert (REPO_ROOT / rel).exists(), f"Missing JS asset referenced in config.xml: {rel}"

    logo = root.findtext("./options/brandlogofile")
    assert logo is not None and (REPO_ROOT / logo).exists()


def test_fruity_webgazer_zip_installable() -> None:
    zip_path = REPO_ROOT / "fruity_webgazer.zip"
    assert zip_path.exists(), "fruity_webgazer.zip package is missing"
    # Keep theme archive compact (<5 MB) so default PHP upload_max_filesize accepts it
    assert zip_path.stat().st_size < 5 * 1024 * 1024

    with zipfile.ZipFile(zip_path, "r") as zf:
        assert zf.testzip() is None
        names = set(zf.namelist())
        required = {
            "config.xml",
            "files/webgazer.js",
            "files/logo.png",
            "views/subviews/header/head.twig",
            "views/subviews/survey/group.twig",
        }
        assert required.issubset(names)
        assert "files/webgazer.js.map" not in names


def test_twig_templates_clean_and_no_broken_quotes() -> None:
    head_txt = (REPO_ROOT / "views/subviews/header/head.twig").read_text(encoding="utf-8")
    group_txt = (REPO_ROOT / "views/subviews/survey/group.twig").read_text(encoding="utf-8")

    # Verify the previous unclosed script src quote and undefined GazeData bugs are gone
    assert 'src="./files/webgazer.js >' not in head_txt
    assert "GazeData." not in group_txt
    assert head_txt.count("<script") == head_txt.count("</script>")
    assert group_txt.count("<script") == group_txt.count("</script>")


@pytest.mark.parametrize(
    "rel_path",
    [
        "views/subviews/header/head.twig",
        "views/subviews/survey/group.twig",
        "Code-For-Embedded-Videos/Embedded.html",
        "README.md",
        "calibration/readme.md",
        "firebase/readme.md",
    ],
)
def test_inline_javascript_blocks_parse_with_node(rel_path: str) -> None:
    node_bin = shutil.which("node")
    if node_bin is None:
        pytest.skip("Node.js not available in PATH")

    text = (REPO_ROOT / rel_path).read_text(encoding="utf-8")
    snippets: list[str] = []

    # Extract <script ...>...</script> blocks without external src= attributes
    for m in re.finditer(
        r"<script(?P<attrs>[^>]*)>(?P<code>.*?)</script>", text, flags=re.DOTALL | re.IGNORECASE
    ):
        attrs = m.group("attrs")
        code = m.group("code").strip()
        if "src=" in attrs.lower() or not code:
            continue
        # Skip Twig template expressions if present inside JS
        if "{{" in code or "{%" in code:
            continue
        snippets.append(code)

    # Extract ```javascript fenced blocks in Markdown files
    if rel_path.lower().endswith(".md"):
        for m in re.finditer(
            r"```javascript\s*(?P<code>.*?)```", text, flags=re.DOTALL | re.IGNORECASE
        ):
            code = m.group("code").strip()
            if code:
                snippets.append(code)

    assert snippets, f"Expected at least one JS snippet in {rel_path}"

    with tempfile.TemporaryDirectory() as tmp:
        for idx, snippet in enumerate(snippets):
            js_file = Path(tmp) / f"snippet_{idx}.js"
            js_file.write_text(snippet, encoding="utf-8")
            proc = subprocess.run(
                [node_bin, "--check", str(js_file)],
                check=False,
                capture_output=True,
                text=True,
            )
            assert proc.returncode == 0, f"JS syntax error in {rel_path} [#{idx}]:\n{proc.stderr}"


@pytest.mark.parametrize(
    "md_rel",
    [
        "README.md",
        "calibration/readme.md",
        "firebase/readme.md",
        "Code-For-Embedded-Videos/README.md",
    ],
)
def test_markdown_local_links_and_images_exist(md_rel: str) -> None:
    md_path = REPO_ROOT / md_rel
    content = md_path.read_text(encoding="utf-8")
    for m in re.finditer(r"!?\[[^\]]*\]\(([^)]+)\)", content):
        target = m.group(1).strip()
        if target.startswith(("http://", "https://", "#", "mailto:")):
            continue
        resolved = (md_path.parent / target).resolve()
        assert resolved.exists(), f"Broken relative link '{target}' in {md_rel}"


def test_double_blind_anonymity() -> None:
    skip_dirs = {".git", "__pycache__", ".pytest_cache", ".ruff_cache"}
    text_exts = {".md", ".xml", ".twig", ".html", ".toml", ".yml", ".yaml", ".py", ""}
    for p in REPO_ROOT.rglob("*"):
        if any(part in skip_dirs for part in p.parts) or not p.is_file():
            continue
        if p == Path(__file__).resolve():
            continue
        if p.suffix.lower() not in text_exts and p.name != "LICENSE":
            continue
        if p.stat().st_size > 1_000_000:
            continue
        low = p.read_text(encoding="utf-8", errors="ignore").lower()
        for tok in FORBIDDEN_AUTHOR_TOKENS:
            assert tok not in low, f"Author token '{tok}' found in {p.relative_to(REPO_ROOT)}"
