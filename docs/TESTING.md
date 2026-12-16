# Testing AA A1 XploreTV GO

Do not test the moving-vehicle behavior while driving. Use a parked, safe area,
or have a passenger operate the phone.

## 1. Static verification

The build script verifies these automatically:

```text
package = com.aa.a1xploretvgo
versionName = <upstream>-a1xplore.<revision>
versionCode = upstreamVersionCode * 10 + revision
application appCategory = game (0)
launcher activity has android.intent.category.CAR_LAUNCHER
both arm64-v8a and armeabi-v7a native libraries are present
DRM APPLICATION_NAME value is still bg.a1.android.xploretv
APK is signed by the release key
```

Manual check:

```bash
aapt2 dump badging dist/AA-A1-XploreTV-GO-*.apk
aapt2 dump xmltree --file AndroidManifest.xml dist/AA-A1-XploreTV-GO-*.apk | grep -E 'appCategory|CAR_LAUNCHER'
apksigner verify --print-certs dist/AA-A1-XploreTV-GO-*.apk
sha256sum dist/AA-A1-XploreTV-GO-*.apk
```

To inspect the DRM string in the built APK:

```bash
unzip -p dist/AA-A1-XploreTV-GO-*.apk 'classes*.dex' | strings | grep -A2 APPLICATION_NAME
```

The value must remain `bg.a1.android.xploretv`.

## 2. Phone install test

1. Install AA A1 XploreTV GO on a phone that already has the official A1 Xplore
   TV GO app.
2. Confirm both apps appear in the phone launcher with different icons and
   labels.
3. Open AA A1 XploreTV GO on the phone.
4. Sign in with the native A1 login.
5. Open a live channel and an on-demand item.
6. Play content on the phone.
7. Confirm the official app still opens and plays while the clone is installed.
8. If possible, run both apps and confirm they do not interfere with each other.

## 3. Android Auto test

### Desktop Head Unit (DHU)

You can test without the car using the Android Auto Desktop Head Unit.

Prerequisites:

- USB debugging enabled on the phone.
- Phone unlocked.
- Official Android Auto installed and updated.
- Android Auto developer mode enabled.
- **Unknown sources** enabled.
- **Add new cars to Android Auto** enabled.
- AA A1 XploreTV GO installed.

On the phone:

1. Settings, About device, Version, tap **Build number** seven times.
2. Settings, System, Developer options, enable **USB debugging**.
3. Connect the phone to the PC with a data cable.
4. Accept the **Allow USB debugging** prompt.
5. Open Android Auto, three-dot menu, **Start head unit server**.
6. Confirm the head unit server notification is showing.

On the PC:

```powershell
adb devices
# Must show: <serial>  device
# If it shows "unauthorized", accept the prompt on the phone.
# If it is empty, USB debugging or the ADB driver is not working.

adb forward tcp:5277 tcp:5277
cd "$env:LOCALAPPDATA\Android\Sdk\extras\google\auto"
.\desktop-head-unit.exe -c "C:\path\to\repo\tools\dhu_1280x720.ini"
```

The DHU window is the emulated car screen. Click it to simulate touch.

If the DHU is blank, close it, stop and restart the head unit server, re-run
`adb forward`, and start the DHU again. Accept any permission prompts on the
phone.

### Test AA A1 XploreTV GO

1. Log in on the phone before starting DHU, so the DHU session is already signed
   in.
2. In the DHU app launcher, open **AA A1 XploreTV GO**.
3. Test touch, scrolling, playback, audio, and subtitles.
4. In the terminal where DHU is running, type:

```text
screenshot dhu-parked.png
```

### If the DHU mouse cannot scroll

The login screen is scrollable, but the DHU window must be focused and the
content area must be tall enough. The current `tools/dhu_1280x720.ini` uses the
full 1280x720 area.

1. Restart DHU with the current config and explicit touch mode:

```powershell
cd "$env:LOCALAPPDATA\Android\Sdk\extras\google\auto"
.\desktop-head-unit.exe -i touch -c "C:\path\to\repo\tools\dhu_1280x720.ini"
```

2. Click once inside the DHU screen to focus it.
3. Hold the left mouse button and drag **up** from the lower half of the screen,
   then release. Use `config\default.ini` (800x480) if 720p is too large.

If mouse drag still does nothing, inject the swipe directly into the Android Auto
display with ADB:

```powershell
.\tools\aa-input.ps1 -Action up
```

Other actions:

```powershell
.\tools\aa-input.ps1 -Action down
.\tools\aa-input.ps1 -Action tap -X 640 -Y 430
.\tools\aa-input.ps1 -Action back
.\tools\aa-input.ps1 -Action screenshot
```

The script finds the `NativeDisplay:ComponentInfo{com.aa.a1xploretvgo...}`
display automatically. You can also pass `-DisplayId <id>`. If PowerShell blocks
the script, run it with:

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\aa-input.ps1 -Action up
```

### Test the driving block

The DHU console accepts the following commands:

```text
restrict all      # simulate driving / UX restrictions (Shift+U)
restrict none     # simulate parked (U)
```

Test:

1. With `restrict none`, start playback in AA A1 XploreTV GO.
2. Type `restrict all`.
3. Confirm the app is covered or blocked and cannot be interacted with.
4. Confirm audio pauses.
5. Type `restrict none` and confirm the app is usable again.
6. Take a screenshot with `screenshot dhu-driving.png`.

You can also try sensor-based simulation:

```text
parking_brake engaged false
gear 100
speed 10
```

`speed` is in metres per second, so `10` is 36 km/h. The
`tools/dhu_1280x720.ini` file enables the speed, parking-brake, and gear
sensors.

Useful DHU commands: `help`, `keycode home`, `keycode back`, `tap x y`, `quit`.

If the app does not appear in the DHU launcher:

- Confirm **Unknown sources** is enabled in Android Auto developer settings.
- Reboot the phone and reconnect.
- Confirm `adb shell pm list packages | findstr a1xploretv` shows
  `com.aa.a1xploretvgo`.
- Update Android Auto.
- The DHU may lag behind the car's head unit for the newest parked-app behavior;
  the car remains the definitive test.

## 4. Parked-state enforcement test

With the car stationary and in a safe area:

1. Start playback in AA A1 XploreTV GO.
2. Release the parking brake or put the car in drive so Android Auto reports
   movement.
3. Confirm the app is covered by Android Auto's driving overlay and cannot be
   interacted with.
4. Confirm audio pauses. If audio continues, record it; a small pause hook may be
   needed.
5. Stop, park, and confirm the app becomes usable again.
6. Try launching it from the Android Auto launcher while moving; it should be
   blocked.

Do not attempt to bypass the overlay.

## 5. Update test

1. Build a new APK with a higher patch revision.
2. Install it over the existing APK.
3. Confirm it updates without uninstalling and that login and local data are
   preserved.
4. Confirm the official app is unaffected.

## 6. Login check

- Confirm the login screen uses the native A1 login.
- Confirm no Google, Facebook, or Apple login button was added by this project.
- Sign in with a valid A1 Xplore TV GO account.
- Confirm the official app can still sign in with the same account.

## 7. DRM and playback check

1. Play a live channel.
2. Play an on-demand title.
3. Pause, resume, seek, and change audio or subtitle tracks.
4. If a DRM error appears, confirm the official app still plays the same
   content.
5. Record the error and the device model in an issue. Do not ask for DRM
   bypasses. The project does not remove or weaken DRM.
