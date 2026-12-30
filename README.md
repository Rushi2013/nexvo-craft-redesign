# NexvoCraft-Redesign

Android app (Chaquopy / Python on Android) — the **Nexvo Mods** control app,
redesigned with the **DESIGN APP** visual language (dark navy background,
blue → violet gradients, glass cards, new radius/typography values).

This repo contains the complete redesigned MAIN APP source plus a GitHub
Actions workflow that builds the APK.

## How to open the project

1. Unzip / clone this repo.
2. Open the `project/` folder (or the repo root) in **Android Studio**.
3. Let Gradle sync (first run needs internet to download the Chaquopy plugin
   and the Android SDK / Gradle distribution).

## How to build / run

From the repo root (or `project/`):

```bash
./gradlew :app:assembleDebug
```

The debug APK is produced at:

```
app/build/outputs/apk/debug/app-debug.apk
```

To install on a device/emulator:

```bash
./gradlew :app:installDebug
```

Or build from GitHub: the `Build APK` workflow runs on push / manually and
uploads the APK as an artifact.

## Layout

```
settings.gradle.kts          Gradle settings (Chaquopy plugin 17.2.0)
build.gradle.kts            Root build script
app/build.gradle.kts        App module (com.android.application + com.chaquo.python)
app/src/main/AndroidManifest.xml
app/src/main/java/         Java sources (decompiled jadx output + Chaquopy runtime + MainActivity)
app/src/main/res/          Android resources (layouts, values, drawables)
app/src/main/python/       Python sources (Chaquopy python, incl. index.html web UI)
gradle/wrapper/             Gradle wrapper
.github/workflows/build-apk.yml
docs/APK-ANALYSIS.md       Website + endpoints of the analysed APK
```

## Design changes (MAIN APP → DESIGN APP)

Only design/UI/theme was changed. Logic, API calls, endpoints, payloads,
navigation flow and every button/action are unchanged.

| Area | File | Change |
|---|---|---|
| Web UI design tokens | `app/src/main/python/index.html` | `:root` tokens replaced with DESIGN APP `AppThemes.Default` values (bg `#020617/#071233/#12082E`, card `rgba(10,18,48,.70)`, card border `#662A3F8F`, text `#ffffff`, secondary `#93A7E8`, accents `#2563EB/#4F46E5/#7C3AED`, radii `--r-lg:22px`, `--r-md:18px`, `--r-sm:14px`); body background now uses the design navy gradient; ambient glow layers restyled to indigo/violet |
| Android colors | `app/src/main/res/values/colors.xml` | Added design palette colors (bg, bg-2, bg-3, card, card-border, text, secondary, accent-1..3, accent-glow) |
| Theme style | `app/src/main/res/values/styles.xml` | `colorPrimary`/`colorAccent`/`statusBarColor`/`navigationBarColor` now use design tokens |
| Splash drawable | `app/src/main/res/drawable/splash_bg.xml` | Navy gradient background + indigo radial glow (design look) |
| Build files | `settings.gradle.kts`, `build.gradle.kts`, `app/build.gradle.kts` | Reconstructed Gradle/Chaquopy project so the APK can be built in GitHub Actions |

All IDs, class names, JS logic, API endpoints, request/response handling,
permissions and feature behaviour are preserved.
