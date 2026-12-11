# Publishing K-NT

**Version 0.1.0a1 is public on both [PyPI](https://pypi.org/project/knt-match-addon/0.1.0a1/) and [GitHub Releases](https://github.com/safarend/knt-match-addon/releases/tag/v0.1.0a1).**

```bash
python -m pip install knt-match-addon==0.1.0a1
```

Public wheel/source downloads were verified against SHA-256 checksums. The first PyPI
release was explicitly authorized and uploaded directly; this does not automatically
configure OIDC Trusted Publishing. No credentials belong in this repository.

## Future releases without long-lived tokens

1. In repository Settings → Environments, create **pypi**. Restrict deployments to
   the default branch and configure reviewer approval as appropriate.
2. As the existing PyPI project owner, open the project's **Manage → Publishing**
   settings and add a GitHub Trusted Publisher (not a pending/new-project publisher):

| Field | Value |
|---|---|
| PyPI project | `knt-match-addon` |
| GitHub owner | `safarend` |
| Repository | `knt-match-addon` |
| Workflow filename | `publish-release.yml` |
| Environment | `pypi` |

3. For the next release, update both `[project].version` in `pyproject.toml` and
   `__version__` in `knt_match/__init__.py`; update citation/docs and commit to `main`.
4. Check tests. Under Actions → **Publish K-NT to PyPI and GitHub**, run the manual
   workflow from `main` with a fresh matching tag, for example `v0.1.0a2` when the
   version is `0.1.0a2`. Approve deployment if configured.
5. Verify both jobs succeeded and inspect the public version/files on both services.

**Do not rerun the upload for 0.1.0a1. Its PyPI files are already published and cannot
be replaced.** The source tag remains fixed at the original release commit; documentation
on `main` may be newer. Do not move a public tag to a documentation update.

The workflow builds/checks standard distributions, tests the installed wheel, compiles
the C++ adapter, publishes through OIDC, and creates a GitHub release. It is not triggered
by ordinary pushes. If PyPI succeeded but GitHub failed, rerun only failed jobs from that
run, not a fresh upload of an already-used version.

## Validation and security boundaries

The original matcher passed 25 local tests and GitHub test CI; the C++ adapter was checked.
The account-side OIDC workflow path has not yet been exercised by the direct-token first
upload. Inspect its first run for configuration/platform issues.

Revoke credentials exposed in chat or logs. Do not commit credentials. Actions use documented
version tags; maintainers requiring stricter supply-chain controls should pin vetted action
commits and configure repository/environment protections.

This is an alpha integration add-on, not a reproduction of the original 60-pair assay, and
not an automatic native plugin for every Groth/Valdes application. No original thesis PDF,
private images or original classifier is included. MIT terms cover the new implementation
and documentation only.

Reference: [PyPI Trusted Publishers](https://docs.pypi.org/trusted-publishers/adding-a-publisher/).
