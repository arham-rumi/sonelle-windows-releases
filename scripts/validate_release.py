"""Validate Sonelle release assets locally or in the separate release repository."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import stat
import struct
import sys
from zipfile import BadZipFile, ZipFile

REPOSITORY = "arham-rumi/sonelle-windows-releases"
MAX_ASSET_BYTES = 2 * 1024**3
MAX_UNPACKED_BYTES = 4 * 1024**3
MAX_JSON_BYTES = 8 * 1024**2
MAX_GITHUB_BYTES = 256 * 1024
SHA256 = re.compile(r"[0-9a-f]{64}")
VERSION = re.compile(r"(0|[1-9][0-9]{0,4})\.(0|[1-9][0-9]{0,4})\.(0|[1-9][0-9]{0,4})")


def release_version(tag: str) -> str:
    """Require a canonical vX.Y.Z tag within the app/NSIS version bounds."""
    version = tag.removeprefix("v")
    match = VERSION.fullmatch(version)
    if not tag.startswith("v") or match is None or any(int(part) > 65535 for part in match.groups()):
        raise ValueError("Use a tag such as v1.6.16, without leading zeros or suffixes.")
    return version


def asset_names(version: str) -> tuple[str, ...]:
    """Return the exact installer, companion and two checksum upload names."""
    installer = f"Sonelle-Setup-{version}.exe"
    companion = f"Sonelle-Sources-Notices-{version}.zip"
    return installer, companion, installer + ".sha256", companion + ".sha256"


def sha256(path: Path) -> str:
    """Stream a finished artifact without retaining its contents in memory."""
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def safe_member(name: str) -> None:
    """Reject links, traversal and noncanonical ZIP/manifest member names."""
    path = PurePosixPath(name)
    if (not name or not path.parts or "\\" in name or ":" in name or path.is_absolute()
            or path.as_posix() != name or any(part in (".", "..") for part in path.parts)):
        raise ValueError("The companion contains an unsafe member path.")


def read_json(source: bytes) -> dict:
    """Bound JSON and require an object before trusting any of its fields."""
    if len(source) > MAX_JSON_BYTES:
        raise ValueError("Release JSON exceeds the size limit.")
    value = json.loads(source)
    if not isinstance(value, dict):
        raise ValueError("Release JSON must be an object.")
    return value


def verify_companion(path: Path, version: str, installer: dict) -> dict:
    """Verify the matched source package and every indexed member, without extraction."""
    with ZipFile(path) as archive:
        infos = archive.infolist()
        names = [item.filename for item in infos]
        if (len(infos) > 50000 or len({name.casefold() for name in names}) != len(names)
                or sum(item.file_size for item in infos) > MAX_UNPACKED_BYTES):
            raise ValueError("The companion exceeds limits or contains duplicate names.")
        for item in infos:
            safe_member(item.filename)
            if item.is_dir() or stat.S_ISLNK(item.external_attr >> 16) or item.flag_bits & 1:
                raise ValueError("The companion must contain ordinary unencrypted files.")
        allowed_roots = {"upstream", "local-build", "published", "notices", "materials"}
        if any(name not in {"release.json", "payload.json", "README.txt"}
               and PurePosixPath(name).parts[0] not in allowed_roots for name in names):
            raise ValueError("The companion contains an unapproved tree or private application source.")
        if "notices/librosa-fallback-source.py" in names:
            raise ValueError("The companion contains private application implementation.")
        for name in ("release.json", "payload.json", "materials/release-materials.lock.json"):
            if archive.getinfo(name).file_size > MAX_JSON_BYTES:
                raise ValueError("A companion metadata member is too large.")
        release = read_json(archive.read("release.json"))
        if release.get("schema_version") != 2 or release.get("application_source_included") is not False:
            raise ValueError("A source-private schema 2 companion is required.")
        if (release.get("version") != version or release.get("installer") != installer["name"]
                or release.get("installer_bytes") != installer["bytes"]
                or release.get("installer_sha256") != installer["sha256"]):
            raise ValueError("The companion does not match this installer and version.")
        materials = read_json(archive.read("materials/release-materials.lock.json"))
        if materials.get("application_version") != version:
            raise ValueError("The companion's reviewed materials have a different version.")
        entries = release.get("files")
        if not isinstance(entries, list):
            raise ValueError("The companion has no file inventory.")
        indexed = set()
        for item in entries:
            if not isinstance(item, dict) or not isinstance(item.get("path"), str):
                raise ValueError("Invalid companion inventory entry.")
            name = item["path"]
            safe_member(name)
            if name in indexed or name in ("release.json", "README.txt"):
                raise ValueError("Duplicate or reserved companion inventory entry.")
            indexed.add(name)
            expected = item.get("sha256")
            if (type(item.get("bytes")) is not int or item["bytes"] < 0
                    or not isinstance(expected, str) or SHA256.fullmatch(expected) is None
                    or archive.getinfo(name).file_size != item["bytes"]):
                raise ValueError("Invalid companion member size or digest.")
            with archive.open(name) as source:
                if hashlib.file_digest(source, "sha256").hexdigest() != expected:
                    raise ValueError("A companion member failed SHA-256 verification.")
        if set(names) != indexed | {"release.json", "README.txt"}:
            raise ValueError("The companion has missing or unindexed files.")
        # Read the remaining README too, so ZIP CRC checking covers every entry.
        with archive.open("README.txt") as source:
            while source.read(1024 * 1024):
                pass
        payload = read_json(archive.read("payload.json"))
        files = payload.get("files")
        if not isinstance(files, list) or not any(isinstance(item, dict) and item.get("path") == "sonelle.exe" for item in files):
            raise ValueError("The companion has no application payload inventory.")
        lock_name = "materials/release-materials.lock.json"
        if release.get("release_materials_sha256") != hashlib.sha256(archive.read(lock_name)).hexdigest():
            raise ValueError("The companion's source-material lock digest does not match.")
        return {"zip_entries": len(infos), "payload_files": len(files),
                "public_distribution_ready": release.get("public_distribution_ready") is True,
                "release_blockers": release.get("release_blockers", [])}


def verify_github_metadata(metadata: dict, tag: str, assets: list[dict], *, allow_draft: bool) -> bool:
    """Check GitHub's uploaded names, sizes, digests and stable/draft state."""
    draft = metadata.get("draft")
    if (metadata.get("tag_name") != tag or type(draft) is not bool
            or metadata.get("prerelease") is not False or (draft and not allow_draft)):
        raise ValueError("GitHub metadata is not the requested stable release or allowed draft.")
    expected_page = f"https://github.com/{REPOSITORY}/releases/tag/{tag}"
    page = metadata.get("html_url")
    draft_page = (isinstance(page, str) and re.fullmatch(
        re.escape(f"https://github.com/{REPOSITORY}/releases/tag/untagged-") + r"[A-Za-z0-9-]+", page))
    if page != expected_page and not (draft and draft_page):
        raise ValueError("GitHub metadata belongs to a different release repository.")
    uploaded = metadata.get("assets")
    if not isinstance(uploaded, list):
        raise ValueError("GitHub metadata has no asset inventory.")
    for asset in assets:
        matches = [item for item in uploaded if isinstance(item, dict) and item.get("name") == asset["name"]]
        if (len(matches) != 1 or matches[0].get("state") != "uploaded"
                or type(matches[0].get("size")) is not int or matches[0]["size"] != asset["bytes"]
                or matches[0].get("digest") != "sha256:" + asset["sha256"]):
            raise ValueError("An uploaded asset is missing or does not match its local bytes/digest.")
    return draft


