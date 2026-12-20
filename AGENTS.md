# Repository guidance

## Project structure

This monorepo holds three World of Tanks client mods under `mods/<mod-id>/`: Frontline, Tankmate Signal, and WWII Facts. Read the relevant mod's `README.md` for current behavior, settings, and client checks. The root `README.md` describes shared commands and the workflow for adding a mod. Root `tools/` and `tests/` cover repository automation. `shared/mod-ui/mod_ui.py` coordinates the native Mods UI across installed packages. GitHub workflows run checks for affected mods and release one selected mod at a time.

Tankmate Signal lives under `mods/tankmate-signal/`. Read its `README.md` for current behavior and `CONTEXT.md` for domain terminology. The following paths are relative to that mod.

- `src/python/` contains the game runtime code.
- `src/translations/` contains the JSON catalogs, with English as the fallback.
- `src/scaleform/SettingsWindowUI.mods.as` contains the ActionScript members injected into the stock Settings root.
- `assets/scaleform/` contains committed SWFs and their `.build.json` metadata.
- `Build-AndInstall.ps1` handles Python 2.7 compilation, texture generation, packaging, and installation.
- `tests/` contains standard-library unittest regression tests with mocked game APIs.
- `tools/` contains Scaleform builders and the package verifier.

## Required UI for every mod

- Every mod must include an in-game welcome window. Keep it up to date whenever the mod's behavior, controls, or settings change, so it explains what the mod does and how to use it. Make it available again from the mod's settings in the Garage.
- Every mod must provide a native in-game panel under **Settings → Mods** with controls for its gameplay and presentation tweaks. Keep the controls, defaults, help text, and translations current. **Apply** saves changes and keeps the selected tab, mod, and subsection open. **OK** saves and closes. **Cancel** discards pending edits.
- Aim for the decisions WoT/Wargaming developers would make in the same part of the client. Start from the closest stock screen and follow its layout, hierarchy, components, typography, spacing, tooltips, and interaction patterns. For settings, group related rows in labeled native sections and follow the stock placement of controls and contextual help. Check the result in the installed client.

## Runtime compatibility

The game runs Python 2.7. Keep the mod's `src/python/` compatible with it and avoid Python 3-only syntax or APIs. Development tools and tests use Python 3. CI uses 3.13. Passing the mocked tests does not prove Python 2.7 compatibility or native UI behavior.

Use the client's existing APIs and native Scaleform components. Settings must work without Aslain Mod Menu, OpenWG, or another settings provider. Inspect the installed client implementation when changing unfamiliar interfaces rather than guessing method names or event values.

For in-game mod UI design, implementation, or review, read the WoT UI Design Guide at `.agents/skills/wot-ui-design-guide/SKILL.md` (linked from `.claude/skills` so Claude Code finds it) if it is available in your checkout.

## Build and verify

Run from the repository root in Windows PowerShell. Set `$gameRoot` to the installation containing `win64/python27.dll` and `mods`.

```powershell
$gameRoot = 'C:\Games\World_of_Tanks_EU'
.\Test-Mod.ps1 -Mod tankmate-signal
.\Build-AndInstall.ps1 -Mod tankmate-signal -GameRoot $gameRoot -PackageOnly
python -B mods/tankmate-signal/tools/verify_package.py mods/tankmate-signal/dist/tankmate-signal.wotmod
git diff --check
```

`-PackageOnly` does not install into the game. To install, close the client and run the build script without that switch. It selects the highest-numbered directory under `mods` and preserves an existing config file.

The `.wotmod` must use stored ZIP entries, including matching local and central compression headers. Do not replace the packaging implementation with default ZIP compression. The verifier also checks Python bytecode, asset signatures, and the Settings bridge.

Keep tests focused on meaningful behavior: notification ordering and lifecycle, input gating, settings persistence and rollback, mixed roster entities, and package validity. Add regression coverage for behavioral fixes; avoid tests that merely duplicate implementation details.

## Native Settings and welcome UI

Tankmate Signal's panel groups notifications and the message hotkey, battle highlights, and banner style with silent online and offline previews. It also includes a master switch and a Garage action to reopen the welcome. Frontline provides an enable switch, check distance, and line style. WWII Facts provides an enable switch and card size. See each mod's README for its current defaults and welcome behavior.

Changes to the ActionScript require rebuilding and committing both the SWF and its companion checksum metadata:

```powershell
python -B mods/tankmate-signal/tools/build_settings_ui.py --game-root $gameRoot --ffdec 'C:\Tools\ffdec'
```

UI generation needs Java 17+ and FFDec 26.5.0, including its `playerglobal32_0.swc`. Normal installation uses the committed assets and needs neither tool. Frontline and WWII Facts package the shared Settings movie under their own asset names. Rebuild and verify all affected packages after changing the shared movie. Use the mod READMEs for the welcome, battle messenger, and minimap rebuild commands.

Preserve the stock tab handlers, lifecycle cleanup, and Apply/OK callbacks. Use native constants and typed tab entries. The stock ViewStack is a **10 × 10 placeholder**, not the content bounds: the bundled tab content rectangle is **802 × 523**. Retain native key-field dimensions and embedded font styles. Reinspect these contracts if the client's Settings UI changes.

After UI changes, restart the client and check the affected mod panels, controls, native styling, Apply/OK, Cancel, persistence after restart, and stock tab switching. For shared UI changes, check each affected mod on its own and with the other mods installed. For welcome changes, check first launch, acknowledgement, reopening from Settings, and preservation of pending edits when returning to Settings. State explicitly which checks you observed in the client. Mocked tests cannot verify rendering or physical keyboard routing.

## Behavior and release constraints

- Initial and reconnected friend rosters load silently. Some battle roster entities lack `isOnline`; retain the presence capability guard.
- Preserve the distinction between coalesced visible-window updates and every queued change received while minimized, as defined in `CONTEXT.md`.
- Settings are stored in `mods/configs/tankmate_signal.json`. Preserve unrelated keys and compatibility with configs containing only `whisper_hotkey`.
- Keep `_SHOW_TEST_NOTIFICATION = False` in shared/release builds.
- Each mod's `VERSION` is its package version source. Release publication is a separate, manually invoked workflow. Merging a PR does not request a release.
- Keep local inspection tools in the ignored `.dev-tools` directory. Do not commit generated `.pyc` or `.wotmod` files, credentials, game logs, or unrelated user assets.
