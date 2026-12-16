# Signing key

AA A1 XploreTV GO updates only work if every release is signed with the **same
key**. Android will refuse to install an APK signed by a different key over an
existing installation.

## Generate a key (Windows)

```powershell
& "C:\Program Files\Java\jdk-25\bin\keytool.exe" `
  -genkeypair -v `
  -keystore keys/a1xplore-release.jks `
  -storetype PKCS12 `
  -alias a1xplore `
  -keyalg RSA -keysize 4096 -validity 10000 `
  -storepass "YOUR_STRONG_PASSWORD" `
  -keypass "YOUR_STRONG_PASSWORD" `
  -dname "CN=AA A1 XploreTV GO, OU=Release, O=AA A1 XploreTV GO, L=Unknown, ST=Unknown, C=BG"
```

Keep the `.jks` file and both passwords offline. Do not commit them. The
`keys/` directory is ignored by git.

## Key in this workspace

If a key was generated for this workspace, its files are in `keys/`:

| File | Purpose |
| --- | --- |
| `a1xplore-release.jks` | The signing keystore |
| `keystore.base64.txt` | Base64 of the keystore, for the GitHub secret |
| `secrets.env` | Passwords and alias, for local use |
| `SETUP.txt` | Setup notes and certificate fingerprint |

These files are local only and must not be committed.

The certificate SHA-256 fingerprint of the current workspace key is:

```text
c24f66fb5f703f2ca4e7ab9fae3bca72df680dbf944c18a895224559d6388f16
```

If you generate or rotate the key, update this fingerprint in the documentation
and in the README.

## Verify the key

```powershell
& "C:\Program Files\Java\jdk-25\bin\keytool.exe" `
  -list -v -keystore keys/a1xplore-release.jks -alias a1xplore
```

The certificate SHA-256 fingerprint is what users can use to verify releases.

## Add GitHub Actions secrets

In the repository: **Settings, Secrets and variables, Actions, New repository
secret**.

| Secret | Value |
| --- | --- |
| `ANDROID_KEYSTORE_BASE64` | Base64 of the `.jks` file |
| `ANDROID_KEYSTORE_PASSWORD` | Keystore password |
| `ANDROID_KEY_ALIAS` | `a1xplore` |
| `ANDROID_KEY_PASSWORD` | Key password |

PowerShell:

```powershell
[Convert]::ToBase64String([IO.File]::ReadAllBytes("keys/a1xplore-release.jks")) | Set-Clipboard
```

Linux or macOS:

```bash
base64 -w0 keys/a1xplore-release.jks
```

The workflow decodes the secret into `keys/release.jks` for the build and never
commits it.

## Backups

Back up:

- `keys/a1xplore-release.jks`
- `ANDROID_KEYSTORE_PASSWORD`
- `ANDROID_KEY_PASSWORD`
- the alias (`a1xplore`)

If the key is lost, existing users cannot install future APKs over the old one.
They would have to uninstall AA A1 XploreTV GO and lose its local app data.

## Key rotation

Avoid rotating the key. If you must rotate it, publish a new package name or
accept that users need a clean uninstall. Android's signature-lineage rotation
requires the old private key.

## Upstream signing certificate

AA A1 XploreTV GO is built from the APKPure copy of the official A1 Xplore TV GO
APK and verifies that the upstream APK is signed by Mobiltel EAD:

```text
76115e8ee49a78b032409e4e2d06c7707fbfdd287e8b6658fee14091fb5a3617
```

This is **not** the AA A1 XploreTV GO signing key. It is only used to reject
tampered or impersonated upstream downloads. The certificate DN is:

```text
CN=Mobiltel EAD, O=Mobiltel EAD, L=Sofia, C=BG
```
