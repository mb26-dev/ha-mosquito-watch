"""The release version is the same everywhere: manifest, card source, built card, badge, README and CHANGELOG."""

import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]


def manifest_version():
    return json.loads((ROOT / "custom_components/dengue_watch/manifest.json").read_text())["version"]


def card_version(path):
    m = re.search(r'const MW_VERSION = "([^"]+)";', (ROOT / path).read_text())
    assert m, f"MW_VERSION not found in {path}"
    return m.group(1)


def test_card_source_matches_manifest():
    assert card_version("frontend_src/card.src.js") == manifest_version()


def test_built_card_matches_manifest():
    assert card_version("custom_components/dengue_watch/frontend/mosquito-watch-card.js") == manifest_version()


def test_release_badge_matches_manifest():
    svg = (ROOT / ".github/badge-release.svg").read_text()
    m = re.search(r'aria-label="release: v([^"]+)"', svg)
    assert m, "release badge has no version"
    assert m.group(1) == manifest_version()
    assert svg.count(f">v{manifest_version()}<") == 2


def test_readme_badge_alt_matches_manifest():
    readme = (ROOT / "README.md").read_text()
    alts = re.findall(r'alt="Release v([^"]+)"', readme)
    assert alts == [manifest_version()], alts


def test_changelog_top_version_matches_manifest():
    for line in (ROOT / "CHANGELOG.md").read_text().splitlines():
        if line.startswith("## "):
            m = re.match(r"## (\S+) - (\d{4}-\d{2}-\d{2}|unreleased)$", line)
            assert m, f"unexpected CHANGELOG heading: {line}"
            assert m.group(1) == manifest_version()
            return
    raise AssertionError("no version in CHANGELOG")


if __name__ == "__main__":
    fails = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print("ok  ", name)
            except AssertionError as err:
                fails += 1
                print("FAIL", name, err)
    sys.exit(1 if fails else 0)
