# 4. Apple Pencil and game controller

-=S=- is made for two hands: the **Pencil** in one hand does the work, a **game controller** (or the on-screen puck) under the other thumb turns the view, holds Shift, Ctrl and Alt, sets brush size and strength, and opens pies. This chapter covers the Pencil, the controller, the puck, and how they work together.

## The Apple Pencil

The Pencil works the same in Touch mode and Pencil mode: it is Blender's mouse, everywhere. <mark>Its first touch in the view switches Touch mode to Pencil mode (1.06; see [chapter 3](03-touch-gestures.md#two-ways-to-work-touch-mode-and-pencil-mode)).</mark>

| Pencil | Where | What it does | Notes |
|---|---|---|---|
| Tap | Everywhere | Blender's left click: the active tool's click, select, or one dab where a click paints | |
| Drag (stroke) | Everywhere | Blender's left drag, with **pressure** and **tilt**: sculpt, paint and Grease Pencil strokes, box and lasso select, Tweak, gizmo handles | About 220 Pencil samples a second |
| Drag that starts a transform | Gizmo handles, a tool's drag | Starts where the tip came down, so the handle stays under the tip (1.05) | |
| Hover | 3D view | The cursor and brush ring follow the tip; Blender's buttons light up under it | iPad Pro M2 or later with a hover-capable Pencil |
| Mode button tap | Top row | Switches to **Pencil mode** (a finger's tap does not; see [chapter 3](03-touch-gestures.md)) | 1.04 |
| Hover | Native menus | Lights the row under the tip; resting on a submenu row opens it | |
| Hover with L1 or L2 held | Sculpt, paint, Grease Pencil Draw | Moving the tip left and right sets the brush's size, falloff or strength | See the controller below |
| Drag | Number fields, color wheel | Scrubs the value; changes the color | |
| Double tap on the glass | Node, animation, Sequencer, Image and Clip editors, on empty space | View All | |
| Barrel roll | | Not used yet | |
| Grease Pencil ink | Grease Pencil Draw | A stroke starts exactly where the tip touched down (1.05). Live ink and a predicted tip are in the source but switched off by default | |
| Pressure and tilt settings | Preferences > Input > Tablet | Pressure threshold and softness | Blender's own settings |

### Squeeze (Apple Pencil Pro)

| Where | What a squeeze does |
|---|---|
| Sculpt Mode | Opens the **sculpt pie** at the tip. Let go of the squeeze over an entry to pick it; squeeze again to close |
| Edit Mode (mesh), with a selection tool | Opens the **modeling pie** (Vertex, Edge, Face, Mesh, Transform); closing it on Vertex, Edge or Face switches the select mode |
| Grease Pencil Draw Mode | Opens the **Grease Pencil pie** (Draw, Fill, Shapes, Edit). With a shape still open for edits, it **confirms** the shape |
| Grease Pencil Sculpt Mode, Weight Paint, Vertex Paint, Edit Mode | Opens that mode's **Grease Pencil pie** (1.05) |
| A modeling or transform tool is running (Bevel, Inset, Loop Cut, Extrude, Move...) | **Confirms** it and goes back to your last selection tool |
| A non-selection tool is active but not running | Goes back to your last selection tool |
| Knife | The first squeeze ends the line you are drawing; the next one makes the cut |
| A native menu row lit by the hovering tip | That row's right-click menu (Add to Quick Favorites...) |
| Object Mode with a selection tool | Nothing (no pie there yet: use the puck's or the D-pad's Quick Menu hold for the mode pie) |
| Desktop style | Nothing, except with Shift or Ctrl held (below) |
| **Shift held** (puck, controller or keyboard), any style | Blender's **middle button**: pressed where the Pencil hovers and held while it hovers, so moving the tip is a middle drag (orbits the 3D view, pans a 2D editor, picks a transform's axis). A quick squeeze is a middle click (1.05) |
| **Ctrl held**, any style | Blender's **right button**, the same way: context menus, a tool's cancel and Blender's other right-click actions (1.05) |
| Shift and Ctrl held together | As without them |

### Double tap on the Pencil's side (Pencil 2 and Pro)

