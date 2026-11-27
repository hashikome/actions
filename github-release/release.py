"""Record a release for hs's deploy agent: a GitHub release on the product's own repository, tagged
<repository>-<7-digit commit> at the released commit, with the images' digests as images.json.

Nothing here deploys: the agent on the server applies the latest release (infra, retire-Dokploy M2).
A re-run of the same commit marks its existing release latest again.
"""

import json
import os
import re
import subprocess
import sys


def parse(images, repository):
    """NAME=ghcr.io/hashikome/<repository>/…@sha256:… lines, one per image, pinned by digest. A tag
    before the digest (…:<commit>@sha256:…) is dropped: the digest alone names the image."""
    found = {}
    pattern = re.compile(
        rf"^(ghcr\.io/hashikome/{re.escape(repository)}/[a-z0-9-]+)(?::[A-Za-z0-9._-]+)?(@sha256:[0-9a-f]{{64}})$")
    for line in images.splitlines():
        line = line.strip()
        if not line:
            continue
        name, _, ref = line.partition("=")
        match = pattern.match(ref)
        if not re.fullmatch(r"[A-Z][A-Z0-9_]*", name) or not match or name in found:
            raise ValueError(f"Not NAME=ghcr.io/hashikome/{repository}/<image>@sha256:<digest>: {line!r}")
        found[name] = match[1] + match[2]
    if not found:
        raise ValueError("No images given.")
    return found


def tag(repository, revision):
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("A full commit is required.")
    return f"{repository}-{revision[:7]}"


def gh(*args, check=True):
    return subprocess.run(["gh", *args], capture_output=True, text=True, check=check)


def main():
    full = os.environ["GITHUB_REPOSITORY"]
    repository, revision = full.split("/", 1)[1], os.environ["GITHUB_SHA"]
    images = parse(os.environ["IMAGES"], repository)
    name = tag(repository, revision)
    if gh("release", "view", name, "--repo", full, check=False).returncode == 0:
        gh("release", "edit", name, "--repo", full, "--latest")
        print(f"{name} exists; marked latest again.")
    else:
        with open("images.json", "w") as handle:
            json.dump({"revision": revision, "images": images}, handle, indent=2)
        gh("release", "create", name, "images.json", "--repo", full, "--target", revision,
           "--title", name, "--notes", f"{repository} at {revision}", "--latest")
        print(f"Created {name}.")
    with open(os.environ.get("GITHUB_OUTPUT", os.devnull), "a") as out:
        out.write(f"tag={name}\n")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, subprocess.CalledProcessError) as error:
        print(getattr(error, "stderr", "") or error, file=sys.stderr)
        sys.exit(1)
