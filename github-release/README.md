# github-release

Records a release for the deploy agent on hs (infra, retire-Dokploy M2). Nothing here deploys: the
agent applies each product's latest GitHub release.

The release is tagged `<repository>-<7-digit commit>` at the released commit, with `images.json`
(`{"revision": <commit>, "images": {NAME: "ghcr.io/…@sha256:…"}}`). Every image must come from
`ghcr.io/hashikome/<repository>/` and be pinned by digest. A re-run of the same commit marks its
existing release latest again. Rolling back is marking an earlier release latest
(`gh release edit <tag> --latest`).

```yaml
release:
  needs: publish
  runs-on: ubuntu-latest
  permissions:
    contents: write
  steps:
    - uses: hashikome/actions/github-release@<version>
      with:
        images: |
          SOKO_IMAGE=${{ needs.publish.outputs.image }}
          SOKO_WEB_IMAGE=${{ needs.publish.outputs.web_image }}
        github-token: ${{ github.token }}
```
