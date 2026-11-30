# release-needed

Says whether a push needs a release: `needed` is `'true'` only when something that runs changed since
the latest GitHub release. A push that changes only docs or plans still runs the product's checks, but
builds and records nothing, so nothing on the server restarts.

What runs is the product's own list of git pathspecs: what its images are built from (each
Dockerfile's `COPY` sources, less its `.dockerignore`), its stack and release files, and its release
workflow. It is compared with the latest release's commit, not the previous push, so a push after a
failed or skipped release still releases what that one carried. A manual run (`workflow_dispatch`), a
repository with no release yet, or a checkout it can't compare in, always releases.

```yaml
verify:
  runs-on: ubuntu-latest
  outputs:
    release: ${{ steps.needed.outputs.needed }}
  steps:
    - uses: actions/checkout@<pin>
      with:
        fetch-depth: 0  # the latest release's commit and its tag
    - id: needed
      uses: hashikome/actions/release-needed@<version>
      with:
        github-token: ${{ github.token }}
        paths: |
          apps/
          packages/
          :(exclude)**/*.md
          bun.lock
          deploy/docker-stack.yml
          deploy/release.json
          .github/workflows/release.yml
    # … the product's checks, on every push
image:
  needs: verify
  if: needs.verify.outputs.release == 'true'
```

Gate the build and release jobs on it, never the checks. Keep the list in step with what the images
contain: a path missing from it ships late, on the next push that does change what runs.
