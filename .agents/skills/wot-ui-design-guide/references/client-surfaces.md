# World of Tanks client surface atlas

Baseline for local asset inspection is the EU client **2.4.2.1 #1011**. Confirm the installed version in `version.xml` and recheck the selected surface after client updates. The visual baseline used local `.dev-tools/frontline-settings-localized.jpg` and `.dev-tools/tankmate-welcome-in-game.png` captures and a Random Battle replay. These local captures are outside source control. The atlas covers common surfaces. Each event, game mode and fullscreen page can have its own implementation.

## Select a host

| Area | Local starting point | What to preserve |
|---|---|---|
| Garage shell | Gameface `mono/hangar/header/`, `footer/` and `main/`. The Garage registration also names legacy `hangar.swf`. | Header navigation and account context, vehicle/loadout area and carousel, social tools and notifications. Use the correct provider for the active view. Keep the vehicle and primary game action prominent. |
| Vehicle, research, crew, and collection pages | Gameface `mono/vehicle_hub/main/`, `mono/tech_tree/main/`, `lobby/crew/BarracksView/`, and `widgets/CrewWidget/`. Also inspect `vehiclePreview.swf`, `vehicleInfo.swf`, `storageView.swf`, and `storageVehicleSelectorPopover.swf` where registered. | Filters, selected item, requirement and availability cues, and the same back or close path. Put details in the existing detail pane or tooltip. |
| Missions, progression, profile, and post-battle | Gameface `mono/user_missions/hub/`, `mono/personal_missions_30/main/`, `lobby/achievements/AchievementsMainView/`, and `mono/post_battle/random/`. The client also contains `missionsPage.swf`, `personalMissionsPage.swf`, `profile.swf`, and `battleResults.swf`. | Keep progress, completion, rewards and next actions distinct. Reuse the host's list/tab hierarchy and state semantics for the active provider and mode. |
| Settings and menus | `settingsWindow.swf`, `lobby.swf`, `LobbyMenu.swf`, and the shared control-library movies. | Native window frame, field grid, selected tabs, tab order and settings transactions. |
| Dialogs, contextual menus, and tooltips | Classic `simpleDialog.swf`, `confirmDialog.swf`, `systemMessageDialog.swf`, and `popovers.swf`. Modern Gameface dialog templates and Garage tooltip bundles exist alongside the classic movies. | Use the correct modality and ownership. Keep Escape, outside click, close focus and return focus consistent with the chosen host. |
| Garage and battle notifications | Garage `notificationsList.swf` and `serviceMessageComponents.swf` are starting points for the classic channel. Battle has `battleNotifier.swf`, `battleMessages.swf`, `battleMessenger.swf`, `playersPanel.swf` and `statusNotificationsPanel.swf`. | Match the event to the channel. For example, Garage platoon invitations use a lower-right notification with Accept. The battle flow uses chat and a Ctrl-enabled click on the inviter's team-panel icon. Respect expiry and the native action path, and measure invite-specific layout separately. [Official Platoons guide](https://worldoftanks.eu/en/content/guide/game-mechanics-and-achievements/platoons/) |
| Battle HUD and minimap | `battle.swf`, `battlePage.swf`, `playersPanel.swf`, `battleMessenger.swf`, `minimap.swf`, and `minimapEntriesLibrary.swf`. Other modes ship related movies. | Anchor to visible HUD components. Protect the crosshair, vehicle state, roster, chat and minimap. Keep overlays responsive to changes in scale, cursor mode, visibility and game state. |
| Loading and login | `login.swf`, `battleloading.swf`, loading variants for other modes. | Keep brief instructions and progress in the host flow. Show gameplay overlays only when their HUD becomes usable. |

## Visual systems

### Gameface Garage

The Garage registration at `scripts.pkg!/scripts/client/gui/Scaleform/daapi/view/lobby/hangar/__init__.pyc` distinguishes the Gameface Garage from the legacy Scaleform view. Browse installed assets under `gui/gameface/_dist/production/`. Start with the stylesheet and assets of the active view. Sizes below are scoped to their original components and use Gameface `rem`.

