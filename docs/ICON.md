# Launcher icon

The icon is based on the A1 Xplore TV GO launcher artwork, with an "AA" badge
added by the maintainer. It is not original artwork. A1's logo and trademarks
belong to A1 Bulgaria. It is used here for an unofficial, non-commercial clone.

## Source

- Source image: `overlay/source-icon.png`
- Format: PNG, 512x512, RGBA
- Content: the official launcher artwork with a dark rounded AA badge in the
  top-left corner
- Background: white, matching the adaptive icon background
- Generator: `scripts/make_icon.py`
- Library: Pillow

The source is opaque, so the generator does not trim a transparent border. It
scales the artwork and adds the correct margins for each icon type.

## Generated files

| File | Size | Purpose |
| --- | --- | --- |
| `overlay/icon-preview.png` | 512x512 | README preview |
| `overlay/res/drawable-nodpi/ic_launcher_foreground.png` | 432x432 | Adaptive icon foreground |
| `overlay/res/drawable-nodpi/ic_launcher_monochrome.png` | 432x432 | Android themed icon |
| `overlay/res/mipmap-mdpi/ic_launcher.webp` | 48x48 | Legacy icon |
| `overlay/res/mipmap-hdpi/ic_launcher.webp` | 72x72 | Legacy icon |
| `overlay/res/mipmap-xhdpi/ic_launcher.webp` | 96x96 | Legacy icon |
| `overlay/res/mipmap-xxhdpi/ic_launcher.webp` | 144x144 | Legacy icon |
| `overlay/res/mipmap-xxxhdpi/ic_launcher.webp` | 192x192 | Legacy icon |

## Layout rules

- Legacy icons: a white rounded square with the artwork inside. The corner radius
  is 22 percent of the icon size.
- Adaptive foreground: the visible artwork is scaled to 300 px inside the 432 px
  foreground. This keeps the badge and the artwork inside a circular launcher
  mask.
- Monochrome icon: a white silhouette taken from the non-white parts of the
  source. The AA letters appear as negative space inside the badge.
- The adaptive background color is white (`#ffffffff`), set by
  `scripts/patch_apk.py` in `res/values/colors.xml`.

## Replacing the icon

1. Replace `overlay/source-icon.png` with a new square image. A 512x512 or
   1024x1024 source is recommended.
2. Run:

```powershell
python scripts/make_icon.py
```

3. Build the APK normally. The build script removes the upstream icon resources
   and copies `overlay/res` into the decoded APK.

If the new artwork has a different shape, adjust `LEGACY_CORNER_RATIO`,
`LEGACY_CONTENT_RATIO`, or `ADAPTIVE_CONTENT_RATIO` in `scripts/make_icon.py`.
