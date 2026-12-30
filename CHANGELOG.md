# Changelog / MAPPING — MAIN APP redesign (DESIGN APP style)

All changes are **design/UI/theme only**. Every feature, button, input, state
transition, API endpoint, method, header, payload and response handling is
unchanged.

## What changed

| File | Change |
|---|---|
| `app/src/main/python/index.html` | Design tokens (`:root`) replaced with DESIGN APP `AppThemes.Default` values; body background switched to the design navy gradient; ambient glow layers restyled to indigo/violet |
| `app/src/main/res/values/colors.xml` | Added DESIGN APP palette colors (bg, bg-2, bg-3, card, card-border, text, secondary, accent-1..3, accent-glow) |
| `app/src/main/res/values/styles.xml` | `colorPrimary` / `colorAccent` / status bar / navigation bar now use design tokens |
| `app/src/main/res/drawable/splash_bg.xml` | Design navy gradient + indigo radial glow |
| `settings.gradle.kts`, `build.gradle.kts`, `app/build.gradle.kts`, `gradle/wrapper/*` | Reconstructed Gradle/Chaquopy project so the APK can be built in GitHub Actions |

## Mapping table — every screen / feature

| # | Screen / feature (MAIN APP) | Old design | New design (DESIGN APP style) | Logic / API preserved |
|---|---|---|---|---|
| 1 | Login screen (`#login-screen`, `.login-form`, `#btn-toggle-pass`, `#btn-back-home`) | dark glass card | glass card: 22px radius, 1px card border, design tokens | Yes — same fields, same `/api/login` call |
| 2 | Telegram gate (`#tg-gate-screen`, `.gate-card`, `#btn-tg-open`, `#btn-tg-done`) | plain alert-style block | card styled with design system | Yes — same tg_link / expiry handling |
| 3 | Home (`#app-shell`, KPI cards, status pill, env badge, license pill, likes pill, live clock, perf mode) | custom dark theme | stat cards: 22px radius, 1px card border, design accents | Yes — same data bindings, same timers |
| 4 | Account Generator (`#btn-head-gen`, generator panels, count/lifetime/rejoin inputs, generate / stop, progress bar) | custom | gradient buttons (blue→violet, 18px radius), progress track 5px radius | Yes — same `/api/generate-accounts`, `/api/generate-accounts/stop`, account start/stop endpoints |
| 5 | Server-wise fleet (`#fleet-grid`, id search, server filter, select/deselect, account start/stop, manual add modal) | custom | glass cards, design chips/buttons | Yes — same fleet endpoints (`/api/account/start`, `/api/account/stop`, `/api/accounts`, manual add) |
| 6 | Blacklist panel (`#blacklist-threads`, `#btn-blacklist-scan`, `#btn-purge-banned`, `#btn-delete-all`) | custom | design buttons/cards | Yes — same `/api/blacklist-scan`, `/api/purge-banned`, `/api/delete-all` |
| 7 | CraftLand Map Code panel (`#panel-mapcode`, map switch, clear) | custom | design inputs/buttons | Yes — same workshop-like flow |
| 8 | Live console / logs (`/api/logs`, `/api/progress`, `/api/qualified`) | custom | design cards | Yes — same endpoints, same response parsing |
| 9 | Floating window (`#btn-float`, `.float-card`) | custom | design floating window language (circular gradient logo, draggable, drawer, minimize/close) | Yes — same toggle behaviour |
| 10 | Local control server API (GET `/`, `/index.html`, `/maps`, `/api/license`, `/api/status`, `/api/accounts`, `/api/logs`, `/api/progress`, `/api/qualified`, `/api/generate-accounts`) | — | — | Unchanged |
| 11 | Local control server API (POST `/api/login`, `/api/logout`, `/api/accounts`, `/api/upload-accounts`, `/api/workshop-like`, `/api/control/start`, `/api/control/stop`, `/api/blacklist-scan`, `/api/purge-banned`, `/api/delete-all`, `/api/generate-accounts`, `/api/generate-accounts/stop`, `/api/account/start`, `/api/account/stop`, `/api/start`, `/api/stop`) | — | — | Unchanged |
| 12 | Remote control plane (`nexvo_apps`, `nexvo_config`, `nexvo_devices` collections) | — | — | Unchanged (same URLs, methods, fields) |
| 13 | Telegram / IP / network-time probes | — | — | Unchanged |

## New dependencies

None. No new libraries were added to the app. The Gradle build uses the
Chaquopy plugin (already required by the project) and the Android Gradle
plugin.