| Component | Observed values in 2.4.2.1 |
|---|---|
| `mono/hangar/header/header.css` | Navigation text starts at 18rem bold, with 22rem and 26rem at larger breakpoints. The navigation label uses RGB 235, 234, 231 with alpha 0.6 at rest, 0.7 on hover, and 0.5 while pressed. |
| `mono/hangar/footer/footer.css` | The notification icon has 24rem and 32rem variants. The control reduces or increases its opacity to give press and hover feedback. |
| `mono/hangar/vehicle_tooltip/vehicle_tooltip.css` | Uses a framed 420rem decorator, internal padding of 18rem top, 12rem sides, 20rem bottom, distinct standard and elite headers, and section dividers. |
| `mono/dialogs/chunks/mono_dialog_template_button_model.css` | A centered fullscreen overlay, title sizes 30/36/48rem in `#F2F2F7`, secondary body sizes 18/20/24/28rem and a 48rem close target. |

The Mono Garage's shared `mono/hangar/chunks/lib.css` sets the regular `PFDINMax` family and switches to `Warhelios` with zero letter spacing in its Japanese, Korean, Chinese, Vietnamese and Thai locale rules. Check actual family aliases, weights and fallback rules for the view. A Gameface value is local to its layout and breakpoint. Scaleform and BigWorld GUI measurements use their own coordinate systems.

| Shared Mono token role | Observed value |
|---|---|
| Primary, secondary and tertiary text | `#EDE6D9`, `#B2AFAB`, `#8E867D` |
| Dark text and links | `#353638` and `#FCF6EB` |
| Alert, error and done | `#EE7000`, `#F31201`, `#64BA21` |
| Credits, gold and bonds | `#C5CCCC`, `#FECC88`, `#BACCBF` |
| Combat XP and Free XP | `#DCE0E0` and `#ECCA9D` |

Prefer the host's semantic CSS variables when extending a Gameface component. The matching colors also appear in `mono/dialogs/chunks/lib.css`.

### Classic Scaleform windows and controls

- Use the native frame and control skins. The shared Mods pane uses `Window_BGForm`, `FieldSet`, `ButtonBarEx` with `SmallTabButton`, typed `TabsDataVo` and native `KeyInputUI`, `CheckBox`, `DropdownMenuUI` and `SoundButtonEx` controls. Check the appropriate import movies and linkages for the target client.
- In the bundled Settings movie the stock tab rectangle is **802 × 523**. The **10 × 10** ViewStack clip is a timeline placeholder. Use its position for the view origin, and the stock content bounds for layout. Keep the key control's native dimensions and text styles. The repository's mod Settings labels use embedded `$TextFont` at 12 and `#969687`. This is a local example.
- Add CLIK controls to the display list before validation. Follow the stock event contract and guard synchronization that can dispatch an index change. `DropdownMenu` attaches a popup and listeners to the stage. Its native `close()` clears them. Close it before leaving its tab or disposing it if open.
- `SimpleDialog` drives native buttons, sizing and focus. Reuse `$TitleFont` and `$TextFont` where the host uses them and verify embedded glyph coverage from the installed library. The repository's welcome mod uses warm `#F0E2C0` for the title and `#D2C3A1` for supporting text. Preserve semantics for button labels, keyboard dismissal and acknowledgement.
- For ordinary system messages, inspect `gui.SystemMessages.pushMessage`. For history, priorities, and actions, start with the client notification controller, popup viewer and list in `scripts/client/notification/` inside `scripts.pkg`. Follow the existing notification type. Tooltip routing starts at `gui/Scaleform/framework/tooltip_mgr.pyc` for Scaleform or `gui/impl/pub/tooltip_window.pyc` for Gameface and backported views.

### Battle HUD and custom overlays