def validate_assets(directory: Path, tag: str, *, github_metadata: dict | None = None,
                    allow_draft: bool = False) -> dict:
    """Verify the four upload assets; perform no writes, downloads or execution."""
    version = release_version(tag)
    directory = directory.resolve()
    assets = []
    for name in asset_names(version):
        path = directory / name
        maximum = 1024 if name.endswith(".sha256") else MAX_ASSET_BYTES
        if path.is_symlink() or not path.is_file() or not 0 < path.stat().st_size <= maximum:
            raise ValueError("A release asset is missing, linked, empty or oversized.")
        assets.append({"name": name, "bytes": path.stat().st_size, "sha256": sha256(path)})
    for asset in assets[:2]:
        text = (directory / (asset["name"] + ".sha256")).read_text(encoding="utf-8").strip()
        if text != f"{asset['sha256']}  {asset['name']}":
            raise ValueError("An artifact checksum sidecar does not match.")
    with (directory / assets[0]["name"]).open("rb") as source:
        header = source.read(64)
        if len(header) != 64 or header[:2] != b"MZ":
            raise ValueError("The installer is not a Windows executable.")
        offset = struct.unpack_from("<I", header, 60)[0]
        if not 64 <= offset < assets[0]["bytes"] - 4:
            raise ValueError("The installer has an invalid PE header.")
        source.seek(offset)
        if source.read(4) != b"PE\0\0":
            raise ValueError("The installer has no Windows PE signature.")
    companion = verify_companion(directory / assets[1]["name"], version, assets[0])
    draft = None
    if github_metadata is not None:
        draft = verify_github_metadata(github_metadata, tag, assets, allow_draft=allow_draft)
    return {"repository": REPOSITORY, "tag": tag, "version": version, "assets": assets,
            "companion": companion, "github_metadata_verified": github_metadata is not None,
            "draft": draft, "updater_asset_contract_valid": True}


def main() -> int:
    """Print a local validation report, optionally comparing saved GitHub JSON."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--print-version", action="store_true")
    parser.add_argument("--assets-dir", type=Path)
    parser.add_argument("--github-metadata", type=Path)
    parser.add_argument("--allow-draft", action="store_true")
    args = parser.parse_args()
    try:
        if args.print_version:
            print(release_version(args.tag))
            return 0
        if args.assets_dir is None:
            parser.error("--assets-dir is required for asset validation")
        metadata = None
        if args.github_metadata is not None:
            if args.github_metadata.stat().st_size > MAX_GITHUB_BYTES:
                raise ValueError("GitHub metadata is oversized.")
            metadata = read_json(args.github_metadata.read_bytes())
        print(json.dumps(validate_assets(args.assets_dir, args.tag, github_metadata=metadata,
                                         allow_draft=args.allow_draft), indent=2))
        return 0
    except (OSError, ValueError, KeyError, BadZipFile, RecursionError) as error:
        print(f"Release validation failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
