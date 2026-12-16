# Publishing to GitHub

This repository is prepared for GitHub. It has a single initial commit, no
remote, and no personal data in its history.

The following local files are gitignored and are never pushed:

- `keys/` (signing keystore and passwords)
- `dist/` (built APKs)
- `upstream/` (downloaded official APKs)
- `.work/` (build scratch space)
- `build-meta.json`
- `release-notes.md`
- `__pycache__/` and `*.pyc`
- `*.apk`, `*.idsig`, `*.jks`, `*.keystore`

Do not upload the repository folder as a ZIP. Use `git push` so the ignored
files stay out.

## 1. Create the repository

Using the GitHub CLI:

```bash
gh repo create <your-account>/AA-A1-XploreTV-GO --public --source=. --remote=origin --push
```

Use `--private` instead of `--public` if the repository should not be public.

Or create it in the GitHub web interface, then:

```bash
git remote add origin https://github.com/<your-account>/AA-A1-XploreTV-GO.git
git push -u origin main
```

## 2. Add Actions secrets

Add these in **Settings, Secrets and variables, Actions**:

| Secret | Value |
| --- | --- |
| `ANDROID_KEYSTORE_BASE64` | Contents of `keys/keystore.base64.txt` |
| `ANDROID_KEYSTORE_PASSWORD` | Value from `keys/secrets.env` |
| `ANDROID_KEY_ALIAS` | `a1xplore` |
| `ANDROID_KEY_PASSWORD` | Value from `keys/secrets.env` |

With the GitHub CLI, from the repository root:

```powershell
$sec = Get-Content keys\secrets.env
$ksPass = (($sec | Where-Object { $_ -like 'ANDROID_KEYSTORE_PASSWORD=*' }) -split '=', 2)[1]
$keyPass = (($sec | Where-Object { $_ -like 'ANDROID_KEY_PASSWORD=*' }) -split '=', 2)[1]

gh secret set ANDROID_KEYSTORE_BASE64 --body (Get-Content keys\keystore.base64.txt -Raw)
gh secret set ANDROID_KEYSTORE_PASSWORD --body $ksPass
gh secret set ANDROID_KEY_ALIAS --body "a1xplore"
gh secret set ANDROID_KEY_PASSWORD --body $keyPass
```

The password values are read from the local file and are not printed.

## 3. Run the first build

Open **Actions, Build AA A1 XploreTV GO, Run workflow** and set:

- `force`: `true`

The workflow downloads the official APK from APKPure with `apkeep`, verifies the
Mobiltel EAD signing certificate, builds the universal APK, verifies it, and
publishes a GitHub Release. It also commits the updated `versions.json`.

## 4. Check the result

- The workflow run is green.
- A release exists with the APK and `SHA256SUMS.txt`.
- `versions.json` contains the new `lastBuilt` entry.
- The release certificate fingerprint matches the value in `keys/SETUP.txt`.

## Notes

- If APKPure blocks the GitHub Actions runner, run the workflow manually with
  `apk_url` pointing to a universal APK mirror. The upstream signer is still
  checked.
- Do not add the signing key, upstream APK, or build output to git.
- Keep the `keys/` folder backed up offline. If it is lost, future APKs cannot
  be installed over existing ones.
