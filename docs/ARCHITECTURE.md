# Architecture

## Why a clone?

A1 Xplore TV GO is distributed as an Android APK and its source is not public,
so AA A1 XploreTV GO cannot be compiled from source. It is built by unpacking
the official APK, changing its identity and Android Auto metadata, rebuilding,
and re-signing it.

The package is changed to `com.aa.a1xploretvgo` so the official app and the
Android Auto build can be installed at the same time.

## APK changes

### Identity

- Manifest package: `bg.a1.android.xploretv` to `com.aa.a1xploretvgo`
- Label: `Xplore TV` to `AA A1 XploreTV GO`
- Icon: AA A1 XploreTV GO icon overlay
- Package-scoped authorities, permissions, and providers renamed in
  `AndroidManifest.xml`:
  - `*.DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION`
  - `*.androidx-startup`
  - `*.ProcessLaunchProvider`
  - `*.firebaseperfprovider`
  - `*.firebaseinitprovider`
  - `*.customactivityoncrashinitprovider`
  - `*.com.squareup.picasso`

Only `AndroidManifest.xml` package references are renamed. Smali code is
deliberately not rewritten.

### Android Auto

- `<application android:appCategory="game">`
- `android.intent.category.CAR_LAUNCHER` on the launcher activity
- No `distractionOptimized` metadata
- `density` added to the launcher activity's `configChanges`

Android Auto treats the app as a parked game. The OS enforces parked-only use;
the app does not implement its own speed or GPS check.

### DRM

The official app uses the Viaccess-Orca player and native playback libraries.
The DRM configuration sets `APPLICATION_NAME` to `bg.a1.android.xploretv` in
smali. That value is intentionally left unchanged.

AA A1 XploreTV GO does not remove, bypass, or weaken DRM. It does not patch the
native libraries. A different package name or signing certificate can still
cause a DRM or playback failure on some accounts. If that happens, use the
official app.

### No local server

Unlike some other Android Auto clones, A1 Xplore TV GO does not run a local
streaming server, so there is no port to move and no port conflict with the
official app.

## Versioning

```text
versionName = <upstream>-a1xplore.<revision>
versionCode = <upstreamVersionCode> * 10 + <revision>
```

The multiplier keeps rebuilds of the same upstream version installable over each
other.

## Build pipeline

1. `scripts/resolve_upstream.py` runs
   `apkeep -l -a bg.a1.android.xploretv -d apk-pure` to list APKPure versions.
2. It selects the highest version and downloads it with
   `apkeep -a bg.a1.android.xploretv@<version> -d apk-pure`.
3. It reads the package name, versionCode, and versionName with `aapt2`.
4. It verifies the signer certificate against the pinned Mobiltel EAD SHA-256.
5. It records the APK SHA-256. A different hash for the same version triggers a
   rebuild.
6. If APKPure is unreachable, it falls back to the pinned `versions.json`
   version. A manually supplied APK URL is also supported.
7. `scripts/patch_apk.py` decodes the APK, patches the manifest, label, and
   icon, rebuilds, aligns to 16 KB pages, signs, and verifies.
8. The workflow creates a GitHub Release and updates `versions.json`.

The pipeline runs on the 1st and 15th of each month, plus manual dispatch.

## Security model

- The official APK is never committed.
- APKPure is a third-party mirror. The downloaded file is never trusted on its
  own.
- The upstream signer certificate is pinned. A mirror cannot silently replace
  the APK with a different build signed by another key.
- The package name is checked before the build. A wrong app is rejected.
- Upstream and output hashes are published.
- The AA A1 XploreTV GO signing key is stored only in GitHub Actions secrets and
  offline backups.
- No DRM code, key, or license is removed, bypassed, or weakened.

## Known limitations

- Android 15 or newer is required for Android Auto parked apps.
- DRM playback may fail on some accounts after the package rename.
- The app UI is the phone UI; it may letterbox or feel cramped on some head
  units.
- A1 may change its manifest, launcher activity, resources, or DRM code in a
  future release. The scripts fail loudly rather than producing a broken APK.
- Android Auto may change its parked-app rules in a future version.
- Video playback depends on the player rendering correctly on the projected
  display.
- Audio pause on driving depends on the app's activity lifecycle; test it and
  report issues.
