# Tankmate Signal

A World of Tanks mod for friend presence alerts and highlighting friends in Random Battles.

Tankmate Signal shows a plate and plays a chime when a friend comes online or goes offline. Status labels follow the game language. Online is green and offline is red. The initial friends list loads silently. Up to three plates appear at once, or one with the **Top announcement** style, with later changes waiting for a slot. Diagnostic messages appear in the game log under `[TankmateSignal]`.

While the game is minimized, alerts pause and every friend status change is queued. The queued alerts appear in order when you restore the game and the hangar or battle HUD is visible.

Online alerts include a message button in the Garage and battle. Hold Ctrl to use the mouse during battle, or press **Ctrl+T** while the alert is visible to message the player on the most recently displayed alert. Holding the shortcut sends once. After a send attempt, the button becomes inactive, and a centered result replaces the shortcut and button text. It shows **Sent** on a green background when the client accepts the message, or **Couldn’t send** on a red background when the client rejects it. Hovering over the active button keeps the alert visible while you use it.

The Classic notification uses an angular panel with a profile silhouette, colored status indicator, and a bronze message area. Additional designs vary the layout, status marker, and message control. Clan tags appear beside the nickname when available from the game's contact data.

The button and message follow the current game language, with English as a fallback. The message asks to play in a Platoon and mentions that you are in battle when sent during battle.

## Friends in battle

In Standard, Encounter, and Assault Random Battles, a friend outside your Platoon is turquoise on your team and pink on the opposing team. The colors appear in the team lists, on the markers and health bars above vehicles, and on visible minimap markers. Aiming at a friend uses their color for the stock vehicle outline. Friends who join your Dynamic Platoon take the stock Platoon colors. If they leave, their friend color returns.

### With XVM

XVM draws its own team lists and vehicle markers, so Tankmate Signal leaves their colors alone. Minimap markers and the aiming outline keep the friend colors, and the announcement, alerts and messaging work as usual. The Settings labels and the welcome say so when XVM is installed. To color friends in XVM's own elements, use its `{{friend}}` macro in the XVM configuration.

Vehicle marker colors use the mod's own movie, `tankmateVehicleMarkers.swf`, and only while the client would load the stock marker movie. Another mod that replaces that movie keeps its markers. `python.log` records whether marker colors are enabled.

When at least one friend outside your Platoon is in the battle, a silent notice appears below the countdown without naming players. It stays through the countdown and disappears at battle start once it has been visible for at least 10 seconds. If the countdown is too short or the HUD is hidden, the notice can stay after battle start to complete its visible time. The notice can appear alongside the WWII Facts card.

To preview the announcement and colors in a replay, close the game and set `"replay_friend_sample": true` in `mods/configs/tankmate_signal.json`. In a supported replay the mod highlights up to three recorded players on each team outside your Platoon. Remove the flag or set it to `false` to turn off the demonstration. Live battles use your friends list.

## Private messages in battle

The **Battle** tab shows the normal chat feed and private messages labeled with both nicknames, such as `[PM] Alex > Shket2022`. Open private chats also have their own tabs. An incoming PM marks its tab unread without changing who receives your current draft. Extra tabs are available through the overflow button.

Hold **Ctrl** to use the mouse. Use **+** to search friends and recent private chats from this game session, or right-click a player on the battle roster and choose **Private message**. Select a conversation and press **Enter** to write to the person shown beside the input. The conversation stays selected after sending. If the game rejects the send locally, the draft stays in the input.

Open chats, game-retained history, and unsent drafts follow you between the Garage and battle. Closing a private tab closes that chat in both views. Private chats remain available with match chat disabled, subject to the game's private-message restrictions.

## Welcome and settings

On first launch, the native welcome opens when the Garage has focus. Its first page shows the Field comms banner with your current shortcut and summarizes presence alerts and messaging. **Next** opens the second page, which shows a compact battle HUD example with the announcement and one highlighted friend in each team list. **Back** returns to the first page. **Got it** on the second page saves acknowledgement. **X** or **Esc** defers it until the next launch. When Frontline is also installed and both welcomes are due, they open one at a time. The welcome, Settings labels, alerts, and messages follow the client language across all 25 supported locales, with English as the fallback.

