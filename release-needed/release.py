"""Whether this push needs a release: only when what runs changed since the latest release.

A push that changes only docs or plans still runs the product's checks, but builds and records nothing,
so the deploy agent restarts nothing. "What runs" is the product's own list of pathspecs (what its
images are built from, its stack and release files, its workflow). Compared with the latest release's
commit, not the previous push, so a push after a failed or skipped release still releases what that
one carried. A manual run, or a repository with no release yet, always releases.
"""

import os
import subprocess
import sys


def decide(event, since, changed):
    """(needed, reason) from the event name, the latest release's commit (None if there is none or it
    can't be read) and the changed paths since it."""
    if event == "workflow_dispatch":
        return True, "a manual run always releases"
    if since is None:
        return True, "no earlier release to compare with"
    if changed:
        shown = ", ".join(changed[:5]) + (f" and {len(changed) - 5} more" if len(changed) > 5 else "")
        return True, f"changed since {since[:7]}: {shown}"
    return False, f"nothing that runs changed since {since[:7]}"


def pathspecs(text):
    found = [line.strip() for line in text.splitlines() if line.strip() and not line.strip().startswith("#")]
    if not found:
        raise ValueError("No paths given.")
    return found


def run(*args):
    result = subprocess.run(args, capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else None


def latest_release_commit(repository):
    tag = run("gh", "api", f"repos/{repository}/releases/latest", "--jq", ".tag_name")
    return run("git", "rev-parse", "--verify", "--quiet", f"refs/tags/{tag}^{{commit}}") if tag else None


def main():
    paths = pathspecs(os.environ["PATHS"])
    event = os.environ.get("GITHUB_EVENT_NAME", "")
    since = None if event == "workflow_dispatch" else latest_release_commit(os.environ["GITHUB_REPOSITORY"])
    changed = []
    if since:
        diff = run("git", "diff", "--name-only", since, "HEAD", "--", *paths)
        if diff is None:
            since = None  # can't compare (a shallow checkout): release rather than guess
        else:
            changed = diff.splitlines()
    needed, reason = decide(event, since, changed)
    with open(os.environ["GITHUB_OUTPUT"], "a") as out:
        out.write(f"needed={'true' if needed else 'false'}\n")
    with open(os.environ.get("GITHUB_STEP_SUMMARY", os.devnull), "a") as summary:
        summary.write(f"Release {'needed' if needed else 'skipped'}: {reason}\n")
    print(f"Release {'needed' if needed else 'skipped'}: {reason}")


if __name__ == "__main__":
    try:
        main()
    except ValueError as error:
        print(f"::error::{error}", file=sys.stderr)
        sys.exit(1)
