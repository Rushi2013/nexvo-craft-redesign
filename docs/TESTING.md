# Testing report — redesign of the MAIN APP

## Build result

- Local build: **not tested** (no JDK/Android SDK in the authoring environment).
- GitHub Actions build: workflow `Build APK` (`.github/workflows/build-apk.yml`)
  was added and triggered on push. The first run failed at the
  "Set up Android SDK" step because `android-actions/setup-android@v3`
  does not accept `api-level`/`ndk` inputs; that step was removed (GitHub
  `ubuntu-latest` runners ship the Android SDK). A rerun is in progress.

## What was checked

- Design tokens applied to `app/src/main/python/index.html`:
  - `:root` now carries the DESIGN APP `AppThemes.Default` values
    (bg `#020617` / `#071233` / `#12082E`, card `rgba(10,18,48,.70)`,
    card border `#662A3F8F`, text `#ffffff`, secondary `#93A7E8`,
    accents `#2563EB` / `#4F46E5` / `#7C3AED`, radii 22px/18px/14px).
  - `body` background uses the design navy gradient.
  - `.site-bg` ambient glows restyled to indigo/violet.
- Android resources updated:
  - `res/values/colors.xml` — design palette colors added.
  - `res/values/styles.xml` — `colorPrimary`/`colorAccent`/status bar/navigation
    bar use design tokens.
  - `res/drawable/splash_bg.xml` — navy gradient + indigo radial glow.
- No logic, endpoint, method, payload, ID, callback or navigation changes:
  `index.html` scripts, python modules (`ui_server.py`, `entry.py`, `app.py`,
  `engine.py`, `gen.py`, `protocol.py`) and Java sources are untouched
  except for the resource files and the CSS token block.
- APK analysis report: `docs/APK-ANALYSIS.md` (website + endpoints).

## Flows checked (static review)

- Login / Telegram gate: unchanged.
- Local control server endpoints (GET/POST lists in `docs/APK-ANALYSIS.md`):
  unchanged.
- Remote control plane endpoints (nexvo_apps / nexvo_config / nexvo_devices):
  unchanged.
- Web UI fetch/XHR targets: unchanged.
- Gradle/Chaquopy project files reconstructed; the APK build could not be
  verified locally.

## Anything that could not be tested

- Compilation of the Java sources (no JDK available locally).
- Gradle configuration of the reconstructed Chaquopy project
  (no local Gradle/Android SDK).
- Runtime behaviour of the APK (no emulator).