Open **Settings → Mods → Tankmate Signal**. Click **Message hotkey**, then press a key combination. Press **Backspace** or **Delete** while capturing to disable the shortcut, or **Esc** to cancel capture. Click the game's **Apply** or **OK** button to save and activate changes. Closing the window without applying discards your edits.

**Enable Tankmate Signal** is on by default. Turning it off stops presence alerts and their chimes, the message hotkey, custom battle private-message controls, battle friend highlights and announcements, and the automatic welcome. Turning it back on takes a fresh, silent friends-list snapshot.

The **Contacts** group controls online and offline alerts and the message hotkey. The **In battle** group controls the battle-start announcement, highlights in the team lists, and a single switch for vehicle markers, minimap markers, and friend outlines. All four switches are on by default. From older configurations, turning off either markers or outlines leaves the combined switch off. The style and both previews share the **Banner style** group below.

**Banner style** offers the Classic panel and twelve additional designs. **Contact list**, **Garage notice**, **Battle ticker** and **Top announcement** follow the client's contact list, Garage notification, battle messages and top-centre battle notices. **Top announcement** appears centred near the top of the screen and drops in from above; every other design slides in from the left. **Garage notice** draws a Garage backdrop from the client's own artwork and shows the plain card if a client update removes it. The arrows beside the two previews cycle through the styles. The name and position above the previews update immediately, along with your nickname, clan tag and pending shortcut on the cards. The selected style applies to new presence alerts after **Apply** or **OK**. **Preview online** and **Preview offline** show the sample on the HUD without applying changes. All previews are silent and available while the mod is disabled. On the online HUD sample, click **Message** or press the displayed shortcut to see the **Sent** state without opening a chat or sending a message. The offline sample has no message action.

**Banner size** offers 85%, 100%, and 115%, with 100% as the default. The HUD preview uses the pending size immediately. The inline samples use a fixed size for comparing styles. Apply or OK saves the setting for new presence alerts. The size applies to the Classic panel and all additional styles. The artwork and text scale together within the available HUD space. At 1920 × 1080, the widest additional style at 100% is 400 px.

From the Garage, **Show welcome** opens the welcome again. Closing it returns you to the same Settings tab with your pending edits.

**No settings-menu dependencies are needed.** The mod includes its Settings UI extension and uses the game's native tab, key-field, and checkbox components. Aslain Mod Menu and OpenWG are not required. The Controls tab has no Tankmate Signal section.

Frontline and WWII Facts use the same native **Mods** tab. Update the installed packages together to get the current Settings controls for each mod.

Preferences are saved in `mods/configs/tankmate_signal.json`, for example `{ "whisper_hotkey": "CTRL+T", "enabled": true, "banner_style": "classic" }`. You can also edit this file while the game is closed. If it is missing, the mod starts enabled with **Ctrl+T** and the Classic banner. Old config files containing only the shortcut remain valid. A saved style that is no longer available falls back to Classic.

## Build and install

Close World of Tanks. Open 64-bit Windows PowerShell 5.1 or PowerShell 7 in the repository root and pass the folder containing the game's `win64` and `mods` directories.

```powershell
$gameRoot = 'C:\Games\World_of_Tanks_EU'
.\Build-AndInstall.ps1 -Mod tankmate-signal -GameRoot $gameRoot
```

The script uses the installed client's Python runtime. It builds `mods/tankmate-signal/dist/tankmate-signal.wotmod` and installs it into the highest-numbered folder under the game's `mods` directory. Rerun it after updating the client. The package includes its own translations from the status, message and welcome catalogs and uses the current game language when available, with an English fallback.

To uninstall, close WoT and remove `tankmate-signal.wotmod` from the corresponding game version's `mods` directory.

## Test the notification

Open **Settings → Mods → Tankmate Signal** and click **Preview online** or **Preview offline** in the Garage or during a battle replay. Both buttons work without applying changes. Try the message button, reopen the online preview, then try the displayed shortcut. In both cases the banner should display **Sent** and hide the shortcut hint.

