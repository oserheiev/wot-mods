# Tankmate Signal alongside XVM

## Why

Since 0.4.4 the package ships `res/gui/flash/battleVehicleMarkersApp.swf`. XVM ships the same path, so the client
ignores the whole Tankmate Signal package. A player with XVM loses every feature.

## Decision

Do what works next to XVM, leave the rest to XVM.

| Friend highlight | Without XVM | With XVM |
|---|---|---|
| Team lists | tinted | untouched |
| Vehicle markers | tinted | untouched, XVM draws them |
| Minimap | tinted | tinted, to be confirmed in the client |
| Vehicle outline | tinted | tinted |

- The marker movie ships as `tankmateVehicleMarkers.swf`. Python points `MarkersManager.MARKERS_MANAGER_SWF` at it
  only while the stock path still holds the stock movie (SHA-256 from the build metadata). Any other marker mod
  therefore keeps its own movie.
- XVM is detected by its `xvm_main` package, at battle and UI time rather than at import.
- Settings labels and the welcome say what stays unchanged with XVM.
- One package. No Scaleform rebuild.

## Approaches rejected

- Split the highlights into optional packages: several files and reliance on the loader's conflict order.
- Write colours into XVM's configuration: the player asked not to change colours under XVM.
- Remove marker tinting: players without XVM would lose it.

## Not covered

- Another mod replacing `playersPanel.swf` or `battleMessenger.swf` still disables the whole package.
  The client loads both by name from `battlePage.swf`, so Python cannot redirect them.
- The welcome's battle illustration still shows tinted team lists.
