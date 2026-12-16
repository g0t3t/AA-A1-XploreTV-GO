#!/usr/bin/env python3
"""Generate GitHub release notes for an AA A1 XploreTV GO build."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APK_PREFIX = "AA-A1-XploreTV-GO-"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--meta", type=Path, default=ROOT / "build-meta.json")
    parser.add_argument("--dist", type=Path, default=ROOT / "dist")
    parser.add_argument("--output", type=Path, default=ROOT / "release-notes.md")
    args = parser.parse_args()

    meta = json.loads(args.meta.read_text(encoding="utf-8"))
    version = meta["version"]
    revision = meta["patchRevision"]
    apk_name = f"{APK_PREFIX}{version}-a1xplore.{revision}.apk"

    summaries: dict[str, dict] = {}
    summary: dict = {}
    expected = f"{APK_PREFIX}{version}-a1xplore.{revision}"
    for path in args.dist.glob(f"{APK_PREFIX}*.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        summaries[data.get("output", "")] = data
        if expected in path.name:
            summary = data

    if not summary:
        summary = next(iter(summaries.values()), {})
    sha = summary.get("sha256") or meta["apk"].get("sha256", "")

    lines: list[str] = []
    lines.append(f"# AA A1 XploreTV GO {version}")
    lines.append("")
    lines.append(
        "Unofficial Android Auto build of A1 Xplore TV GO, cloned as "
        f"`com.aa.a1xploretvgo`. This release is based on upstream A1 Xplore "
        f"TV GO **{version}** and is patch revision **{revision}**."
    )
    lines.append("")
    lines.append("## Download")
    lines.append("")
    lines.append("| APK | versionCode | SHA-256 |")
    lines.append("| --- | --- | --- |")
    lines.append(
        f"| `{apk_name}` | `{summary.get('versionCode', meta.get('versionCode', ''))}` | `{sha}` |"
    )
    lines.append("")
    lines.append(
        "This is a **universal APK** for both `arm64-v8a` and `armeabi-v7a`."
    )
    lines.append("")
    lines.append("## Upstream integrity")
    lines.append("")
    lines.append(f"- APKPure page: {meta['sourcePage']}")
    lines.append(f"- Pinned Mobiltel EAD signer SHA-256: `{meta['officialSignerSha256']}`")
    lines.append(f"- Upstream APK SHA-256: `{meta['apk'].get('sha256', '')}`")
    if summary.get("signerSha256"):
        lines.append(f"- Release APK signer SHA-256: `{summary['signerSha256']}`")
    lines.append("")
    lines.append("## Install")
    lines.append("")
    lines.append("1. Download the APK.")
    lines.append("2. Install it next to the official A1 Xplore TV GO app.")
    lines.append("3. Enable Android Auto developer mode and **Unknown sources**.")
    lines.append("4. Connect to the car and open **AA A1 XploreTV GO** while parked.")
    lines.append("5. Sign in with your A1 Xplore TV GO account.")
    lines.append("")
    lines.append(
        "Requires **Android 15+** for Android Auto parked-app support and a valid "
        "A1 Xplore TV GO subscription. Login is the native A1 login only. "
        "Google, Facebook, and Apple login are not offered or added."
    )
    lines.append("")
    lines.append("## DRM")
    lines.append("")
    lines.append(
        "The Viaccess-Orca player is not modified. Its DRM "
        "`APPLICATION_NAME` stays `bg.a1.android.xploretv`. A different package "
        "name or signing certificate can still cause a DRM or playback failure "
        "on some accounts. If that happens, use the official app. Do not ask for "
        "DRM bypasses."
    )
    lines.append("")
    lines.append("## Safety")
    lines.append("")
    lines.append(
        "AA A1 XploreTV GO is a parked app. Android Auto blocks it while the "
        "vehicle is moving. Do not watch video while driving and do not attempt "
        "to bypass Android Auto's safety restrictions. Use only while parked or "
        "as a passenger."
    )
    lines.append("")
    lines.append("## Disclaimer")
    lines.append("")
    lines.append(
        "AA A1 XploreTV GO is an unofficial, non-profit, open-source project. It "
        "is not affiliated with A1 Bulgaria, Mobiltel EAD, Zappware, Google, "
        "Android Auto, Viaccess-Orca, or any vehicle manufacturer. It is provided "
        "**as-is**, without warranty. The maintainers take no responsibility or "
        "liability for damage, accidents, traffic violations, data loss, account "
        "action, or legal issues. You must comply with A1's terms and all "
        "applicable laws. A1's name, logo, and app belong to their respective "
        "owners."
    )
    lines.append("")
    lines.append("See the repository README and DISCLAIMER.md for the full text.")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("Built automatically by GitHub Actions.")
    lines.append("")

    args.output.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
