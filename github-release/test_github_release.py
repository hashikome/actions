import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("release", Path(__file__).with_name("release.py"))
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)
DIGEST = "sha256:" + "a" * 64


def test_images_by_digest_from_the_own_repository():
    found = release.parse(f"SOKO_IMAGE=ghcr.io/hashikome/soko/api@{DIGEST}\n\nSOKO_WEB_IMAGE=ghcr.io/hashikome/soko/web@{DIGEST}\n", "soko")
    assert set(found) == {"SOKO_IMAGE", "SOKO_WEB_IMAGE"}


@pytest.mark.parametrize("line", [
    "SOKO_IMAGE=ghcr.io/hashikome/soko/api:latest",
    f"SOKO_IMAGE=ghcr.io/hashikome/ntumie/api@{DIGEST}",
    f"soko=ghcr.io/hashikome/soko/api@{DIGEST}",
    "",
])
def test_anything_else_is_refused(line):
    with pytest.raises(ValueError):
        release.parse(line, "soko")


def test_a_name_given_twice_is_refused():
    line = f"SOKO_IMAGE=ghcr.io/hashikome/soko/api@{DIGEST}"
    with pytest.raises(ValueError):
        release.parse(f"{line}\n{line}", "soko")


def test_the_tag_is_repository_and_short_commit():
    assert release.tag("handbook", "ec0829d" + "0" * 33) == "handbook-ec0829d"
    with pytest.raises(ValueError):
        release.tag("handbook", "main")


def test_a_tag_before_the_digest_is_dropped():
    found = release.parse(f"SOKO_IMAGE=ghcr.io/hashikome/soko/api:{'b' * 40}@{DIGEST}", "soko")
    assert found["SOKO_IMAGE"] == f"ghcr.io/hashikome/soko/api@{DIGEST}"
