<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="branding/sonelle-on-dark.svg">
    <img src="branding/sonelle-on-light.svg" alt="Sonelle" width="400" height="112">
  </picture>
</h1>

*Find duplicate audio. Keep what matters.*

**Windows releases**

This is the release-channel repository for `arham-rumi/sonelle-windows-releases`.
The application checks its public **Latest** release only when the user chooses
Help → Check for updates. No account is required by the app.

This repository contains release-channel artwork and read-only validation
workflows. Application binaries belong only in versioned release assets.

The repository is private while the 1.6.15 draft awaits the source-delivery and
publisher redistribution checks recorded in its Sources-Notices companion.
A draft is not available through Check for updates. No publisher agreements are
accepted by this repository or its validation workflow.

## Release assets

For the illustrative tag `v1.6.16`, attach exactly these four reviewed files:

- `Sonelle-Setup-1.6.16.exe`
- `Sonelle-Sources-Notices-1.6.16.zip`
- `Sonelle-Setup-1.6.16.exe.sha256`
- `Sonelle-Sources-Notices-1.6.16.zip.sha256`

Prepare them in the application checkout with `scripts/prepare_release.py`.
It produces copy-ready tag/title/description and a local manifest beside the
assets, without changing the version or publishing. Preserve older releases;
never overwrite a published version's installer with different bytes.
GitHub's automatic source ZIP/TAR for **this repository** is not the matching
Sonelle Sources-Notices ZIP.

## Validation and publication

1. Prepare/review the application version and its installer/companion locally.
2. Only after separate authorization, upload the four matching assets to a draft
   with a canonical `vX.Y.Z` tag and the prepared release description.
3. Run **Actions → Validate Sonelle release** with that tag. It downloads and
   validates existing assets; it has only `contents: read` permission and performs
   no signing, tagging, uploading or publication. A draft must remain non-prerelease.
   If repository policy denies the token access to drafts, validate the same four
   local files instead; do not grant a write token just for validation.
4. When publication is separately approved and recorded release conditions are
   reviewed, publish the draft as a **stable** release and mark it **Latest**.
5. Rerun validation with **verify_latest** enabled. This requires the exact tag,
   names, sizes and SHA-256 digests at the endpoint the app uses.
6. Check from an older installed Sonelle version and verify its actual upgrade.

Local validation (Python 3.12 or later, no dependencies):

```console
python scripts/validate_release.py --tag v1.6.16 --assets-dir /path/to/assets
```

The validator never executes an EXE or extracts the source ZIP. It checks the
four files, companion/source version, installer binding, every source/notices
member's size/hash and optional saved GitHub API metadata. It reports existing
release-material conditions; a pass is an integrity check, not legal clearance.
The workflow does not build the Windows app or alter helper binaries.

Drafts, prereleases and errors are not "up to date" releases. The app offers only
a numerically newer stable version, and requires GitHub's `sha256:` installer
digest and size to match. Keep version components within 0–65535 and avoid
leading zeros/suffixes. A same-version rebuild does not update existing users.

## References

- [GitHub release API and draft visibility](https://docs.github.com/en/rest/releases/releases)
- [GitHub release-asset digests](https://docs.github.com/en/rest/releases/assets)
- [Manual workflow dispatch](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#workflow_dispatch)
- [Minimal GITHUB_TOKEN permissions](https://docs.github.com/en/actions/tutorials/authenticate-with-github_token)
- [GitHub CLI release downloads](https://cli.github.com/manual/gh_release_download)

The official checkout action is pinned to the reviewed
[v7.0.1 commit](https://github.com/actions/checkout/commit/3d3c42e5aac5ba805825da76410c181273ba90b1).
