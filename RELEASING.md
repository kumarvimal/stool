# Releasing stool-tasks

The PyPI distribution is `stool-tasks`. The GitHub repository is `kumarvimal/stool`,
the Python package is `stool`, and the CLI entry points are `st`, `stool`, and
`stool-init`.

The initial release is `0.1.0a1`, the first alpha of `0.1.0`. Later releases can
progress through `0.1.0a2`, `0.1.0b1` (beta), and `0.1.0` (final). Commands and
configuration may change during the alpha series. The version in `pyproject.toml`
defines the prerelease stage; the Git tag must match it with a `v` prefix.

## One-time account setup

1. Create PyPI and TestPyPI accounts, verify the publishing email, and enable
   two-factor authentication. Use `stool-tasks` as the project name on each index;
   `stool` is blocked by PyPI's name-similarity rules.
2. In `kumarvimal/stool` on GitHub, enable Actions and create environments named
   `testpypi` and `pypi`. Restrict their allowed deployment branches/tags to the
   intended release refs (`main` for rehearsals and `v*` tags for releases).
   Configure a required reviewer on `pypi` if you want a manual production gate.
3. Configure a separate GitHub Trusted Publisher on each index. For a first
   release, use the index's pending-publisher form:
   [PyPI](https://pypi.org/manage/account/publishing/) and
   [TestPyPI](https://test.pypi.org/manage/account/publishing/).

   | Field | Value |
   | --- | --- |
   | Project name | `stool-tasks` |
   | Repository owner | `kumarvimal` |
   | Repository | `stool` |
   | Workflow filename | `release.yml` |
   | Environment | `pypi` on PyPI; `testpypi` on TestPyPI |

   For an existing index project, add the publisher in that project's publishing
   settings instead. No repository API-token secret is needed.
4. Require the `Release checks` CI status before merging. Review account billing
   settings, keep paid runner/storage options disabled, and use the standard
   hosted runners in the workflows. Artifacts expire after seven days. Pin
   updates for GitHub Actions are proposed monthly by Dependabot.

The repository changes prepare publishing; account registration, publisher trust,
GitHub environment protection, and the first remote run need this setup.

## Prepare and validate a release

1. Change the version in `pyproject.toml` and update `CHANGELOG.md`. Never reuse a
   published version for different files. Ensure `dist/` contains only the current
   release artifacts before validation.
2. Merge through passing CI. The reusable `ci.yml` workflow runs formatting/lint,
   builds the source distribution and then a wheel from it, validates metadata,
   and tests the wheel across the Python/platform matrix. Base-install and
   minimum-dependency checks are required too.
3. Optionally run the **Release** workflow manually from `main`. This rehearses
   TestPyPI publishing and installation without publishing to production PyPI.
   A changed build needs a new package version if that version is already present
   on TestPyPI.
4. When ready, create and push a tag exactly matching the metadata version from
   an up-to-date `main` checkout:

   ```bash
   git switch main
   git pull --ff-only origin main
   git tag v0.1.0a1
   git push origin v0.1.0a1
   ```

The Release workflow reruns CI on the tagged commit, checks the tag against package
metadata, publishes the validated distributions to TestPyPI, and verifies that the
exact wheel can be downloaded and used there. Dependencies come from normal PyPI;
the TestPyPI package itself is retrieved with `--no-deps` and no extra index. It
then publishes the same build artifacts to production PyPI through Trusted
Publishing. Only the two publish jobs receive `id-token: write` permission.

After the production upload, install the exact version from PyPI into a fresh
environment and run the smoke test:

```bash
python -m venv /tmp/stool-release-check
/tmp/stool-release-check/bin/python -m pip install 'stool-tasks==0.1.0a1'
/tmp/stool-release-check/bin/python scripts/smoke_test.py
```

The exact alpha pin explicitly selects that prerelease. To install or upgrade to
the latest available release while allowing prereleases, use:

```bash
python -m pip install --upgrade --pre stool-tasks
```

Check the package page and README image. Announce a release only after installation
succeeds. Add PyPI and CI badges once the first public release and remote checks
exist. If a release is broken, yank it where appropriate and publish a new version;
PyPI does not allow replacing uploaded files.

See [PyPI Trusted Publishing](https://docs.pypi.org/trusted-publishers/) for the
index-side setup and [GitHub billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions)
for the current public-repository and storage allowances.
