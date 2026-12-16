# AA A1 XploreTV GO

<p align="center">
  <img src="overlay/icon-preview.png" width="128" alt="AA A1 XploreTV GO icon">
</p>

**AA A1 XploreTV GO is an unofficial, non-profit, open-source Android Auto build of A1 Xplore TV GO.**

It is the official A1 Xplore TV GO Android app cloned under a separate package
(`com.aa.a1xploretvgo`) with Android Auto's parked-app support enabled. The
official A1 Xplore TV GO app stays installed and untouched.

AA A1 XploreTV GO is not affiliated with A1 Bulgaria, Mobiltel EAD, Zappware,
Google, Android Auto, Viaccess-Orca, or any vehicle manufacturer.

> **Project status: public beta.** This is an unofficial, non-commercial
> project. It has been tested on a limited number of phones and head units.
> Behavior may vary by phone, Android Auto version, and head unit.

> **Safety:** AA A1 XploreTV GO is classified by Android Auto as a parked app.
> Android Auto blocks it while the vehicle is moving. Do not watch video while
> driving, and do not attempt to bypass Android Auto's safety restrictions. Use
> it only while parked or as a passenger.

## Why this exists

Google allows **games** to run on the Android Auto head unit while the vehicle
is parked. The same mechanism can host a normal Android app if it declares the
game category and the `CAR_LAUNCHER` intent category. AA A1 XploreTV GO does
exactly that. When the car moves, Android Auto covers or blocks the app. No GPS
hacks, no speed monitoring, no root.

## Features

- A1 Xplore TV GO on the Android Auto display, including touch input.
- Parked-only enforcement by Android Auto itself.
- Installs **alongside** the official A1 Xplore TV GO app.
- One universal APK for `arm64-v8a` and `armeabi-v7a`.
- Native A1 login only. No Google, Facebook, or Apple login is added.
- The Viaccess-Orca DRM application name is not changed.
- Automatic build pipeline that downloads the official APK from APKPure with
  `apkeep` and verifies the Mobiltel EAD signing certificate before building.
- No additional accounts, analytics, or telemetry added by this project.

## Requirements

- An Android phone running **Android 15 or newer** (required for Android Auto
  parked apps).
- A valid A1 Xplore TV GO subscription and A1 account.
- Android Auto installed and updated.
- A head unit that supports Android Auto (wired or wireless).
- Android Auto developer mode and **Unknown sources** enabled.

## Install

1. Download the latest APK from the **Releases** page of this repository.
2. Allow your file manager or browser to install unknown apps, then install the
   APK. It installs next to the official A1 Xplore TV GO app.
3. On the phone, open **Android Auto** settings:
   - Tap **Version** at the bottom 10 times to enable developer mode.
   - Open the three-dot menu, then **Developer settings**.
   - Enable **Unknown sources**.
4. Connect the phone to the car (wireless or USB).
5. Open the Android Auto app launcher and start **AA A1 XploreTV GO** while
   parked.
6. Sign in with your **A1 Xplore TV GO** account.

Full instructions: [docs/INSTALL.md](docs/INSTALL.md).

## Important notes

- **Both apps can coexist.** AA A1 XploreTV GO uses package
  `com.aa.a1xploretvgo` and its own data directory. The official app is not
  modified.
- **The DRM application name is unchanged.** The Viaccess-Orca player still
  reports `bg.a1.android.xploretv`. The package name and signing certificate are
  different, so some accounts may still see a DRM or playback failure. If that
  happens, use the official app.
- **Native login only.** Google, Facebook, and Apple login are not supported.
  Do not expect social login to work in the clone.
- **No OTA or self-update.** The GitHub Actions pipeline builds a new APK when A1
  publishes a new version. Download the new APK from Releases and install it
  over the old one; app data is preserved.

## Known limitations

- Requires Android 15 or newer for Android Auto parked apps.
- Requires Android Auto developer mode and **Unknown sources**.
- DRM playback may fail on some accounts after the package rename.
- The app uses its phone layout; it may letterbox or feel cramped on some head
  units.
- Head-unit layout, touch behavior, and playback may vary by phone and head
  unit.
- APKPure is a third-party mirror. Every download is checked against the pinned
  Mobiltel EAD certificate, but the mirror itself is not trusted.
- No OTA updates. Install new releases manually.
- This project publishes modified A1 APKs and may be removed on request.

## How it works

`scripts/patch_apk.py`:

1. Verifies the input APK package name and Mobiltel EAD signing certificate.
2. Unpacks it with Apktool.
3. Changes the package to `com.aa.a1xploretvgo`, renames package-scoped
   providers, permissions, and authorities, and changes the app label and icon.
4. Adds `android:appCategory="game"` and
   `android.intent.category.CAR_LAUNCHER` to the launcher activity.
5. Removes `distractionOptimized` metadata if it exists.
6. Rebuilds, aligns to 16 KB pages, signs with the release key, and verifies the
   result.
7. Verifies that the Viaccess-Orca DRM `APPLICATION_NAME` value is still
   `bg.a1.android.xploretv`.

The player, native DRM libraries, and DRM configuration are not modified.

The launcher icon is based on the A1 Xplore TV GO launcher artwork with an AA
badge added. A1's logo and trademarks belong to A1 Bulgaria. See
[docs/ICON.md](docs/ICON.md).

