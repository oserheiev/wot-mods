# Tankmate Signal

The World of Tanks mod shows alerts when friends come online or go offline.

## Language

**Friend**:
A player on the local player's World of Tanks friends list. Every friend is eligible for presence notifications.

**Presence notification**:
A brief popup when a friend's status changes between online and offline. It appears on the left side of the local player's screen, or at the top centre with the Top announcement banner style. Popups appear while the hangar or battle interface is visible. The friends list's initial status snapshot is silent.

**Battle notification**:
A presence notification shown below the left team panel during battle. When that panel is hidden, the notification appears beside battle chat if chat is available. The Top announcement style instead stays at the top centre, below the battle friend announcement.

**Battle friend**:
A friend whose account is in the current Random Battle roster and who is outside the local player's Platoon. Battle friends may belong to either team. The client's current Platoon membership determines whether the friend color applies.

**Battle friend announcement**:
A single silent notice below the countdown when there is a battle friend. Its visible time excludes periods when the HUD or game window is hidden.

**Notification stack**:
A group of up to three presence notifications visible at the same time. The Top announcement style shows one at a time.

**Pending notification**:
A presence notification waiting for a slot in the notification stack. When the game window is visible, only the latest pending notification received for each friend while visible is kept. Every change received while minimized is kept. Queued notifications appear in the order their status changes were received once the game window and the hangar or battle HUD are visible.