- Match the relevant mode and UI state. Compare loading and countdown, active play, postmortem or spectator, hidden HUD, and replay where relevant. Check bright and dark scenery and whether the mod can collide with chat, the roster or a resized minimap.
- Use the stock cursor mode for clickable battle UI. Scope input to the action and keep aim, fire, chat drafts and native hotkeys available. Treat a replay as a separate interaction state when game services or input behavior differ.
- For a new passive overlay, keep background detail subdued and the name or useful value easiest to read. A frame should establish contrast at actual HUD size. Match host sound and motion for the event's urgency. Existing Tankmate Signal colors `#9CC280` and `#E16D5D` denote online and offline locally. Read the host's own semantic colors for teams, cooldowns, warnings or errors.
- In BigWorld GUI, use pixel-layout anchors consistently and measure text with the selected game font. Verify texture alpha, content bounds, and the relationship between the artwork and the click area after scaling. Source texture size and on-screen size can differ.

## Inspect and verify

- Inspect `res/packages/gui-part*.pkg` as ZIP archives. Classic movies are under `gui/flash/`. Gameface entrypoints and chunks are under `gui/gameface/_dist/production/`. File presence identifies candidates. Registration, imports and live state identify the active view.
- For a Scaleform change, read the matching Python DAAPI/registration code, native ActionScript, timeline bounds, and component library. Use the repository's builders for extraction and rebuild. FFDec 26.5.0 with `playerglobal32_0.swc` and Java 17+ are the documented build requirements for the shared Settings movie.
- Record the client build, mode, UI scale and locale, the stock reference and which rendered and interaction checks were observed. A saved screenshot establishes appearance in that capture. Source inspection establishes an API contract. A replay, a live test, and mocked tests each verify different parts of a change.

### Surface checks

Use the scenarios that exercise the changed behavior.

| Surface | Scenario in the installed client |
|---|---|
| Settings and hotkeys | Change a value in an inner mod section. After Apply, check that the same tab, mod, and section stay open. Check that Cancel restores the saved value, OK saves and closes, and the saved value survives a restart. If key capture changes, enter a long combination on a physical keyboard and verify its immediate display where staged edits are previewed. If capture could not be exercised, record it as unverified. |
| Welcome and previews | Open the welcome on first launch, acknowledge it, then reopen it from Settings with a pending edit. Check that closing the welcome returns to the same section with the edit intact. Compare the preview with the live element at the same effective scale, accounting for intentionally fixed-size samples. Try a long localized label, a non-Latin locale, and a second supported viewport or UI scale for layout changes. For interactive demos, verify that click and hotkey show the intended outcome without sending or submitting anything. |
| Battle chat and actions | Start with a stock recipient selected. Open chat and switch into and out of the mod conversation. Check that opening chat preserves the stock recipient and that text entry, history, and focus still work. Compare the tab strip and picker edges with the actual input field and check inactive fade. For a live action, exercise acceptance and rejection and check that the label, appearance, click target, and shortcut agree in each state. |
| Timed HUD overlays and replays | Identify the point where the HUD is ready and the overlay is visible to the player. For overlays with a minimum visible duration, test late loading and minimize/restore across the countdown or expiry and check the actual visible duration and exit animation. If a replay preview substitutes identities or other sample data, label the demo in the client or clearly in the replay instructions. |

## Repository examples

- [Shared Mods registry and welcome lifecycle](../../../shared/mod-ui/mod_ui.py)
- [Native Settings extension](../../../mods/tankmate-signal/src/scaleform/SettingsWindowUI.mods.as)
- [Classic dialog shell and mod text styles](../../../mods/tankmate-signal/src/scaleform/TankmateWelcomeUI.as)
- [Battle chat extension](../../../mods/tankmate-signal/src/scaleform/BattleMessengerUI.mods.as)
- [BigWorld GUI presence banner](../../../mods/tankmate-signal/src/python/mod_tankmate_signal.py)
- [Minimap overlay integration](../../../mods/frontline/src/scaleform/MinimapUI.mods.as)

## Official visual and interaction references

- [World of Tanks Garage and main menu](https://worldoftanks.eu/en/content/guide/newcomers-guide/getting_started/)
- [Update 2.0 Garage UI walkthrough](https://worldoftanks.eu/en/news/general-news/update-2-0-garage-ux/)
- [Platoon invitations in the Garage and battle](https://worldoftanks.eu/en/content/guide/game-mechanics-and-achievements/platoons/)
