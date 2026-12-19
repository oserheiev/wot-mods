# Frontline

Frontline draws a nearest-tank boundary on the World of Tanks minimap in standard 15v15 Random Battles and their replays.

- Bases are ignored: nothing is drawn before the first enemy sighting.
- Translucent green and red show the two teams' nearest-tank regions. A solid segment uses a currently spotted enemy. A dashed segment uses a last-known position with no age limit.
- Any ally passing within the configured distance retires that last-known position. A fresh sighting supplies a new position, and confirmed destruction removes the contact.
- If an enemy remains alive but all usable positions are gone, the last computed line remains as a faint dashed outline. An enemy that has never been spotted supplies no position. The outline clears when the last enemy is confirmed destroyed.

Open **Settings → Mods → Frontline** to turn the overlay on or off and choose **50 m**, **100 m**, or **150 m** for the check distance. The line and shading always use rounded corners. **Apply** and **OK** save the choices in `mods/configs/frontline.json`. **Cancel** discards pending edits. Frontline is enabled by default with **50 m**. Applying a change to **Enable Frontline** clears or restores the overlay in the current battle or replay.

The classic Garage welcome shows the minimap from a Prokhorovka replay with Frontline active and explains how sightings affect the boundary. **Got it** saves the acknowledgement. **Close** or **Esc** defers the welcome until the next launch. When Frontline is off, its welcome opens only on request. If Tankmate Signal is installed and both welcomes are due, they open one at a time.

From the Garage, select **Settings → Mods → Frontline → Show welcome** to open it again. Closing the welcome returns you to the same Settings tab with your pending edits.

The welcome and Settings labels follow the client language across all 25 supported locales, with English as the fallback.

Frontline, Tankmate Signal, and WWII Facts bundle the same native Mods UI under distinct asset names. Update the installed packages together to get the matching Settings controls.

## Build and install

From the repository root in 64-bit PowerShell, with the game closed:

```powershell
$gameRoot = 'D:\Games\Wargaming.net\World_of_Tanks_EU'
.\Build-AndInstall.ps1 -Mod frontline -GameRoot $gameRoot
```

The installer selects the newest numbered folder under the client's `mods` directory. Add `-PackageOnly` to build `dist/frontline.wotmod` without modifying the client. To uninstall, close the game and remove `frontline.wotmod` from the corresponding numbered folder. Keep the settings file to preserve your preferences.

The included native minimap movie was built for the EU 2.4.2.1 client. The build compares its source movies against the installed client and reports a mismatch. Frontline and other mods that provide `res/gui/flash/minimap.swf` share that asset path.

## Development

```powershell
.\Test-Mod.ps1 -Mod frontline
.\Build-AndInstall.ps1 -Mod frontline -GameRoot $gameRoot -PackageOnly
python -B mods/frontline/tools/verify_package.py mods/frontline/dist/frontline.wotmod
```

If the stock minimap changes, inspect its API and rebuild the movie and its checksum metadata with Java 17+ and FFDec 26.5.0:

```powershell
python -B mods/frontline/tools/build_minimap_ui.py --game-root $gameRoot --ffdec 'C:\Tools\ffdec'
```

In the game, confirm updates after spotting and losing contact, minimap resizing, Settings Apply and Cancel, and cleanup when leaving the replay. The Python tests cover the geometry, contact lifecycle, config, and marker filtering.
