# Agent Instructions

## Text style

- Do not use em dashes (U+2014) or en dashes (U+2013) in repository text. Use commas, colons, parentheses, or regular hyphens.
- Do not mention specific vehicle brands or models. Use generic wording such as "the car", "the head unit", or "the vehicle".
- Keep README and documentation generic for all vehicles.

## Product rules

- AA A1 XploreTV GO is an unofficial Android Auto build of A1 Xplore TV GO for Android.
- Keep the package name `com.aa.a1xploretvgo` so it installs next to the official app.
- Keep Android Auto parked-only enforcement intact: `appCategory=game`, `CAR_LAUNCHER`, no `distractionOptimized`, no bypass.
- Login is the native A1 Xplore TV GO login only. Do not add Google, Facebook, or Apple login, and do not spoof signing key hashes.
- Do not add code that allows video playback while the car is moving.
- Do not rename, patch, or remove the DRM `APPLICATION_NAME` value in the Viaccess-Orca player. It must stay `bg.a1.android.xploretv`.
- Do not rewrite smali package strings. The only smali copy of the official package is the DRM application name. Manifest attributes are the only package references that may be renamed.

## Build and release

- There is one universal APK for `arm64-v8a` and `armeabi-v7a`.
- Keep `versionCode = upstreamVersionCode * 10 + patchRevision`.
- Use the APKPure copy of the official A1 APK as the source, downloaded with `apkeep`, and verify the pinned Mobiltel EAD signer certificate and SHA-256 hashes.
- Never trust APKPure blindly. A downloaded APK that is not signed by the pinned Mobiltel EAD certificate must be rejected.
- Do not commit upstream APKs, signing keys, or build outputs.
- Keep the repository marked as a public beta until the maintainer changes that status.
- Preserve the non-profit, as-is, no-liability disclaimer.

## Icon

- The icon is based on the A1 Xplore TV GO launcher icon with an AA badge added. A1's logo and trademarks belong to A1 Bulgaria.
- Source image: `overlay/source-icon.png`.
- Regenerate icons with `python scripts/make_icon.py`.
- Keep the transparent safe margin for the adaptive icon.