If the sample is missing, search the game's `game.log` for `tankmate-signal.wotmod` to check whether WoT accepted the package, then for `[TankmateSignal]` to check mod initialization and alerts. A `compression not supported` error means the package should be rebuilt with this installer. WoT Safe Mode disables mods.

## Development checks

The regression tests use Python 3 and mock the WoT client API. GitHub Actions runs them when Tankmate Signal or shared tooling changes. Run these commands from the repository root.

```powershell
.\Test-Mod.ps1 -Mod tankmate-signal
.\Build-AndInstall.ps1 -Mod tankmate-signal -GameRoot $gameRoot -PackageOnly
python -B mods/tankmate-signal/tools/verify_package.py mods/tankmate-signal/dist/tankmate-signal.wotmod
```

`-PackageOnly` builds the archive without writing to the game's mods folder. The verifier checks the manifest, assets, ZIP headers, and checksums. Before distributing a build, try both previews in the Garage and during a battle replay, including the countdown. Check a real friend status change while minimized and after restoring the window.

Also check **Settings → Mods → Tankmate Signal** in the client. Confirm both tab levels, key capture, all style selections in the inline preview, both HUD previews, Apply/OK, Cancel, and the persisted style and enable switch after a restart. Verify that the original Settings tabs still work. The automated UI tests use mocked game APIs and do not verify actual rendering or client input routing.

The bundled `assets/scaleform/settings-window.swf` is built from the stock Settings UI and `src/scaleform/SettingsWindowUI.mods.as`. Regenerate it when the client's Settings UI changes, using Java 17+ and the portable FFDec 26.5.0 distribution.

```powershell
python -B mods/tankmate-signal/tools/build_settings_ui.py --game-root $gameRoot --ffdec 'C:\Tools\ffdec'
```

The companion `.build.json` records the stock SWF, extension source, and generated asset checksums. Normal packaging and installation use the checked-in SWF and banner artwork in `assets/banners/`. The build script generates localized caption textures from `src/translations/`. These builds require neither Java nor FFDec.

The welcome uses the client's native SimpleDialog frame and button, with its own root class and the mod's existing banner textures. Rebuild `assets/scaleform/welcome-dialog.swf` and its checksum metadata after changing `src/scaleform/TankmateWelcomeUI.as`.

```powershell
python -B mods/tankmate-signal/tools/build_welcome_ui.py --game-root $gameRoot --ffdec 'C:\Tools\ffdec'
```

The battle PM interface extends the stock `battleMessenger.swf`. Rebuild `assets/scaleform/battle-messenger.swf` and its checksum metadata after editing `src/scaleform/BattleMessengerUI.mods.as` or updating the client's battle movies.

```powershell
python -B mods/tankmate-signal/tools/build_battle_messenger_ui.py --game-root $gameRoot --ffdec 'C:\Tools\ffdec'
```

In a live battle, verify inline PMs, the picker and roster menu, the recipient displayed when pressing Enter, unread tabs, draft retention, and returning to the Garage. Also try with match chat disabled and with a PM arriving while a team draft is open. Replays have no live PM tabs.

Rebuild the team-list and vehicle-marker movies and their companion checksums after changing their extensions:

```powershell
python -B mods/tankmate-signal/tools/build_battle_friend_ui.py --game-root $gameRoot --ffdec 'C:\Tools\ffdec'
```

In a live Random Battle, check a friend on each team, joining and leaving a Dynamic Platoon, undetected and spotted enemies on the minimap, and the outline while switching aim to another enemy. Check the countdown notice with and without WWII Facts, with a hidden HUD, and with a shortened countdown. In Settings, exercise each of the four switches with Apply, OK and Cancel and check persistence after restarting.

## Release from main

In GitHub, open **Actions → Release mod → Run workflow**, select `main`, and enter `tankmate-signal` as the mod. Choose `patch`, `minor`, or `major` to increase the version, or `none` to keep the version in `VERSION`. Leave **Publish a GitHub Release** unchecked to build a test artifact without changing `main`.

A publish run verifies the package, commits the new mod version to `main`, and tags the release commit as `tankmate-signal/v<version>`. Each release includes the multilingual `.wotmod` and its SHA-256 checksum. Copy the mod into the active version folder under the game's `mods` directory while WoT is closed.
