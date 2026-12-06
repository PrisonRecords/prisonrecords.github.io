# Game of Loans for Android

The APK contains the same English and Spanish game pages as the desktop download. The first launch uses Spanish on a Spanish-language phone and English elsewhere. The language button works in either direction. Game chapters, artwork and sound run offline. Tapping a documentary source opens it in the phone’s web browser.

The package requests no Android permissions. It uses the system file picker when you save or load a chapter JSON file. The same save format works in the desktop game. The optional live Nora camera and voice booth is part of the desktop studio.

## Install the review build

Use Android 8.0 or later with a current Android System WebView. Open the APK using your file manager and follow the device’s installation prompt. Managed devices may restrict sideloading. Keep the signing fingerprint shown in the release notes if you want to verify the package.

## Instalar y jugar en español

Abre el APK con el gestor de archivos de Android y sigue las indicaciones de instalación. En un teléfono configurado en español, la partida comienza en español. También puedes pulsar **Español** en el juego. Para pasar tu partida al escritorio, guarda el archivo JSON y ábrelo en la versión de escritorio. Las fuentes documentales se abren en el navegador del teléfono.

## Rebuild from the editable source

Install Python 3.9+, a JDK with `javac`, Android SDK Platform 35, and Android SDK Build Tools 35.0.0. Point `ANDROID_HOME` at that Android SDK. Build the current desktop game first. The `--assets` directory must contain its finished `index.html`, `harbor.html` and `offices.html`. The packager checks that all three pages are present. It adds the native save adapter to each page as it builds the APK.

Create a signing key in a private location. Run the following command once and supply the passwords when prompted. Keep the keystore and a backup outside the repository.

```sh
keytool -genkeypair -alias release -keyalg RSA -keysize 3072 -validity 10000 -keystore game-of-loans-release.p12 -storetype PKCS12
```

Set `GAME_APK_STORE_PASSWORD` in your shell environment. If your key uses a different password, also set `GAME_APK_KEY_PASSWORD`. Pass paths suitable for your machine. On Windows, choose a work directory on E: or F: and pass that directory to `--temp-parent` for build intermediates.

```sh
python build-apk.py --assets /path/to/built/game --out Game-of-Loans-Android.apk --keystore /private/path/game-of-loans-release.p12 --alias release
```

The script compiles the activity and icon, packages the pages, aligns the APK, signs it, and verifies the APK signature. It uses Android’s command-line tools directly and does not require Gradle. For an environment with a JRE and no `javac`, supply a local Eclipse Java compiler with `--ecj /path/to/ecj.jar`.

The release key determines who can sign updates. Android accepts an in-place update to this package when its signing identity matches. Use one long-lived owner-controlled key for public releases. To switch from a review signature to a different public signature, export any desired game saves, uninstall the review APK and install the public build. Increment `android:versionCode` and update `android:versionName` in `AndroidManifest.xml` for each new public release. The project contains no private signing key.

## Local checks

Inspect the package with `aapt2 dump badging Game-of-Loans-Android.apk` and `apksigner verify --verbose --print-certs Game-of-Loans-Android.apk`. For an Android emulator of your choosing, use an explicit emulator serial and launch the app.

```sh
adb -s emulator-5554 install -r Game-of-Loans-Android.apk
adb -s emulator-5554 shell am start -n net.gameofloans.play/.PlayActivity
```

Switch language, try each available decision, and use the system picker to export and re-import a completed chapter. The activity leaves the phone’s system navigation available and fits its view around status and navigation bars.

Android references for [WebView local content](https://developer.android.com/develop/ui/views/layout/webapps/load-local-content), [the Storage Access Framework](https://developer.android.com/training/data-storage/shared/documents-files), and [APK signature verification](https://developer.android.com/tools/apksigner).

For a repeatable package check, run the smoke tool with the same desktop build folder you used to package the game. It compares all three pages byte-for-byte after removing the Android adapter, verifies the signature and ZIP alignment, and checks the empty permission list. Optional emulator mode installs the APK, launches the game and checks the on-screen language control.

```sh
python tools/smoke-apk.py Game-of-Loans-Android.apk --assets /path/to/built/game --build-tools /path/to/android-sdk/build-tools/35.0.0
```

Add `--emulator emulator-5554 --adb /path/to/adb` to test on a running Android SDK emulator.
