# hashikome/actions

Shared GitHub Actions for Hashikome's products: GitHub's `actions` organisation, for Hashikome. Each
action is one folder, called as `hashikome/actions/<name>@<version>`. Nothing here deploys: a product
records a GitHub release, and infra's deploy agent applies it on the server.

This repository is public and holds logic only. Credentials and anything specific to a product
(targets, services, hosts) stay in that product's repository.

| Action | What it does |
| --- | --- |
| [`github-release`](github-release/README.md) | Record a release for the deploy agent: `<repository>-<commit>` with its images' digests; never deploys |
| [`release-needed`](release-needed/README.md) | Whether a push changed what runs since the latest release, so docs-only pushes release nothing |

Run the tests with `uvx pytest==9.2.0 github-release release-needed`.

## Versions

One version covers every action in this repository. Products pin either a released version
(releases are immutable, so the tag never moves) or a full commit, released or not. The v1 releases
hold only the retired Dokploy actions, so until a v2 release exists products pin a commit of `main`. A commit
lets a product try a change before it is released. Never pin a moving tag or `main`. A change reaches
a product when that product edits its pin. There are no moving major tags and no automated updates.

Releasing: bump the patch for a fix, the minor for something new, and the major for anything a caller
must change. After `main` is green, run `gh release create v1.0.1 --target main --generate-notes`. Published
versions are immutable; a fix is a new version.

## Licence

[MIT](LICENSE). Developed and maintained by **Shikome Technology Limited**
([@hashikome](https://github.com/hashikome)).
