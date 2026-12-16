#!/usr/bin/env python3
"""Build AA A1 XploreTV GO by cloning the official A1 Xplore TV GO APK.

This script does not compile the app from source. It unpacks the official APK,
applies the Android Auto manifest changes and the AA identity, rebuilds, aligns,
signs and verifies the result.

The Viaccess-Orca DRM ``APPLICATION_NAME`` constant is deliberately left at
``bg.a1.android.xploretv``. Only the Android package name changes. DRM code and
native libraries are not modified.

Usage:
  python scripts/patch_apk.py \
      --input upstream/bg.a1.android.xploretv@37.1.8.apk \
      --output dist/AA-A1-XploreTV-GO-37.1.8-a1xplore.1.apk \
      --upstream-version 37.1.8 --upstream-version-code 474 \
      --patch-revision 1 --keystore keys/a1xplore-release.jks
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any

ANDROID = "http://schemas.android.com/apk/res/android"
A = f"{{{ANDROID}}}"
ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PACKAGE = "com.aa.a1xploretvgo"
DEFAULT_LABEL = "AA A1 XploreTV GO"
OFFICIAL_PACKAGE = "bg.a1.android.xploretv"
DRM_APPLICATION_NAME = "bg.a1.android.xploretv"
REQUIRED_ABIS = ("arm64-v8a", "armeabi-v7a")
TOOL_ENV_PREFIX = "A1AA"

ET.register_namespace("android", ANDROID)


def log(message: str) -> None:
    print(f"[patch] {message}", flush=True)


def run(
    cmd: list[str],
    *,
    env: dict[str, str] | None = None,
    quiet: bool = False,
) -> subprocess.CompletedProcess:
    log("$ " + " ".join(str(part) for part in cmd))
    proc = subprocess.run(
        [str(part) for part in cmd],
        env=env,
        text=True,
        stdout=subprocess.PIPE if quiet else None,
        stderr=subprocess.STDOUT if quiet else None,
    )
    if quiet and proc.returncode != 0 and proc.stdout:
        print(proc.stdout)
    if proc.returncode != 0:
        raise SystemExit(f"Command failed with exit code {proc.returncode}: {cmd[0]}")
    return proc


def find_build_tool(name: str) -> str:
    env_key = f"{TOOL_ENV_PREFIX}_{name.upper()}"
    if os.environ.get(env_key):
        return os.environ[env_key]

    candidates: list[Path] = []
    sdk_roots = [
        os.environ.get("ANDROID_SDK_ROOT"),
        os.environ.get("ANDROID_HOME"),
        str(Path.home() / "AppData/Local/Android/Sdk"),
        str(Path.home() / "Android/Sdk"),
    ]
    for sdk in filter(None, sdk_roots):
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


def apktool_command(apktool: str | None) -> list[str]:
    tool = apktool or os.environ.get(f"{TOOL_ENV_PREFIX}_APKTOOL") or os.environ.get("APKTOOL_JAR")
    if tool:
        path = Path(tool)
        if path.suffix.lower() == ".jar":
            return ["java", "-jar", str(path)]
        return [str(path)]
    wrapper = shutil.which("apktool")
    if wrapper:
        return [wrapper]
    raise SystemExit("Could not find apktool. Set APKTOOL_JAR or pass --apktool.")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def signer_sha256(apk: Path, apksigner: str) -> str:
    proc = subprocess.run(
        [apksigner, "verify", "--print-certs", str(apk)],
        text=True,
        capture_output=True,
    )
    output = (proc.stdout or "") + "\n" + (proc.stderr or "")
    if proc.returncode != 0:
        print(output)
        raise SystemExit(f"apksigner failed for {apk.name}")
    for line in output.splitlines():
        if "certificate SHA-256 digest" in line:
            return line.rsplit(":", 1)[1].strip()
    print(output)
    raise SystemExit(f"Could not find a signer certificate in {apk.name}")


def apk_badging(apk: Path, aapt2: str) -> str:
    proc = subprocess.run(
        [aapt2, "dump", "badging", str(apk)],
        text=True,
        capture_output=True,
    )
    if proc.returncode != 0:
        print(proc.stderr)
        raise SystemExit(f"aapt2 dump badging failed for {apk.name}")
    return proc.stdout


def verify_input(
    apk: Path,
    expected_signer: str,
    *,
    expected_package: str,
    aapt2: str,
    apksigner: str,
) -> None:
    badging = apk_badging(apk, aapt2)
    first = badging.splitlines()[0] if badging else ""
    if f"name='{expected_package}'" not in first:
        raise SystemExit(
            f"Input APK is not {expected_package}: {first}"
        )
    cert = signer_sha256(apk, apksigner)
    if cert != expected_signer:
        raise SystemExit(
            f"SECURITY: input signer is {cert}, expected {expected_signer}. "
            "Refusing to build from an APK not signed by Mobiltel EAD."
        )
    log(f"Input verified: {expected_package}, signer {cert}")


def patch_manifest(path: Path, package: str, label_resource: str | None) -> dict[str, Any]:
    tree = ET.parse(path)
    root = tree.getroot()
    if root.tag != "manifest":
        raise SystemExit(f"Unexpected manifest root: {root.tag}")

    root.set("package", package)
    app = root.find("application")
    if app is None:
        raise SystemExit("AndroidManifest.xml has no <application>")

    app.set(f"{A}appCategory", "game")

    # Remove anything that would let the app be treated as distraction-optimized.
    for meta in list(app.findall("meta-data")):
        if meta.get(f"{A}name") == "distractionOptimized":
            app.remove(meta)

    launcher_activity = None
    main_filter = None
    for activity in app.findall("activity"):
        for intent_filter in activity.findall("intent-filter"):
            actions = {a.get(f"{A}name") for a in intent_filter.findall("action")}
            categories = {c.get(f"{A}name") for c in intent_filter.findall("category")}
            if (
                "android.intent.action.MAIN" in actions
                and "android.intent.category.LAUNCHER" in categories
            ):
                launcher_activity = activity
                main_filter = intent_filter
                break
        if launcher_activity is not None:
            break

    if launcher_activity is None or main_filter is None:
        raise SystemExit("Launcher activity with MAIN and LAUNCHER not found")

    categories = {c.get(f"{A}name") for c in main_filter.findall("category")}
    if "android.intent.category.CAR_LAUNCHER" not in categories:
        ET.SubElement(
            main_filter,
            "category",
            {f"{A}name": "android.intent.category.CAR_LAUNCHER"},
        )

    if launcher_activity.get(f"{A}exported") != "true":
        launcher_activity.set(f"{A}exported", "true")

    # Display continuity: moving to and from the car display should not recreate
    # the launch activity just because the density changed.
    config_changes = launcher_activity.get(f"{A}configChanges", "")
    if "density" not in config_changes.split("|"):
        launcher_activity.set(
            f"{A}configChanges",
            f"{config_changes}|density" if config_changes else "density",
        )

    # Rename package-scoped authorities, permissions and callback hosts. This
    # only touches AndroidManifest.xml. Smali is deliberately not rewritten
    # because its only copy of the official package is the DRM application name.
    for element in root.iter():
        for key, value in list(element.attrib.items()):
            if isinstance(value, str) and OFFICIAL_PACKAGE in value:
                element.set(key, value.replace(OFFICIAL_PACKAGE, package))

    if label_resource:
        app.set(f"{A}label", label_resource)

    manifest_text = ET.tostring(root, encoding="unicode")
    if OFFICIAL_PACKAGE in manifest_text:
        raise SystemExit(
            "The official package name is still present in AndroidManifest.xml"
        )

    ET.indent(tree, space="    ")
    tree.write(path, encoding="utf-8", xml_declaration=True)
    return {
        "package": package,
        "appCategory": app.get(f"{A}appCategory"),
        "launcherActivity": launcher_activity.get(f"{A}name"),
        "carLauncher": "android.intent.category.CAR_LAUNCHER"
        in {c.get(f"{A}name") for c in main_filter.findall("category")},
        "configChanges": launcher_activity.get(f"{A}configChanges"),
    }


def patch_apktool_yml(path: Path, version_name: str, version_code: int) -> None:
    text = path.read_text(encoding="utf-8")
    text, n_code = re.subn(r"(?m)^(\s*versionCode:\s*).*$", rf"\g<1>{version_code}", text)
    text, n_name = re.subn(r"(?m)^(\s*versionName:\s*).*$", rf"\g<1>{version_name}", text)
    if n_code != 1 or n_name != 1:
        raise SystemExit("Could not update versionInfo in apktool.yml")
    path.write_text(text, encoding="utf-8")


def patch_strings(res: Path, label: str) -> None:
    changed = 0
    for strings in res.glob("values*/strings.xml"):
        text = strings.read_text(encoding="utf-8")
        new, count = re.subn(
            r'(<string\s+name="app_name"[^>]*>).*?(</string>)',
            rf"\g<1>{label}\g<2>",
            text,
        )
        if count:
            strings.write_text(new, encoding="utf-8")
            changed += count
    if changed == 0:
        raise SystemExit("app_name string not found")


def patch_launcher_color(res: Path) -> None:
    colors = res / "values" / "colors.xml"
    if not colors.is_file():
        log("No values/colors.xml; leaving the adaptive background unchanged")
        return
    text = colors.read_text(encoding="utf-8")
    new, count = re.subn(
        r'(<color\s+name="ic_launcher_background">).*?(</color>)',
        r"\g<1>#ffffffff\g<2>",
        text,
    )
    if count:
        colors.write_text(new, encoding="utf-8")
        log("Set ic_launcher_background to white")
    else:
        log("No ic_launcher_background color; leaving the adaptive background unchanged")


def prepare_icons(res: Path, overlay: Path) -> None:
    if not overlay.is_dir():
        log(f"No overlay directory at {overlay}; keeping the upstream icon")
        return

    # The upstream adaptive icon is vector based. Remove it and the legacy
    # bitmaps so resource resolution picks the overlay files without duplicates.
    for stale in list(res.glob("drawable*/ic_launcher_foreground.*")):
        stale.unlink()
    for stale in list(res.glob("drawable*/ic_launcher_monochrome.*")):
        stale.unlink()
    for stale in list(res.glob("mipmap-*/ic_launcher.*")):
        if stale.suffix.lower() in {".png", ".webp", ".jpg", ".jpeg"}:
            stale.unlink()
    for stale in list(res.glob("mipmap-*/ic_launcher_round.*")):
        stale.unlink()

    for source in overlay.rglob("*"):
        if source.is_dir():
            continue
        target = res / source.relative_to(overlay)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)

    monochrome = res / "drawable-nodpi" / "ic_launcher_monochrome.png"
    for adaptive in res.glob("mipmap-anydpi*/ic_launcher.xml"):
        text = adaptive.read_text(encoding="utf-8")
        if monochrome.is_file() and "ic_launcher_monochrome" not in text:
            text = text.replace(
                "</adaptive-icon>",
                '    <monochrome android:drawable="@drawable/ic_launcher_monochrome" />\n'
                "</adaptive-icon>",
            )
            adaptive.write_text(text, encoding="utf-8")

    log(f"Copied overlay resources from {overlay}")


def build_apk(decoded: Path, unsigned: Path, apktool: str | None) -> None:
    if unsigned.exists():
        unsigned.unlink()
    run(apktool_command(apktool) + ["b", str(decoded), "-o", str(unsigned)])


def align_apk(unsigned: Path, aligned: Path, zipalign: str) -> None:
    if aligned.exists():
        aligned.unlink()
    command = [zipalign, "-P", "16", "-f", "4", str(unsigned), str(aligned)]
    log("$ " + " ".join(command))
    proc = subprocess.run(command, text=True, capture_output=True)
    if proc.returncode != 0 and (
        "unknown option" in (proc.stdout or "").lower()
        or "unknown option" in (proc.stderr or "").lower()
    ):
        run([zipalign, "-p", "-f", "4", str(unsigned), str(aligned)])
    elif proc.returncode != 0:
        print(proc.stdout)
        print(proc.stderr)
        raise SystemExit(f"zipalign failed with exit code {proc.returncode}")


def sign_apk(
    aligned: Path,
    output: Path,
    apksigner: str,
    keystore: Path,
    key_alias: str,
    ks_pass: str,
    key_pass: str,
) -> None:
    if output.exists():
        output.unlink()
    env = dict(os.environ)
    env[f"{TOOL_ENV_PREFIX}_KS_PASS"] = ks_pass
    env[f"{TOOL_ENV_PREFIX}_KEY_PASS"] = key_pass
    run(
        [
            apksigner,
            "sign",
            "--ks",
            str(keystore),
            "--ks-key-alias",
            key_alias,
            "--ks-pass",
            f"env:{TOOL_ENV_PREFIX}_KS_PASS",
            "--key-pass",
            f"env:{TOOL_ENV_PREFIX}_KEY_PASS",
            "--min-sdk-version",
            "24",
            "--v1-signing-enabled",
            "true",
            "--v2-signing-enabled",
            "true",
            "--v3-signing-enabled",
            "true",
            "--out",
            str(output),
            str(aligned),
        ],
        env=env,
    )


def verify_output(
    output: Path,
    *,
    package: str,
    label: str,
    version_name: str,
    version_code: int,
    launcher_activity: str,
    apksigner: str,
    aapt2: str,
) -> dict[str, Any]:
    proc = subprocess.run(
        [apksigner, "verify", "--verbose", "--print-certs", str(output)],
        text=True,
        capture_output=True,
    )
    if proc.returncode != 0:
        print(proc.stdout)
        print(proc.stderr)
        raise SystemExit("apksigner verification failed")

    badging = subprocess.run(
        [aapt2, "dump", "badging", str(output)],
        text=True,
        capture_output=True,
    )
    if badging.returncode != 0:
        print(badging.stderr)
        raise SystemExit("aapt2 dump badging failed")

    first = badging.stdout.splitlines()[0] if badging.stdout else ""
    if f"name='{package}'" not in first:
        raise SystemExit(f"Package verification failed: {first}")
    if f"versionCode='{version_code}'" not in first:
        raise SystemExit(f"versionCode verification failed: {first}")
    if f"versionName='{version_name}'" not in first:
        raise SystemExit(f"versionName verification failed: {first}")
    if f"application-label:'{label}'" not in badging.stdout:
        raise SystemExit("Label verification failed")

    native_line = next(
        (line for line in badging.stdout.splitlines() if line.startswith("native-code:")),
        "",
    )
    native_abis = set(re.findall(r"'([^']+)'", native_line))
    missing_abis = [abi for abi in REQUIRED_ABIS if abi not in native_abis]
    if missing_abis:
        raise SystemExit(
            f"Missing native code for: {', '.join(missing_abis)}. Found: {native_line}"
        )

    if f"launchable-activity: name='{launcher_activity}'" not in badging.stdout:
        raise SystemExit("Launcher activity verification failed")

    manifest = subprocess.run(
        [aapt2, "dump", "xmltree", "--file", "AndroidManifest.xml", str(output)],
        text=True,
        capture_output=True,
    )
    if manifest.returncode != 0:
        print(manifest.stderr)
        raise SystemExit("aapt2 dump xmltree failed")

    xmltree = manifest.stdout
    if not re.search(r"appCategory\([^)]*\)=(?:0|0x0)\b", xmltree):
        raise SystemExit("AA game category missing from built manifest")
    if "CAR_LAUNCHER" not in xmltree:
        raise SystemExit("CAR_LAUNCHER missing from built manifest")
    if "distractionOptimized" in xmltree:
        raise SystemExit("distractionOptimized must not be present")
    if OFFICIAL_PACKAGE in xmltree:
        raise SystemExit("Official package name still present in the built manifest")

    with zipfile.ZipFile(output) as archive:
        names = set(archive.namelist())
        for abi in REQUIRED_ABIS:
            if not any(name.startswith(f"lib/{abi}/") and name.endswith(".so") for name in names):
                raise SystemExit(f"No native libraries for {abi}")
        dex_hits = 0
        application_name_hits = 0
        for name in names:
            if re.fullmatch(r"classes\d*\.dex", name):
                data = archive.read(name)
                dex_hits += data.count(DRM_APPLICATION_NAME.encode())
                application_name_hits += data.count(b"APPLICATION_NAME")
        if dex_hits == 0:
            raise SystemExit("DRM APPLICATION_NAME value is missing from the dex files")
        if application_name_hits == 0:
            raise SystemExit("DRM APPLICATION_NAME key is missing from the dex files")

    cert = ""
    verify_output_text = (proc.stdout or "") + "\n" + (proc.stderr or "")
    for line in verify_output_text.splitlines():
        if "certificate SHA-256 digest" in line:
            cert = line.rsplit(":", 1)[1].strip()
            break

    return {
        "output": str(output),
        "size": output.stat().st_size,
        "sha256": sha256(output),
        "package": package,
        "label": label,
        "versionName": version_name,
        "versionCode": version_code,
        "launcherActivity": launcher_activity,
        "abis": sorted(native_abis),
        "signerSha256": cert,
        "drmApplicationName": DRM_APPLICATION_NAME,
        "drmNameOccurrences": dex_hits,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Clone the official A1 Xplore TV GO APK into AA A1 XploreTV GO"
    )
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--upstream-version", required=True)
    parser.add_argument("--upstream-version-code", required=True, type=int)
    parser.add_argument(
        "--patch-revision",
        type=int,
        default=int(os.environ.get(f"{TOOL_ENV_PREFIX}_PATCH_REVISION", "1")),
    )
    parser.add_argument("--package", default=DEFAULT_PACKAGE)
    parser.add_argument("--label", default=DEFAULT_LABEL)
    parser.add_argument("--workdir", type=Path, default=ROOT / ".work")
    parser.add_argument("--overlay", type=Path, default=ROOT / "overlay" / "res")
    parser.add_argument("--apktool", default=None, help="Path to apktool.jar (or set APKTOOL_JAR)")
    parser.add_argument("--zipalign", default=None)
    parser.add_argument("--apksigner", default=None)
    parser.add_argument("--aapt2", default=None)
    parser.add_argument("--keystore", type=Path, required=True)
    parser.add_argument(
        "--key-alias",
        default=os.environ.get(f"{TOOL_ENV_PREFIX}_KEY_ALIAS") or "a1xplore",
    )
    parser.add_argument(
        "--ks-pass",
        default=os.environ.get(f"{TOOL_ENV_PREFIX}_KEYSTORE_PASSWORD", ""),
    )
    parser.add_argument(
        "--key-pass",
        default=os.environ.get(f"{TOOL_ENV_PREFIX}_KEY_PASSWORD", ""),
    )
    parser.add_argument(
        "--expected-signer-sha256",
        default=None,
        help="Upstream signer certificate. Defaults to versions.json.",
    )
    parser.add_argument("--keep-work", action="store_true")
    args = parser.parse_args()

    if not args.input.is_file():
        raise SystemExit(f"Input APK not found: {args.input}")
    if not args.keystore.is_file():
        raise SystemExit(f"Keystore not found: {args.keystore}")
    if not args.ks_pass or not args.key_pass:
        raise SystemExit("Keystore passwords are required (env or --ks-pass/--key-pass)")

    expected_signer = args.expected_signer_sha256
    if not expected_signer:
        versions_path = ROOT / "versions.json"
        if not versions_path.is_file():
            raise SystemExit("versions.json is missing and no expected signer was provided")
        versions = json.loads(versions_path.read_text(encoding="utf-8"))
        expected_signer = versions.get("officialSignerSha256", "")
    if not expected_signer:
        raise SystemExit("No pinned upstream signer certificate was found")

    zipalign = args.zipalign or find_build_tool("zipalign")
    apksigner = args.apksigner or find_build_tool("apksigner")
    aapt2 = args.aapt2 or find_build_tool("aapt2")

    verify_input(
        args.input,
        expected_signer,
        expected_package=OFFICIAL_PACKAGE,
        aapt2=aapt2,
        apksigner=apksigner,
    )

    version_name = f"{args.upstream_version}-a1xplore.{args.patch_revision}"
    version_code = args.upstream_version_code * 10 + args.patch_revision

    work = args.workdir
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    decoded = work / "decoded"
    unsigned = work / "unsigned.apk"
    aligned = work / "aligned.apk"
    args.output.parent.mkdir(parents=True, exist_ok=True)

    log(f"Decoding {args.input.name}")
    run(apktool_command(args.apktool) + ["d", "-f", "-o", str(decoded), str(args.input)])

    log("Patching AndroidManifest.xml")
    manifest_result = patch_manifest(decoded / "AndroidManifest.xml", args.package, None)
    log(json.dumps(manifest_result))

    patch_apktool_yml(decoded / "apktool.yml", version_name, version_code)
    patch_strings(decoded / "res", args.label)
    patch_launcher_color(decoded / "res")
    prepare_icons(decoded / "res", args.overlay)

    log("Rebuilding the universal APK")
    build_apk(decoded, unsigned, args.apktool)

    align_apk(unsigned, aligned, zipalign)
    log("Signing APK")
    sign_apk(
        aligned,
        args.output,
        apksigner,
        args.keystore,
        args.key_alias,
        args.ks_pass,
        args.key_pass,
    )

    result = verify_output(
        args.output,
        package=args.package,
        label=args.label,
        version_name=version_name,
        version_code=version_code,
        launcher_activity=manifest_result["launcherActivity"],
        apksigner=apksigner,
        aapt2=aapt2,
    )
    result["upstreamVersion"] = args.upstream_version
    result["upstreamVersionCode"] = args.upstream_version_code
    result["patchRevision"] = args.patch_revision
    result["inputSha256"] = sha256(args.input)
    result["upstreamSignerSha256"] = expected_signer

    if not args.keep_work:
        shutil.rmtree(work)

    print(json.dumps(result, indent=2))
    summary = args.output.with_suffix(".json")
    summary.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