More detail: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Automatic builds

The workflow in `.github/workflows/build.yml` runs on:

- the **1st and 15th** of each month at 03:00 UTC, and
- manual `workflow_dispatch`.

It lists the available APKPure versions with `apkeep`, downloads the newest
version, verifies the package name and signer certificate, checks the SHA-256
against `versions.json`, builds the APK, verifies it, and publishes a GitHub
Release.

### Manual upstream override

If APKPure is stale, unreachable, or returns a broken file, run
**Actions, Build AA A1 XploreTV GO, Run workflow** and provide:

- `version`: the upstream version, for example `37.1.8`
- `apk_url`: an optional direct APK URL to use instead of `apkeep`
- `force`: optional, to rebuild an unchanged version

The pipeline still verifies the pinned Mobiltel EAD certificate before using the
APK.

First push, repository creation, and secret setup are covered in
[docs/GITHUB.md](docs/GITHUB.md).

### Repository secrets

Add these in **Settings, Secrets and variables, Actions**:

| Secret | Value |
| --- | --- |
| `ANDROID_KEYSTORE_BASE64` | Base64 of your `.jks` file |
| `ANDROID_KEYSTORE_PASSWORD` | Keystore password |
| `ANDROID_KEY_ALIAS` | Key alias (default `a1xplore`) |
| `ANDROID_KEY_PASSWORD` | Key password |

See [docs/SIGNING.md](docs/SIGNING.md) for generating and backing up the key.
**Back up the keystore.** If it is lost, future APKs cannot be installed over
existing ones; users would have to uninstall and lose app data.

AA A1 XploreTV GO release certificate SHA-256 (the current workspace key):

```text
c24f66fb5f703f2ca4e7ab9fae3bca72df680dbf944c18a895224559d6388f16
```

Verify a download with:

```bash
apksigner verify --print-certs AA-A1-XploreTV-GO-*.apk
```

The release notes include the upstream SHA-256, the pinned upstream signer, and
the built APK SHA-256.

## Local build (Windows)

```powershell
# Java 21+, Python 3.12+, Android build-tools 36.1.0, Apktool 2.12.1, apkeep
python -m pip install -r requirements.txt

$env:APKTOOL_JAR = "C:\Windows\apktool.jar"
$env:A1AA_KEYSTORE_PASSWORD = "..."
$env:A1AA_KEY_PASSWORD = "..."
$env:A1AA_APKEEP = "$env:TEMP\apkeep.exe"

# Download and verify the upstream APK from APKPure.
python scripts/resolve_upstream.py --output build-meta.json

# Build, sign and verify the universal APK.
python scripts/patch_apk.py `
  --input "upstream/bg.a1.android.xploretv@37.1.8.apk" `
  --output "dist/AA-A1-XploreTV-GO-37.1.8-a1xplore.1.apk" `
  --upstream-version 37.1.8 `
  --upstream-version-code 474 `
  --patch-revision 1 `
  --keystore "keys/a1xplore-release.jks"
```

The build script verifies the input package and signer, then verifies the output
package, version, app category, `CAR_LAUNCHER`, both ABIs, the preserved DRM
application name, and the final signature before it reports success.

## Versioning

- Upstream version: `37.1.8`
- AA A1 XploreTV GO version: `37.1.8-a1xplore.1`
- Android `versionCode`: `upstreamVersionCode * 10 + patchRevision`

The multiplier guarantees that a rebuild of the same upstream version still
installs over the previous build.

## Security

- Upstream APKs are **never committed** to this repository. They are downloaded
  during the build.
- Every upstream APK must match the pinned Mobiltel EAD signing certificate.
- The APKPure copy is not trusted blindly. A wrong package or a different signer
  is rejected. APKPure has been reported to distribute modified apps; a modified
  APK cannot pass the Mobiltel EAD signer check without the private key.
- Upstream and output SHA-256 hashes are recorded in release notes and
  `SHA256SUMS.txt`.
- The AA A1 XploreTV GO signing key lives only in GitHub Actions secrets and in
  the maintainer's offline backup.
- No DRM code, key, or license is removed, bypassed, or weakened.

## Disclaimer

This project is **non-profit, open source, and provided as-is**, without any
warranty. It is an unofficial modification of the A1 Xplore TV GO Android APK.
It is not affiliated with, endorsed by, or supported by A1 Bulgaria, Mobiltel
EAD, Zappware, or Viaccess-Orca. A1's name, logo, and app belong to their
respective owners.

By downloading or using AA A1 XploreTV GO you accept that:

- You use it entirely at your own risk.
- The maintainers take **no responsibility or liability** for any damage,
  accident, traffic violation, data loss, account action, or legal issue.
- You must comply with A1's terms of service and all applicable laws.
- You must not watch video while driving. AA A1 XploreTV GO is for parked or
  passenger use only.
- It does not bypass Android Auto's driving restrictions; it relies on them.
- The project may be discontinued or removed at any time.

Read the full [DISCLAIMER.md](DISCLAIMER.md).

## License

The scripts and documentation in this repository are released under the MIT
License. The MIT License does **not** apply to the A1 Xplore TV GO APK or to
A1's trademarks. See [LICENSE](LICENSE).
