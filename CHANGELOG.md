# Sonelle changelog

This is the complete public release history for Sonelle for Windows, newest
first. Unreleased work is listed separately and is not included in the current
download. Sonelle's application code remains private.

## Unreleased

### Improved

- Speaker folder export runs in the background with per-file and within-file
  progress in both the main window and Speaker tools.
- Stop and closing the application safely interrupt export at file-operation
  checkpoints. Completed copies remain; unfinished copies are cleaned up, with
  cleanup failures reported.
- Speaker analysis and export show readable per-file errors. A failed file does
  not prevent readable files from exporting, and copied, failed and remaining
  counts are available in a selectable report.
- Conflicting scans, exports, cleanup and update installation stay blocked until
  background work has finished. Repeat exports keep collision-safe names.

Audio decoding, speaker embeddings, grouping rules, models and helper binaries
are unchanged. Generated-audio and local worker checks pass; cancellation still
waits for an active OS operation or speaker-inference step to finish. These
changes are available only in local development builds and have not been released.

## [1.6.15](https://github.com/arham-rumi/sonelle-windows-releases/releases/tag/v1.6.15) — 2026-12-14

First public Windows release. Earlier development builds used the same version;
they are not separate public releases.

### Audio review

- Recursive folder scanning for byte-identical files and possible audio matches.
- Duplicate-group review, keeper choices, file metadata and direct row playback.
- Confirmed cleanup through the Windows Recycle Bin.
- Speaker grouping with similarity controls and copied speaker-folder export.
- Local audio processing with bundled audio tools and speaker models; no account
  or cloud audio processing is required.

### Interface and startup

- Echo S branding, a navy and teal workspace, clearer file rows and separate
  Speaker tools.
- One animated loading screen with actual startup status and background audio
  preparation.
- Improved scan cancellation, safe shutdown and visible reports for damaged,
  locked or unreadable files and inaccessible folders.

### Installation and updates

- A Windows x64 per-user installer with shortcuts, bundled runtime, audio tools,
  speaker models and an uninstaller that preserves unowned files and caches.
- Six bundled sample sounds. Choose folder initially opens samples, remembers
  the last selected folder and falls back to samples when it no longer exists.
- Manual **Help → Check for updates**, verified installer downloads, explicit
  installation confirmation and guards against updating during audio work.
- Correct installer disk-space requirements calculated from the full payload.
- Matching third-party Sources-Notices archive and SHA-256 checksum files.
  Application source is excluded from the public companion.

### Verification and limits

Local generated-audio, installed-app and update-fixture checks are recorded for
this release. Clean-machine coverage remains unverified. The installer is
unsigned. The companion retains open third-party source-delivery and publisher
review conditions; publication does not certify those conditions as resolved.

## Maintaining this history

Keep every published version and its date in this file. Add development changes
under **Unreleased**; move only changes actually shipped into a newly approved
version entry when it is released. Do not rewrite published artifact identities
or claim unreleased changes are available through Check for updates. Updating
this changelog does not itself publish a release.
