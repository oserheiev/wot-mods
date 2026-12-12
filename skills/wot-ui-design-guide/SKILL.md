---
name: wot-ui-design-guide
description: Use when designing, implementing, updating, or reviewing native-looking World of Tanks mod UI in the Garage, battle HUD, Settings, dialogs, tooltips, notifications, chat, or minimap.
---

# World of Tanks UI Design Guide

Use the **stock surface with the same purpose** as the reference. Match its visual hierarchy, placement, controls, and behavior before drawing new artwork. The modern Garage, classic Settings window, and battle HUD use different component families.

## Find the reference

1. Name the surface, what the player needs to notice or do, and when they can interact. Check the target client version, region, game mode, UI scale, and language.
2. Observe the stock screen in context. Record the anchor, bounds, spacing, type, colors, and any relevant hover, pressed, disabled, selected, focused, or unread state. The [surface atlas](references/client-surfaces.md) maps screens to the installed client's assets and gives measured examples.
3. Identify the renderer before implementation. Follow the active view registration for Gameface or Scaleform, or the mod's BigWorld GUI overlay. Verify native linkages, data types, events, and lifecycle in the installed client. Developer inspection files belong in the repository's ignored `.dev-tools/`.

## Design and implement

| Surface | Start with |
|---|---|
| Modern Garage and fullscreen pages | Existing navigation, hierarchy, and responsive list or carousel patterns of the nearest vehicle, crew, mission, or social view. |
| Settings | The shared Mods tab. Use stock tab entries, native field and dropdown skins, and native Apply/OK and Cancel behavior. |
| Dialog, popover, or tooltip | The appropriate stock container and its close/back/focus behavior. Use the same emphasis the host gives to a comparable action. |
| Notification | The closest notification channel and placement. Keep identity, state, and optional action legible at HUD size. |
| Battle HUD, chat, or minimap | The active battle page's native component, anchors, visibility settings, and cursor/focus path. Preserve the battlefield view and input. |

- Match the host's type hierarchy, density, border weight, and state feedback. Classic windows often use charcoal or dark olive surfaces, warm subdued labels, and higher-contrast actions. Modern Gameface values come from the target CSS and its breakpoints. Take exact values from the chosen component.
- Keep names, translations, key hints, and values as runtime text. Persist stable option IDs. Check long labels, non-Latin glyphs, contrast on bright and dark scenes, and both minimum and normal UI scales. Pair state color with text or a recognizable icon.
- In battle, consume only input the new control actually handles. Passive overlays stay click-through. Constrain hit regions to the visible action and clear input capture on hide or disposal. Cover transitions, hidden or resized HUD, minimization, and teardown. Clean up native popups, callbacks, listeners, and display objects.
- For a server-backed action, keep the stock identity, eligibility and lifetime. Revalidate at click time and prevent duplicate submissions. Remove the old view on scene change and let the stock model determine whether an active item should appear in the next scene.
- For visual exploration, compare concepts at equal HUD scale with identical content. Vary layout, silhouette, or emphasis before adding material detail. Use generated art as a concept reference and keep interactive text, hit bounds, and states in the game UI.

### Check one variant in the client before expanding

For new UI, reuse the closest stock component and its renderer where they support the intended behavior. Derive alignment and width from the visible host component. When adapting a stock container for custom content, check that it can render and interact with the bundled content in the installed client before building the full view.

For an approved concept, record the few visible details that define it, such as the anchor, text alignment, silhouette, and state feedback. Build one representative variant with its important states first. Compare a capture from WoT with the approved concept using the same content and on-screen scale. Resolve differences in those details before applying the design to the remaining variants.

### Keep previews and gameplay in sync

Share the gameplay renderer or layout rules with Settings and welcome previews where practical. Feed them the same text, option values, and visual states. A Settings preview reads pending edits when the setting is meant to preview immediately. Define intentional differences, such as a fixed-size Settings sample for a resizable HUD banner. Route demo clicks and hotkeys to simulated results without calling the live action. Update the welcome when the player-facing behavior or controls change, and check its example against the current game view.

### Preserve stock state around mod actions

For each native flow the mod extends, check the selected tab or recipient, focus, pending edits, and input ownership before and after the affected action. For actions that can be rejected, display success only after the client accepts the action, and check the rejection label, click behavior, and hotkey behavior together. See the [surface checks](references/client-surfaces.md#surface-checks) for concrete scenarios.

## Example

For a banner style carousel, use native sound buttons for the previous and next actions as in the [shared Settings extension](../../mods/tankmate-signal/src/scaleform/SettingsWindowUI.mods.as). Localize the label and style names with the mod's English fallback. Both previews read the staged selection. Apply or OK saves its stable ID, and Cancel restores the saved selection. Compare the preview against Garage and battle frames at actual size.

## Verify

- Rebuild changed Scaleform movies and companion build metadata with the existing builders. Run the affected mod tests, package-only build, stored ZIP verifier, and `git diff --check`. The client runtime uses Python 2.7.
- Exercise the affected flow in the installed client. For Settings, cover both tab levels, adjacent stock tabs, focus and capture, Apply/OK, Cancel, and persistence after restart. For battle, cover the relevant mode, HUD and cursor visibility, transitions, and uninterrupted stock input. Use replays for visual and offline checks and a live session for server-backed interactions.
- Report client observations separately from static and mocked checks, with any live scenarios still pending.
