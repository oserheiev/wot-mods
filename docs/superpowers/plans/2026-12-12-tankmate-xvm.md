# Tankmate Signal XVM Coexistence Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans.

**Goal:** Tankmate Signal loads next to XVM and leaves XVM's team lists and markers alone.

**Spec:** `docs/superpowers/specs/2026-12-12-tankmate-xvm-design.md`

## Global Constraints

- `src/python/` stays Python 2.7 compatible.
- No SWF rebuild; `VERSION` is bumped by the release workflow, not here.
- New strings cover all 25 locales in `battle-friend-labels.json`.

## Review Focus

- `ResMgr` cannot read the stock movie: no redirect, no marker calls, a log line.
- Another mod already changed `MARKERS_MANAGER_SWF`: leave it.
- Mod shutdown: restore the stock movie name only if it is still ours.

### Task 1: Markers and team lists

**Files:** `src/python/tankmate_battle_friends.py`, `tests/test_battle_friends.py`

**Interfaces:** `use_marker_movie(manager, resources) -> bool`; `BattleFriends(..., log, xvm)` where `xvm() -> bool`;
`BattleFriends.tint_team_lists(colors)`.

- [ ] Failing tests for the redirect, the marker gate and the XVM roster gate
- [ ] Implement, tests pass

### Task 2: Package

**Files:** `Build-AndInstall.ps1`, `tools/verify_package.py`, `tests/test_package.py`

- [ ] Failing test: no `res/gui/flash/battleVehicleMarkersApp.swf`; movie and build metadata are packaged
- [ ] Rename the entry, add the metadata asset, tests pass, build with `-PackageOnly` and verify

### Task 3: Text

**Files:** `src/python/mod_tankmate_signal.py`, `src/translations/battle-friend-labels.json`, `README.md`,
`tests/test_welcome.py`

**Interfaces:** `_xvm_installed() -> bool`; catalog keys `xvm_roster_highlight`,
`xvm_battle_vehicle_highlight`, `xvm_welcome`.

- [ ] Failing tests for XVM labels, XVM welcome and locale coverage
- [ ] Implement, full tests pass
