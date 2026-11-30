import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("release_needed", Path(__file__).with_name("release.py"))
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)

SINCE = "a" * 40


def test_a_docs_only_push_needs_no_release():
    assert release.decide("push", SINCE, []) == (False, "nothing that runs changed since aaaaaaa")


def test_a_change_to_what_runs_releases_and_names_it():
    needed, reason = release.decide("push", SINCE, ["deploy/docker-stack.yml"])
    assert needed and "deploy/docker-stack.yml" in reason


@pytest.mark.parametrize(("event", "since"), [("workflow_dispatch", SINCE), ("push", None)])
def test_a_manual_run_or_no_earlier_release_always_releases(event, since):
    assert release.decide(event, since, [])[0] is True


def test_many_changes_are_summarised():
    assert release.decide("push", SINCE, [f"f{n}" for n in range(8)])[1].endswith("and 3 more")


def test_pathspecs_skip_comments_and_need_one():
    assert release.pathspecs("apps/\n# the stack\ndeploy/\n\n") == ["apps/", "deploy/"]
    with pytest.raises(ValueError):
        release.pathspecs("# nothing\n")


def test_main_compares_the_paths_with_the_latest_release_commit(tmp_path, monkeypatch):
    def git(*args):
        release.subprocess.run(["git", "-C", str(tmp_path), *args], check=True, capture_output=True)

    git("init", "-q")
    git("config", "user.email", "t@example.com")
    git("config", "user.name", "t")
    git("config", "commit.gpgsign", "false")
    (tmp_path / "deploy").mkdir()
    (tmp_path / "deploy/stack.yml").write_text("a\n")
    (tmp_path / "README.md").write_text("a\n")
    git("add", ".")
    git("commit", "-qm", "released")
    git("tag", "repo-aaaaaaa")
    since = release.subprocess.run(["git", "-C", str(tmp_path), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(release, "latest_release_commit", lambda repository: since)
    out = tmp_path / "out"
    monkeypatch.setenv("GITHUB_OUTPUT", str(out))
    monkeypatch.setenv("GITHUB_REPOSITORY", "hashikome/repo")
    monkeypatch.setenv("GITHUB_EVENT_NAME", "push")
    monkeypatch.setenv("PATHS", "deploy/\n:(exclude)deploy/*.md\n")

    (tmp_path / "README.md").write_text("b\n")
    (tmp_path / "deploy/notes.md").write_text("b\n")
    git("add", ".")
    git("commit", "-qm", "docs")
    release.main()
    assert out.read_text() == "needed=false\n"

    (tmp_path / "deploy/stack.yml").write_text("b\n")
    git("commit", "-qam", "stack")
    release.main()
    assert out.read_text().endswith("needed=true\n")
