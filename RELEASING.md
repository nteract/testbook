# Releasing

Releases are published to PyPI by the [Release workflow](.github/workflows/release.yml) with
[Trusted Publishing](https://docs.pypi.org/trusted-publishers/), so no API token is needed.

## One-time setup

On PyPI, add a trusted publisher for `testbook` with owner `nteract`, repository `testbook`,
workflow `release.yml` and environment `pypi`. On GitHub, create an environment named `pypi`
(adding required reviewers is recommended).

## Cutting a release

1. Make sure `docs/changelog.md` is up to date, and rename its `Unreleased` heading to the new version.
2. Bump the version (use `minor` or `major` as appropriate):

   ```bash
   uv version --bump patch
   git commit -am "Release $(uv version --short)"
   git tag "$(uv version --short)"
   git push upstream main --tags
   ```

3. On GitHub, create a release from the tag. Publishing the release triggers the workflow, which
   checks that the tag matches the project version, builds the sdist and wheel, and uploads them to PyPI.

To check a build locally first:

```bash
uv build
uvx twine check --strict dist/*
```
