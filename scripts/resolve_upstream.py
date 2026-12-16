#!/usr/bin/env python3
"""Resolve the latest official A1 Xplore TV GO APK and decide whether to build.

The APK is downloaded from APKPure with apkeep. APKPure is a third-party mirror,
so the downloaded file is never trusted on its own:

1. The package name must be ``bg.a1.android.xploretv``.
2. The APK must be signed by the pinned Mobiltel EAD certificate.
3. The SHA-256 and versionCode are recorded in ``versions.json`` so a silent
   re-upload can trigger a rebuild.

If APKPure cannot be reached, the pinned ``versions.json`` entry is used as a
fallback. A manually supplied APK URL can be used as well; it is still checked
against the pinned signer certificate.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any

import requests
from packaging.version import InvalidVersion, Version

ROOT = Path(__file__).resolve().parent.parent
PACKAGE = "bg.a1.android.xploretv"
SOURCE_PAGE = "https://apkpure.com/a1-xplore-tv-go/bg.a1.android.xploretv"
APKPURE_APK_URL = f"https://d.apkpure.com/b/APK/{PACKAGE}?versionCode={{code}}"
USER_AGENT = "AA-A1-XploreTV-GO-Builder/1.0 (+https://github.com/)"
TOOL_ENV_PREFIX = "A1AA"


def log(message: str) -> None:
    print(f"[resolve] {message}", flush=True)


def parse_version(value: str) -> Version:
    try:
        return Version(value.lstrip("vV"))
    except (InvalidVersion, AttributeError):
        return Version("0")


def version_text(value: str) -> str:
    return value.strip().lstrip("vV")


def find_tool(name: str) -> str:
    env_key = f"{TOOL_ENV_PREFIX}_{name.upper()}"
    if os.environ.get(env_key):
        return os.environ[env_key]

    candidates: list[Path] = []
    for sdk in filter(
        None,
        [
            os.environ.get("ANDROID_SDK_ROOT"),
            os.environ.get("ANDROID_HOME"),
            str(Path.home() / "AppData/Local/Android/Sdk"),
            str(Path.home() / "Android/Sdk"),
        ],
    ):
        build_tools = Path(sdk) / "build-tools"
        if build_tools.is_dir():
            candidates.extend(sorted(build_tools.iterdir(), reverse=True))

    for directory in candidates:
        for suffix in (".exe", ".bat", ""):
            candidate = directory / f"{name}{suffix}"
            if candidate.is_file():
                return str(candidate)

    found = shutil.which(name)
    if found:
        return found
    raise SystemExit(
        f"Could not find {name}. Set {env_key} or install Android build-tools."
    )


def find_apkeep(explicit: str | None) -> str:
    if explicit:
        return explicit
    if os.environ.get(f"{TOOL_ENV_PREFIX}_APKEEP"):
        return os.environ[f"{TOOL_ENV_PREFIX}_APKEEP"]
    if os.environ.get("APKEEP"):
        return os.environ["APKEEP"]

    for name in ("apkeep", "apkeep.exe"):
        candidate = ROOT / "tools" / name
        if candidate.is_file():
            return str(candidate)

    found = shutil.which("apkeep")
    if found:
        return found
    raise SystemExit(
        "Could not find apkeep. Download it from "
        "https://github.com/EFForg/apkeep/releases and set --apkeep or "
        f"{TOOL_ENV_PREFIX}_APKEEP."
    )


def run(cmd: list[str], *, timeout: int = 600) -> subprocess.CompletedProcess:
    log("$ " + " ".join(str(part) for part in cmd))
    return subprocess.run(
        [str(part) for part in cmd],
        text=True,
        capture_output=True,
        timeout=timeout,
    )


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def list_apkpure_versions(apkeep: str) -> list[str]:
    proc = None
    text = ""
    for attempt in range(1, 4):
        proc = run([apkeep, "-l", "-a", PACKAGE, "-d", "apk-pure"], timeout=300)
        text = (proc.stdout or "") + (proc.stderr or "")
        if proc.returncode == 0:
            break
        log(f"apkeep version listing attempt {attempt} failed")
        if attempt < 3:
            time.sleep(10)
    if proc is None or proc.returncode != 0:
        log(text.strip())
        raise RuntimeError("apkeep version listing failed")

    listing = text.split("APKPure:", 1)[1] if "APKPure:" in text else text
    found = {
        version_text(match.group(1))
        for match in re.finditer(r"\bv?(\d+\.\d+(?:\.\d+)*)\b", listing)
    }
    versions = sorted(found, key=parse_version)
    if not versions:
        raise RuntimeError("apkeep returned no APKPure versions")
    log(f"APKPure versions: {', '.join(versions)}")
    return versions


def download_with_apkeep(apkeep: str, version: str, directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    destination = directory / f"{PACKAGE}@{version}.apk"
    text = ""
    for attempt in range(1, 4):
        if destination.exists():
            destination.unlink()
        proc = run(
            [
                apkeep,
                "-a",
                f"{PACKAGE}@{version}",
                "-d",
                "apk-pure",
                "-o",
                "acknowledge_dangers=true",
                str(directory),
            ],
            timeout=900,
        )
        text = ((proc.stdout or "") + (proc.stderr or "")).strip()
        if (
            proc.returncode == 0
            and destination.is_file()
            and destination.stat().st_size > 0
        ):
            break
        log(f"apkeep download attempt {attempt} failed")
        if attempt < 3:
            time.sleep(10)
    if not destination.is_file() or destination.stat().st_size == 0:
        log(text)
        raise RuntimeError("apkeep download failed")
    log(f"Downloaded {destination.name} ({destination.stat().st_size} bytes)")
    return destination


def download_url(url: str, destination: Path) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    log(f"Downloading {url}")
    with requests.get(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Referer": SOURCE_PAGE,
            "Accept": "application/vnd.android.package-archive,*/*",
        },
        timeout=900,
        stream=True,
    ) as response:
        response.raise_for_status()
        content_type = response.headers.get("Content-Type", "")
        with destination.open("wb") as handle:
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    handle.write(chunk)
    if destination.stat().st_size == 0:
        raise RuntimeError("Downloaded file is empty")
    if content_type.startswith("text/html"):
        raise RuntimeError("The URL returned HTML instead of an APK")
    return destination


def apk_badging(apk: Path, aapt2: str) -> dict[str, Any]:
    proc = subprocess.run(
        [aapt2, "dump", "badging", str(apk)],
        text=True,
        capture_output=True,
    )
    if proc.returncode != 0:
        log(proc.stderr)
        raise SystemExit(f"aapt2 dump badging failed for {apk.name}")
    first = proc.stdout.splitlines()[0] if proc.stdout else ""
    match = re.search(
        r"package: name='(?P<package>[^']+)' versionCode='(?P<code>[^']+)' "
        r"versionName='(?P<name>[^']*)'",
        first,
    )
    if not match:
        raise SystemExit(f"Could not parse APK badging: {first}")
    return {
        "package": match.group("package"),
        "versionCode": int(match.group("code")),
        "versionName": match.group("name"),
    }


def signer_sha256(apk: Path, apksigner: str) -> str:
    proc = subprocess.run(
        [apksigner, "verify", "--print-certs", str(apk)],
        text=True,
        capture_output=True,
    )
    output = (proc.stdout or "") + "\n" + (proc.stderr or "")
    if proc.returncode != 0:
        log(output)
        raise SystemExit(f"apksigner failed for {apk.name}")
    for line in output.splitlines():
        if "certificate SHA-256 digest" in line:
            return line.rsplit(":", 1)[1].strip()
    log(output)
    raise SystemExit(f"Could not find a signer certificate in {apk.name}")


def latest_release_revision(repo: str | None, token: str | None, version: str) -> int:
    if not repo:
        return 0
    headers = {"Accept": "application/vnd.github+json", "User-Agent": USER_AGENT}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        response = requests.get(
            f"https://api.github.com/repos/{repo}/releases?per_page=100",
            headers=headers,
            timeout=30,
        )
        response.raise_for_status()
    except Exception as exc:  # noqa: BLE001
        log(f"Could not query GitHub releases: {exc}")
        return 0

    pattern = re.compile(rf"^v{re.escape(version)}-a1xplore\.(\d+)$")
    revisions = [
        int(match.group(1))
        for release in response.json()
        if (match := pattern.match(release.get("tag_name", "")))
    ]
    return max(revisions, default=0)


def write_github_output(values: dict[str, object]) -> None:
    path = os.environ.get("GITHUB_OUTPUT")
    if not path:
        return
    with open(path, "a", encoding="utf-8") as handle:
        for key, value in values.items():
            text = str(value).lower() if isinstance(value, bool) else str(value)
            handle.write(f"{key}={text}\n")


def validate_apk(
    apk: Path,
    *,
    expected_version: str | None,
    expected_signer: str,
    aapt2: str,
    apksigner: str,
) -> dict[str, Any]:
    badging = apk_badging(apk, aapt2)
    if badging["package"] != PACKAGE:
        raise SystemExit(
            f"SECURITY: APK package is {badging['package']}, expected {PACKAGE}. "
            "Refusing to build from the wrong app."
        )

    badged_version = version_text(badging["versionName"])
    if expected_version and parse_version(badged_version) != parse_version(expected_version):
        raise SystemExit(
            f"APK versionName is {badging['versionName']}, expected {expected_version}. "
            "APKPure may have returned a different build."
        )

    cert = signer_sha256(apk, apksigner)
    if cert != expected_signer:
        raise SystemExit(
            f"SECURITY: {apk.name} signer is {cert}, expected {expected_signer}. "
            "Refusing to build from an APK not signed by Mobiltel EAD."
        )

    return {
        "version": badged_version,
        "versionName": badging["versionName"],
        "versionCode": badging["versionCode"],
        "sha256": sha256(apk),
        "size": apk.stat().st_size,
        "signerSha256": cert,
        "file": str(apk),
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Resolve the latest official A1 Xplore TV GO APK from APKPure"
    )
    parser.add_argument("--versions", type=Path, default=ROOT / "versions.json")
    parser.add_argument("--download-dir", type=Path, default=ROOT / "upstream")
    parser.add_argument("--output", type=Path, default=ROOT / "build-meta.json")
    parser.add_argument("--version", help="Override the upstream version")
    parser.add_argument("--apk-url", help="Download the APK from this URL instead of apkeep")
    parser.add_argument("--input-apk", type=Path, help="Use an existing local APK")
    parser.add_argument("--apkeep", help="Path to the apkeep executable")
    parser.add_argument("--aapt2", help="Path to aapt2")
    parser.add_argument("--apksigner", help="Path to apksigner")
    parser.add_argument("--force", action="store_true", help="Build even if nothing changed")
    parser.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY"))
    parser.add_argument("--token", default=os.environ.get("GITHUB_TOKEN"))
    args = parser.parse_args()

    versions = json.loads(args.versions.read_text(encoding="utf-8"))
    pinned = versions.get("upstream") or {}
    pinned_version = version_text(pinned.get("version", "0"))
    pinned_apk = pinned.get("apk") or {}
    pinned_signer = versions.get("officialSignerSha256", "")
    if not pinned_signer:
        raise SystemExit("versions.json is missing officialSignerSha256")

    aapt2 = args.aapt2 or find_tool("aapt2")
    apksigner = args.apksigner or find_tool("apksigner")

    candidate_version = pinned_version
    expected_version: str | None = pinned_version
    reason = "pinned"
    apk_path: Path | None = None

    if args.input_apk:
        candidate_version = version_text(args.version) if args.version else ""
        expected_version = args.version
        apk_path = args.input_apk
        reason = "manual-apk"
    elif args.apk_url:
        candidate_version = version_text(args.version) if args.version else pinned_version
        expected_version = args.version
        reason = "manual-url"
        apk_path = download_url(
            args.apk_url,
            args.download_dir / f"{PACKAGE}@{candidate_version}.apk",
        )
        log(f"Downloaded manual URL for version {candidate_version}")
    else:
        apkeep = find_apkeep(args.apkeep)
        available: list[str] = []
        try:
            available = list_apkpure_versions(apkeep)
        except Exception as exc:  # noqa: BLE001
            log(f"APKPure version listing unavailable: {exc}")

        if args.version:
            candidate_version = version_text(args.version)
            reason = "manual"
        elif available and parse_version(available[-1]) > parse_version(pinned_version):
            candidate_version = available[-1]
            reason = "new-version"
        elif available:
            candidate_version = pinned_version
            reason = "pinned" if parse_version(available[-1]) == parse_version(pinned_version) else "fallback"

        log(f"Selected upstream version {candidate_version} ({reason})")

        try:
            apk_path = download_with_apkeep(apkeep, candidate_version, args.download_dir)
        except Exception as exc:  # noqa: BLE001
            if args.version:
                raise SystemExit(f"Could not download the requested version: {exc}")
            if candidate_version == pinned_version:
                raise SystemExit(f"Could not download the pinned APK: {exc}")
            log(f"Could not download {candidate_version}: {exc}")
            log(f"Falling back to pinned version {pinned_version}")
            candidate_version = pinned_version
            reason = "fallback"
            apk_path = download_with_apkeep(apkeep, pinned_version, args.download_dir)

    assert apk_path is not None
    if not apk_path.is_file():
        raise SystemExit(f"APK not found: {apk_path}")

    resolved = validate_apk(
        apk_path,
        expected_version=expected_version,
        expected_signer=pinned_signer,
        aapt2=aapt2,
        apksigner=apksigner,
    )
    resolved["url"] = args.apk_url or APKPURE_APK_URL.format(code=resolved["versionCode"])

    version = resolved["version"]
    version_code = resolved["versionCode"]
    digest = resolved["sha256"]

    last_built = versions.get("lastBuilt") or {}
    version_changed = version != version_text(pinned.get("version", "0"))
    code_changed = version_code != int(pinned_apk.get("versionCode") or 0)
    hash_changed = digest != pinned_apk.get("sha256", "")
    should_build = bool(args.force or version_changed or code_changed or hash_changed)

    revision = 0
    if version_text(last_built.get("version", "")) == version:
        revision = int(last_built.get("patchRevision", 0))
    revision = max(
        revision,
        latest_release_revision(args.repo, args.token, version),
    )
    patch_revision = revision + 1 if should_build else max(revision, 1)

    if not should_build:
        reason = "unchanged"
    elif args.force:
        reason = "forced"

    meta = {
        "shouldBuild": should_build,
        "reason": reason,
        "version": version,
        "versionName": resolved["versionName"],
        "versionCode": version_code,
        "patchRevision": patch_revision,
        "source": "APKPure",
        "sourcePage": SOURCE_PAGE,
        "officialSignerSha256": pinned_signer,
        "apk": {
            "url": resolved["url"],
            "sha256": digest,
            "size": resolved["size"],
            "file": resolved["file"],
            "signerSha256": resolved["signerSha256"],
        },
        "lastBuilt": last_built or None,
    }
    args.output.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    write_github_output(
        {
            "should_build": should_build,
            "version": version,
            "version_name": resolved["versionName"],
            "version_code": version_code,
            "patch_revision": patch_revision,
            "reason": reason,
        }
    )
    log(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
