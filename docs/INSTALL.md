# Install AA A1 XploreTV GO

## 1. Pick the APK

There is one universal APK for both `arm64-v8a` and `armeabi-v7a`. You do not
need to choose an ABI.

The file is named like:

```text
AA-A1-XploreTV-GO-<upstream>-a1xplore.<revision>.apk
```

## 2. Install next to A1 Xplore TV GO

AA A1 XploreTV GO has package `com.aa.a1xploretvgo`, so it installs
**alongside** the official `bg.a1.android.xploretv` app. You do not need to
uninstall the official app.

1. Download the APK from the latest GitHub Release.
2. Open it on the phone.
3. Allow the browser or file manager to install unknown apps when prompted.
4. Install.
5. Open AA A1 XploreTV GO once on the phone and sign in with your native A1
   account.

## 3. Enable Android Auto unknown sources

Android Auto only shows sideloaded apps after developer mode is enabled.

1. Open the **Android Auto** app on the phone.
2. Scroll to the bottom and tap **Version** 10 times.
3. When developer mode is enabled, open the three-dot menu.
4. Open **Developer settings**.
5. Enable **Unknown sources**.
6. Reboot the phone if AA A1 XploreTV GO does not appear.

## 4. Connect and launch

1. Connect to the car with Android Auto (wireless or USB).
2. Open the Android Auto app launcher.
3. Start **AA A1 XploreTV GO** while the car is parked.
4. Sign in and pick something to watch.

The app may take a few seconds to start on the first launch.

## 5. Driving behavior

AA A1 XploreTV GO is declared as a game, so Android Auto:

- blocks launching it while the vehicle is moving;
- covers or blocks it if the car starts moving;
- pauses the activity when the car moves.

This is enforced by Android Auto, not by a GPS check in the app. Do not attempt
to bypass it.

## Troubleshooting

### AA A1 XploreTV GO is not in the Android Auto launcher

- Confirm the phone is on **Android 15 or newer**.
- Update Android Auto from the Play Store.
- Confirm **Unknown sources** is enabled in Android Auto developer settings.
- Confirm the app is installed in the main phone profile, not a work profile.
- Reboot the phone and reconnect.
- Confirm the official app did not replace the clone. They have different
  package names; both should be listed in phone settings.

### The app opens on the phone but not on the car

- Check the phone's Android Auto settings and developer options.
- Try a USB cable to rule out wireless projection issues.
- Check that the head unit supports third-party or parked apps.

### Login fails

- Use the native A1 login.
- Google, Facebook, and Apple login are not supported in the clone.
- Confirm the official app can sign in with the same account on the phone.
- Confirm the subscription is active and the device limit is not reached.
- If the account was created with a social login, use the official app to manage
  it or contact A1 support. The clone does not add social login.

### Playback fails or DRM errors appear

- Confirm the official A1 Xplore TV GO app can play the same content on the
  phone.
- The clone keeps the original DRM application name, but it has a different
  package name and signing certificate. Some DRM configurations can reject that.
- If DRM fails, use the official app. Do not ask for DRM bypasses.

### The app disappears or is blocked while driving

That is expected and intentional. AA A1 XploreTV GO is parked-only.

### Both apps are running

That is supported. They use separate packages and data directories. There is no
local streaming server and no port conflict.

## Uninstall

Uninstalling AA A1 XploreTV GO does not affect the official app. App data for
AA A1 XploreTV GO is removed with it.