| Where | What it does |
|---|---|
| Touch style | The previous tool or brush (in a pie mode, the pie's previous entry) |
| Desktop style | Right click: the context menu, or Cancel in a running tool |

> Both gestures follow iPadOS Settings > Apple Pencil: set one to **Ignore** and -=S=- ignores it. Any other choice there is replaced by the actions above.

### The Pencil's battery

<mark>The mode button in the top row shows the Apple Pencil's charge (1.06).</mark>

| Charge | In Pencil mode | In Touch mode |
|---|---|---|
| Above 50% | <mark>The pencil icon filled in green; the fill gets shorter as the charge drops</mark> | <mark>The hand, with a small pencil beside it filled the same way</mark> |
| 50% to 25% | <mark>Yellow</mark> | <mark>Yellow</mark> |
| Below 25% | <mark>Red</mark> | <mark>Red</mark> |
| 10% and under | <mark>Only the pencil's outline</mark> | <mark>Only the outline</mark> |

- <mark>A short tip, "Apple Pencil battery 10%", shows once at 10% and once at 5%. It waits until your stroke or tool has ended.</mark>
- <mark>VoiceOver reads the level with the button.</mark>
- <mark>The level comes over Bluetooth, so iPadOS asks for Bluetooth the first time. Of the devices with a battery level, -=S=- connects only to an Apple Pencil.</mark>
- <mark>The gauge shows when the Pencil reports a level. Otherwise the button stays as it was.</mark>

### Your resting hand (palm rejection)

- While the Pencil is on the glass, finger taps, drags and holds are ignored, and a palm next to the Pencil never counts as a second finger.
- A finger that lands during a stroke never pulls a straight line into it.
- **Pencil mode:** a hand resting where a click paints never paints; it opens the context menu only if the Pencil is away (not hovering in the last 0.5 s, not lifted in the last 1.5 s).
- **Touch mode:** a finger drag paints, so a sliding palm can paint. Use Pencil mode for drawing with your hand on the glass. <mark>The Pencil's first touch in the view switches to it for you (1.06).</mark>
- <mark>**If your hand lands before the tip,** what it began in the half second before the Pencil is taken back, and so is a quick finger stroke you meant (1.06). A stroke that ended earlier stays.</mark>
- <mark>**Until the Pencil lifts,** a finger or the side of your hand makes no mark, opens no menu, undoes nothing and does not move the view. A hand that rests on does nothing until it lifts. While the Pencil hovers, a new finger starts no stroke (1.06).</mark>
- <mark>**What can still happen:** a hand that lands between two strokes and slides can turn the view, and a two-finger tap just before the Pencil still undoes. A menu your hand had already opened stays open. A mark your hand made stays if you pressed a key or a button in between, or if a tool is still running. While a finger pans a node editor, a short tap of the Pencil can do nothing: tap again (1.06).</mark>
- <mark>**If your hand still leaves a mark,** `hand_touches.txt` in Files > On My iPad > -=S=- helps us find out why. It has a line for each touch that counted for nothing: the date and time, the reason, the size of the contact and how long it lasted. No names and nothing of your work. It stays on your iPad unless you send it (1.06).</mark>

### Haptics

The Apple Pencil Pro gives a small tap at the tip for snaps, toggles, picks and drops (the iPad itself has no haptic motor).

## Game controllers

### Which controllers

| Controller | How it connects | Status |
|---|---|---|
| **Nintendo Switch 2** Joy-Con 2 (left, right or both), Pro Controller 2, GameCube controller for Switch Online | -=S=-'s own Bluetooth driver (iPadOS does not see these as controllers). Pair by holding Sync until the lights sweep | Tested |
| **Xbox** Wireless (Series X\|S, One, Elite 2, Adaptive), **PlayStation** DualShock 4, DualSense, DualSense Edge, **Switch Pro**, **MFi** (Backbone, Kishi, Nimbus+...) | iPadOS's own Bluetooth pairing | Supported; not yet tested on every model |
| The on-screen puck's stick, L1 and L2 | Built in | Works exactly like a controller's |
| Siri Remote, simple gamepads, 3D mice | | Not supported |

One controller is read at a time. Buttons work **by position, not by label**: "bottom face button" is A on Xbox, Cross on PlayStation and B on Nintendo.

**Either hand.** The right side copies the left: the right stick works as the left stick, R1 as L1, R2 as L2, R3 as L3, and the four face buttons as the D-pad. So you can hold the controller in whichever hand is free. (While a pie or a meter is open, the face buttons pick and go back instead.)

**Battery.** A controller icon appears in the top row while one is connected; tap it for its name and battery.

**Waking.** A controller that connects while the app is idle wakes it (1.05).

### The controller map

| Control | Where | What it does |
|---|---|---|
| **Left stick** (or right stick) | 3D view | **Orbits** around the selection, like a game camera (it never flips over the top). It first leaves a camera or side view |
| Left stick, with Orbit Method at Trackball (Preferences > Navigation) | 3D view | Turns the view freely about its own up and right axes, like Blender's Trackball (1.05) |
| Left stick | A pie is open | Points at an entry |
| Left stick, sideways | A size or strength meter is open | Changes its value |
| **Options / View / Share / Minus** | 3D view | **Frames** the selection (everything if nothing is selected) |
| **D-pad Up** (or the top face button) | Anywhere | Holds **Shift** |
| **D-pad Right** (or the right face button) | Anywhere | Holds **Ctrl** |
| **D-pad Down** (or the bottom face button) | Anywhere | Holds **Alt** |
| **D-pad Left** (or the left face button), tap | Touch | **Quick Favorites** |
| D-pad Left, hold | Touch, 3D view | The **mode pie**: point with the stick, let go (or press the bottom face button) to pick |
| **L1** | Edit Mode (from Object Mode it enters Edit Mode first) | Vertex select |
| **L2** | Edit Mode | Face select |
| **L1 + L2** | Edit Mode | Edge select |
| **Hold L1** | Sculpt, paint, Grease Pencil Draw | The **Size** meter: change it with the stick or by moving the Pencil |
| **Hold L2** | Sculpt and paint | The **Falloff** meter (soft to hard edge) |
| **Hold L1 + L2** | Sculpt, paint, Grease Pencil Draw | The **Strength** meter |
| **L3** (click the stick) | Sculpt, Edit Mode with a selection tool, Grease Pencil Draw | Opens the mode's **pie**, at the Pencil's last point (or the center of the screen) |
| L3 | A modeling or transform tool is running or active | **Confirms** it and goes back to the selection tool |
| L3 | Knife | Makes the cut |
| L1 / L2 | A pie is open | Next / previous palette |
| Bottom face button | A pie is open | Picks the highlighted entry |
| Right face button | A pie is open | Back, or closes the pie |
| Start / Menu / Plus, Home / PS / Xbox | | Not used (Home is kept from iPadOS while -=S=- is in front) |

**Not on the controller (yet):** panning and zooming (use two fingers), undo and redo (two- and three-finger taps, or Ctrl-Z), symmetry (the Symmetry button), and a way to remap the buttons.

**Solo Joy-Con 2.** A single left Joy-Con is held upright: its rail buttons SL and SR pick and go back. A single right Joy-Con: R is L1, ZR is L2, its stick click is L3, Plus frames, and its four face buttons are the D-pad.

**Settings.** Preferences > Navigation > Gamepad: Gamepad Navigation on or off, orbit speed (120° a second), dead zone, orbit around the selection, invert horizontal and vertical.

### Working with the Pencil and a controller together

The controller's hand holds keys and turns the view while the Pencil works. Everything below works at the same time as a stroke.

| Hold or press | With the Pencil | Result |
|---|---|---|
| Left stick | While stroking | Orbits as you work |
| D-pad Up (Shift) | Stroke | **Smooth** (Sculpt and Grease Pencil) |
| D-pad Right (Ctrl) | Stroke | **Invert** the brush (Sculpt); **erase** (Grease Pencil Draw) |
| D-pad Down (Alt) | Stroke | **Mask** (Sculpt) |
| D-pad Right + Down (Ctrl + Alt) | Stroke | Unmask (Sculpt) |
| D-pad Up (Shift) | Tap in Edit Mode | Adds to the selection |
| D-pad Right (Ctrl) | Tap in Edit Mode | Selects the shortest path |
| Hold L1, L2 or both | Move the tip left and right (hovering or touching) | Sets size, falloff or strength, with the brush ring as a preview |
| L3, or squeeze | | Opens the pie at the tip; pick with the Pencil, the stick or the bottom face button |
| D-pad Up (Shift) | Squeeze, then move the hovering tip | Blender's middle-button drag: orbits the 3D view, pans a 2D editor (1.05) |
| D-pad Right (Ctrl) | Squeeze | Blender's right click: the context menu, or cancels a running tool (1.05) |
| Start a Bevel, Inset or Loop Cut with the Pencil | Then L3 or squeeze | Confirms, back to the selection tool |
| L1, L2 | While modeling | Vertex, face or edge select without reaching for the header |
| Options / Minus | | Frames what you are working on |

### Sculpting with both hands: a typical setup

1. Controller in your left hand (or right: it mirrors), Pencil in the other.
2. **Left stick** orbits; **Minus/Options** frames the model.
3. **L3** (or squeeze) opens the sculpt pie: pick a brush with the Pencil; tap the pie's center for the next palette.
4. Hold **L1** and slide the Pencil sideways to set the size; **L1 + L2** for strength.
5. Hold **D-pad Right** to invert (dig in), **D-pad Up** to smooth, **D-pad Down** to mask.
6. Two-finger tap to undo.

## The puck: an on-screen controller

The puck puts the controller's keys under your thumb without a controller: Shift (top), Ctrl (right), Alt (bottom) and the Quick Menu (left), laid out like the D-pad, with an on-screen stick and L1 and L2 above it. When a real controller is used, the puck's matching keys light up, which helps in tutorials.

**Where it is:** since beta 1.05 the puck shows by default as its small dot at the lower left; tap the dot to open it. Hold the Gizmos button in the header and use the **Puck** switch to show or hide it. Since 1.05 a hardware keyboard no longer hides it, and the dot keeps clear of the tool column and the other controls, going back to its own spot when that is free. (In 1.04 the puck started hidden: switch it on as above.)

| Gesture | Part | What it does |
|---|---|---|
| Tap | Shift, Ctrl, Alt | Holds the key for your next touch |
| Double tap | Shift, Ctrl, Alt | Locks it on |
| Hold | Shift, Ctrl, Alt | Holds it while another finger works |
| Tap | Quick Menu | Quick Favorites |
| Hold, drag, release | Quick Menu | The mode pie |
| Push | Stick | Same as the controller's left stick: orbit, point in a pie, set a meter |
| Tap | Stick | Same as L3: the pie, confirm, or the Knife's cut |
| Push | Stick, while a move, rotate or scale runs | The **axis puck**: up Z, right Y, down X; its left button frames the selection; a tap on its center confirms (1.04) |
| Hold | L1, L2 (two fingers for both) | Same as the controller's L1 and L2 |
| Drag / tap / hold + second finger | Center | Move it / shrink to a dot and back / resize it |

> In Touch mode one finger no longer turns the view, so the puck's stick (or a controller) is the way to orbit by hand. <mark>With a mouse, drag with the middle button (1.06).</mark>

<mark>**The Slim puck** leaves out the stick, L1 and L2, for when a real controller or a mouse turns the view; [chapter 3](03-touch-gestures.md#the-puck) says how to pick it. A real controller works the same with either puck (1.06).</mark>

## Pies

| Pie | Opens with | Palettes |
|---|---|---|
| Sculpt | Squeeze, L3, the puck's stick tap | Sculpt, Move, Select, Edit, Cloth, Paint, plus size and strength meters |
| Modeling | Squeeze, L3, the puck's stick tap (Edit Mode, selection tool) | Vertex, Edge, Face, Mesh, Transform |
| Grease Pencil Draw (1.04) | Squeeze, L3, the puck's stick tap | Draw, Fill, Shapes, Edit; a double tap on the Pencil switches pen and eraser |
| Grease Pencil Sculpt, Weight Paint, Vertex Paint, Edit (1.05) | Squeeze, L3, the puck's stick tap, in that mode | Sculpt; Weight; Vertex; Select, Transform, Stroke and Stroke Actions |
| Blender's mode pie | Hold the Quick Menu (puck or D-pad Left) | Object, Edit, Sculpt, the paint modes... |

<mark>Swipe the pie's center to the right for the next palette and to the left for the one before, with a finger or the Pencil (1.06).</mark> <mark>With a finger, an entry with a small chevron opens the others behind it at a tap; the Pencil's tap picks at once (1.06).</mark> Each pie reopens on the palette you used last. Edit a pie on the iPad: long press a slot to change it, long press the center to edit the palettes. The icons are in [chapter 2](02-icon-map.md#sculpt-pie).
