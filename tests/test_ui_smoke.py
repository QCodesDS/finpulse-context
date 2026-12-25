"""Pre-merge UI, PWA, DOM ID, i18n, and Producer-Consumer Payload smoke tests."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from lakehouse.serving_schema import DashboardPayloadContract, PayloadMeta

ROOT = Path(__file__).resolve().parents[1]
DASHBOARD_DIR = ROOT / "dashboard"


def test_dashboard_assets_and_manifest() -> None:
    required_files = [
        "index.html",
        "styles.css",
        "app.js",
        "manifest.json",
        "sw.js",
        "assets/icon.svg",
        "assets/icon-192.png",
        "assets/icon-512.png",
    ]
    for rel in required_files:
        assert (DASHBOARD_DIR / rel).is_file(), f"Missing dashboard asset: {rel}"

    manifest = json.loads((DASHBOARD_DIR / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["display"] == "standalone"
    assert len(manifest["icons"]) >= 3
    for icon in manifest["icons"]:
        icon_path = DASHBOARD_DIR / icon["src"].lstrip("./")
        assert icon_path.is_file(), f"Manifest icon missing on disk: {icon['src']}"


def test_all_js_dom_ids_exist_in_html() -> None:
    html = (DASHBOARD_DIR / "index.html").read_text(encoding="utf-8")
    js = (DASHBOARD_DIR / "app.js").read_text(encoding="utf-8")

    html_ids = set(re.findall(r'\bid="([^"]+)"', html))
    js_ids = set(re.findall(r'document\.getElementById\(\s*["\']([^"\']+)["\']\s*\)', js))
    # Explicitly check dynamically interpolated tab IDs (`tab-${k}`)
    js_ids.update({"tab-investor", "tab-dq", "tab-mcp"})

    missing = sorted(js_ids - html_ids)
    assert not missing, f"DOM IDs referenced in app.js missing from index.html: {missing}"


def test_all_html_i18n_keys_exist_in_vi_and_en() -> None:
    html = (DASHBOARD_DIR / "index.html").read_text(encoding="utf-8")
    js = (DASHBOARD_DIR / "app.js").read_text(encoding="utf-8")

    html_keys = set(re.findall(r'data-i18n="([^"]+)"', html))
    vi_match = re.search(
        r"const I18N = \{\s*vi:\s*\{(.*?)\n  \},\s*en:\s*\{(.*?)\n  \},\s*\};", js, re.S
    )
    assert vi_match is not None, "Could not locate I18N vi/en dictionary in dashboard/app.js"

    vi_keys = set(re.findall(r"^\s*([A-Za-z0-9_]+):", vi_match.group(1), re.M))
    en_keys = set(re.findall(r"^\s*([A-Za-z0-9_]+):", vi_match.group(2), re.M))

    missing_vi = sorted(html_keys - vi_keys)
    missing_en = sorted(html_keys - en_keys)
    assert not missing_vi, f"Missing VI translations for data-i18n keys: {missing_vi}"
    assert not missing_en, f"Missing EN translations for data-i18n keys: {missing_en}"


def test_zero_emojis_in_dashboard_ui() -> None:
    emoji_pattern = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u26FF]")
    for fname in ("index.html", "app.js"):
        text = (DASHBOARD_DIR / fname).read_text(encoding="utf-8")
        found = emoji_pattern.findall(text)
        assert not found, f"Unexpected emojis found in dashboard/{fname}: {found[:5]}"


def test_ui_payload_keys_match_serving_contract() -> None:
    js = (DASHBOARD_DIR / "app.js").read_text(encoding="utf-8")
    contract_fields = set(DashboardPayloadContract.model_fields.keys())
    meta_fields = set(PayloadMeta.model_fields.keys())

    # Direct top-level accesses: state.payload.<field>
    direct_keys = set(re.findall(r"state\.payload\.([a-z0-9_]+)", js))
    # Top-level destructuring only (exclude state.payload.meta):
    for block in re.findall(r"(?:const|let|var)\s*\{([^}]+)\}\s*=\s*state\.payload(?![.\w])", js):
        for part in block.split(","):
            key = part.strip().split(":")[0].strip()
            if key:
                direct_keys.add(key)

    assert direct_keys, "Expected app.js to reference state.payload fields"
    unknown = sorted(direct_keys - contract_fields)
    assert not unknown, f"UI accesses fields not in DashboardPayloadContract: {unknown}"

    # Also validate nested state.payload.meta.<field> and destructuring from state.payload.meta
    meta_keys = set(re.findall(r"state\.payload\.meta\.([a-z0-9_]+)", js))
    for block in re.findall(
        r"(?:const|let|var)\s*\{([^}]+)\}\s*=\s*state\.payload\.meta(?![.\w])", js
    ):
        for part in block.split(","):
            key = part.strip().split(":")[0].strip()
            if key:
                meta_keys.add(key)

    assert meta_keys, "Expected app.js to reference state.payload.meta fields"
    unknown_meta = sorted(meta_keys - meta_fields)
    assert not unknown_meta, f"UI accesses fields not in PayloadMeta: {unknown_meta}"


def test_js_syntax_with_node() -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node.js not installed in local environment")

    for script in ("app.js", "sw.js"):
        res = subprocess.run(
            [node, "--check", str(DASHBOARD_DIR / script)],
            capture_output=True,
            text=True,
            check=False,
        )
        assert res.returncode == 0, f"JS syntax error in {script}:\n{res.stderr}"
