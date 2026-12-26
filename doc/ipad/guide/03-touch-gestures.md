# 3. Touch gestures

Every finger gesture in -=S=-, and what it does in each mode and editor. Pencil gestures are in [chapter 4](04-pencil-and-controller.md).

## Two ways to work: Touch mode and Pencil mode

What **one finger** does on your work depends on how you work:

- **Touch mode** (the default since beta 1.04): one finger does what a mouse's left button does: it selects, box-selects, drags handles, runs the active tool, and sculpts, paints and draws. **Two fingers** pan and zoom, <mark>and **three fingers** turn the 3D view (1.06)</mark>.
- **Pencil mode** (how every beta before 1.04 worked): the Pencil does that work and **one finger turns the view**.

**Switching:** the mode button in the top row shows a pointing hand in Touch mode and the Apple Pencil in Pencil mode. Tap it **with the Pencil** to switch to Pencil mode (a finger's tap shows how); any tap switches back. The same choice is **Work With** in Preferences > Input > Touch, for VoiceOver, Switch Control and keyboards. The choice applies only in the Touch interface: the Desktop style and the sculpting style always use the Pencil mode rows.

<mark>**The Pencil switches by itself (1.06).** In Touch mode, touch the 3D view or another editor's canvas with the Apple Pencil and -=S=- goes to Pencil mode at once; that stroke counts already. The button changes and a short tip says "Pencil mode". What your hand began in the half second before is taken back, and until the Pencil lifts, fingers and the side of your hand do nothing. The Pencil on a button, a panel or a menu switches nothing.</mark>

- <mark>**Back to Touch mode:** tap the mode button, with a finger or the Pencil.</mark>
- <mark>**To draw with fingers and the Pencil side by side:** turn off "Switch to Pencil Mode When Apple Pencil Draws", beside Work With in Preferences > Input > Touch.</mark>

> **Before beta 1.04** every finger worked as in Pencil mode below.

**Timings.** A hold is 0.45 s (0.6 s in the sculpting style). A double tap is a second tap within 0.35 s and about 40 pt of the first. A hold allows 10 pt of movement.

## Everywhere

| Gesture | What it does | Notes |
|---|---|---|
| Two-finger drag | Pans the view or canvas | In every editor, staying under your fingers (1.04). A palm next to the Pencil does not count as a second finger |
| Pinch | Zooms the view or canvas<mark>, also while another finger already rests there (1.06)</mark> | On Properties, the Outliner and other native panels it scales the text, icons and rows instead |
| Two-finger tap | **Undo** | While a tool is running (Bevel, Move, Loop Cut...) it **cancels** the tool instead. Works with the Undo and Redo buttons hidden |
| Three-finger tap | **Redo** | |
| Four-finger tap | Focus Mode: the editor fills the screen with its panels hidden | Blender's own; not yet tuned for Touch |
| Two-finger double tap | View All | In the node editors, animation editors, Sequencer, Image/UV and Movie Clip editors |
| Edge swipe from the left or right | Shows the Toolbar or Sidebar | Only in a 3D view in Focus Mode |
| A mouse | <mark>Is Blender's mouse, not a finger: its buttons and wheel do what they do on a computer (1.06)</mark> | See [chapter 5](05-keyboard-and-mouse.md) |
| Three-finger drag | <mark>In Touch mode, turns the 3D view (1.06)</mark> | <mark>Nothing in Pencil mode and over the 2D editors</mark> |
| Two-finger twist | Nothing yet | Rotating by twist is planned |

## The 3D view in Touch mode

Touch mode is the default since beta 1.04, in the Touch interface.

| Gesture | Object, Edit and Pose Mode | Sculpt, Vertex/Weight/Texture Paint, Grease Pencil Draw/Sculpt/Weight/Vertex, Curves Sculpt |
|---|---|---|
| Finger lands | The cursor moves there and what is under it lights | Same |
| One-finger tap | Selects (the active tool's click); a tap on empty space deselects all | **A dab**: one touch of the brush |
| Double tap | Frames the selection (everything if nothing is selected) | Frames (the first tap also dabs) |
| One-finger drag | **The active tool's drag**: Select Box box-selects (the default), Lasso and Circle draw their shape, Tweak moves what it starts on, the Move tool moves, Extrude with Tweak extrudes the face under the finger, Knife cuts. It does not turn the view | **A stroke**: sculpts, paints or draws, at full strength (a finger has no pressure) |
| Drag starting on or near a gizmo handle | Takes the handle (reaches about 22 pt around it) | |
| A drag that starts a transform (a handle, a tool's drag) | Starts where the finger came down, so the handle stays under it (1.05) | |
| A second finger lands during a drag | Ends the drag or stroke where it is; then two fingers pan and zoom | Same |
| Hold still | The context menu (Blender's right-click menu) | The mode's context menu |
| Three-finger drag | <mark>Turns the view, with your Orbit Method. It never zooms. In a camera's view it does nothing, unless Lock Camera to View is on: then it turns the camera. Nothing while a tool runs. Preferences > Input > Touch > Three-Finger Orbit turns it off (1.06)</mark> | Same |
| Two-finger drag or pinch in a camera's view, with Lock Camera to View on | <mark>Moves the camera: sideways with a drag, nearer or farther with a pinch (1.06)</mark> | Same |
| Turning the view another way | Tap the puck's dot (lower left) to open it and push its on-screen stick, or use a game controller's left stick, the navigation gizmo or the View menu. A finger presses the gizmo's buttons (1.04) | Same |

## The 3D view in Pencil mode, and in the Desktop style

How fingers worked before beta 1.04, and how they always work in Desktop.

| Gesture | Object, Edit and Pose Mode | Sculpt, paint and Grease Pencil paint modes |
|---|---|---|
| Finger lands | The cursor moves there | Same |
| One-finger tap | Selects | Moves the cursor only (no dab) |
| Double tap | Frames the selection (everything if nothing is selected) | Frames |
| One-finger drag | **Orbits the view** | **Orbits the view** |
| One-finger drag, with Orbit Method at Trackball (Preferences > Navigation) | Turns the view as Blender's trackball does, in any direction (1.05) | Same (1.05) |
| Two-finger drag or pinch in a camera's view, with Lock Camera to View on | <mark>Moves the camera: sideways with a drag, nearer or farther with a pinch (1.06)</mark> | Same |
| One-finger drag in a camera's view, with Lock Camera to View on | <mark>Turns the camera (1.06)</mark> | Same |
| Hold still | Presses at once (so hold, then drag, is a slow left drag: box select, a handle, a tool); if you lift without moving, the context menu opens | **Pencil mode:** the context menu only, without painting, and nothing at all right after the Pencil hovered or lifted (a resting hand). **Desktop:** press, then the context menu, as on the left |
| While the Pencil is on the glass | Finger taps, drags and holds are ignored | Same |
| Desktop only: finger near an area's edge | Drags the edge; a held finger on a header picks the editor up to dock it | |

## The 3D view in the sculpting style

| Gesture | What it does |
|---|---|
| One-finger tap | Selects (Object and Edit Mode); in Sculpt Mode it does nothing |
| Double tap | Frames |
| One-finger drag | Orbits |
| Hold (0.6 s) | The context menu in Object and Edit Mode |
| Two-finger tap | Undo |

## While a tool is running

Move, Rotate, Scale, Bevel, Inset, Loop Cut, Knife and the rest show a bar with **Confirm** and **Cancel**. A tap in the view never ends a tool by accident.

<mark>A tool you start with a keyboard's key, or with a mouse, has no bar: it follows the pointer, and a click confirms, as in Blender on a computer. In Touch mode, put a finger on the view and the bar comes up (1.06). See [chapter 5](05-keyboard-and-mouse.md#shortcuts-with-a-mouse-as-on-a-computer).</mark>

| Gesture | A tool that sets a value (Bevel width, Inset, a move) | A tool that points (Loop Cut's ring) |
|---|---|---|
| One-finger (or Pencil) drag | Changes the value by how far you drag; never confirms | Points: the ring follows |
| Tap | Nothing | Moves the pointer there |
| Two-finger tap | Cancel | Cancel |
| Two-finger drag or pinch | Pans or zooms the **view**, and leaves the tool's value alone | Same |
| Two fingers during Fly or Walk | Nothing (end them with the bar or a keyboard) | |
| Bar buttons | Confirm, Cancel and the tool's own options (Clamp, Segments, Affect, axis...) | Same |
| <mark>Undo, from its button or Edit > Undo (1.06)</mark> | <mark>Cancel</mark> | <mark>Cancel</mark> |
| <mark>Redo, Delete in the Outliner, Menu Search, another workspace (1.06)</mark> | <mark>Nothing, until you confirm or cancel</mark> | <mark>Same</mark> |

## Pies

The -=S=- pies (Sculpt, the modeling pie in Edit Mode, Grease Pencil Draw) open with a Pencil squeeze, a controller's stick click or a tap on the puck's stick. Blender's own pies (the mode pie, keyboard pies) show as native pies.

| Gesture | -=S=- pies | Blender's pies |
|---|---|---|
| Tap an entry | Picks it<br><mark>With a finger, on an entry with a small chevron: opens the others behind it; the next tap picks (1.06)</mark> | Picks it |
| Press, drag to an entry, release | Picks it<br><mark>With a finger, also one of the others behind the entry you started on (1.06)</mark> | Picks it |
| Tap beside the open second row | <mark>Closes that row; the next tap beside the pie closes the pie (1.06)</mark> | |
| Tap the center | **Next palette** (Sculpt, Move, Select, Edit, Cloth, Paint...) | Closes the pie |
| Drag the center sideways | <mark>Right: the next palette. Left: the one before (1.06)</mark>. <mark>One swipe is one step; lift the finger to swipe again (1.06)</mark> | |
| Long press the center | Edits the palettes | |
| Hover the Pencil over a slot, or rest a finger on it | Fans out its alternates (up to three) | |
| Long press an empty slot | Fills it | |
| Reopening | Opens on the palette you used last, even after a relaunch | |

## The Touch interface's own controls

### Top row and header

| Gesture | Control | What it does |
|---|---|---|
| Tap | S menu, New, Open, Save, Import, Export, Menus, workspace, Scene, Render, Help, Preferences, controller icon | Opens or runs it (Import opens the file picker at once) |
| Tap | Mode button | The object's modes |
| Tap | Editor menus (the More dots) | View, Select, Add, Object and the other editor menus |
| Tap | Snap, Proportional Editing, Gizmos, Overlays | Turns it on or off |
| **Hold** | Snap | What to snap to |
| **Hold** | Proportional Editing | The falloff curves (and Connected Only, Projected, size in Edit Mode) |
| Tap | Mode button (hand or Pencil) | With the Pencil: switches to Pencil mode. With a finger: in Touch mode it shows how; in Pencil mode it switches back to Touch mode. <mark>It also shows the Apple Pencil's battery (1.06; see [chapter 4](04-pencil-and-controller.md#the-pencils-battery))</mark> |
| **Hold** | Gizmos | The Gizmos popover, with the **Puck** and **Undo and Redo** switches<br><mark>and **Puck Style**: Controller or Slim (1.06)</mark> |
| **Hold** | Overlays | The Viewport Overlays popover |
| Tap / hold | Viewport Shading | Tap: Wireframe, Solid, Material Preview, Rendered. Hold: shading options |
| Tap | Transform Orientation, Pivot Point | The list of choices |
| Tap | Selectability & Visibility | One row per object type: selectable and visible |
| VoiceOver | Any tap-or-hold button | The hold is the VoiceOver action "Options" |

### Sculpt Mode's controls

| Gesture | Control | What it does |
|---|---|---|
| Tap | **Symmetry** | Switches the mirror on (X, or the axes you used last) or off |
| **Hold** | Symmetry | Blender's Symmetry options (Mirror, Lock, Tiling...) without switching anything |
| Tap | Subdivision | Multiresolution: level, Subdivide, Rebuild, Delete Higher and Lower |
| Tap / drag | Radius, Strength, Hardness | Tap to type a number, drag to scrub |

### Tool column, Undo and Redo

| Gesture | Where | What it does |
|---|---|---|
| Tap | Tools button | Folds or unfolds the column (it starts folded) |
| Tap | A tool | Makes it the active tool |
| **Hold** | A tool that heads a group | The group's other tools (for example Select Box, Circle, Lasso, Tweak) |
| One-finger drag | The column | Scrolls it, with a soft glow following your finger |
| Tap | Undo, Redo arrows | Undo, Redo (hidden by default since beta 1.04: turn them on in the Gizmos popover) |

### The toolbar on the right, its panes and the drawer

<mark>Since beta 1.06 the toolbar's icons are, from the top, **Outliner**, **Properties**, **N Panel** (N), **Add-ons** (+) and **Drawer**; in Sculpt Mode, Symmetry and Subdivision come first. An icon is yellow while its pane is open. The Editors list is gone.</mark>

| Gesture | Where | What it does |
|---|---|---|
| Tap | Outliner, Properties | Opens or closes the pane |
| Tap | N, + | <mark>Opens or closes that pane, in the same column. Panes stack in the toolbar's order; when there is no room for one more, the one opened longest ago closes (1.06)</mark> |
| Drag | The column's edge, on the side of the view | <mark>Makes the column wider or narrower, for all its panes. The drag can start a little to either side of the edge (1.06)</mark> |
| Double tap | The column's edge | <mark>The default width again (1.06)</mark> |
| Drag up or down | Between two open panes | <mark>Gives one pane more height and the other less; the drag can start a little above or below the gap. A double tap brings back the default heights (1.06)</mark> |
| Hold, or point with a mouse | The column's edge, between two panes, the drawer's edge | <mark>A soft light shows the handle; at rest nothing is drawn there (1.06)</mark> |
| Drag up | The drawer's edge | <mark>The drawer grows and covers the panes on the right (1.06)</mark> |
| Tap | Drawer | <mark>Opens or closes the drawer. It always opens: with the editor you last had in one, or the Timeline (1.06)</mark> |
| Tap | The name of the editor that shows, in the drawer's bar | <mark>Its menu: its modes, if it has any, then the editors (General, Animation, Scripting, Data). Pick one to show it in the drawer. With two tabs or more, Close Tab is at the end (1.06)</mark> |
| Tap | Another tab | Shows that tab's editor |
| Tap | + beside the tabs | <mark>Adds a tab with the editor you pick, three at most (1.06)</mark> |
| Tap | Catalogs, in the Asset Browser's bar | <mark>Hides the list of catalogs and brings it back. In a narrow drawer, opens it over the assets (1.06)</mark> |
| Swipe sideways | A drawer's bar that doesn't fit | <mark>Scrolls it; a blue light at an edge shows that there is more (1.06)</mark><br><mark>A swipe that starts on a search field scrolls too; a tap puts the cursor in it (1.06)</mark> |
| Tap | Sidebar button on the drawer bar | The native sidebar of the Dope Sheet, Graph Editor, Drivers, NLA and node editors (1.05). <mark>With add-ons that have panels there, a menu: Sidebar or Add-ons (1.06)</mark> |
| Drag | The drawer's top edge | Resizes the drawer (up to two thirds of the screen); drag down to hide it |
| Tap | Fill Screen, Exit Full Screen | The drawer's editor full screen and back |
| Drag sideways | A header too narrow for its buttons | Its groups fold to their icons first; then the header scrolls (1.05) |

#### Inside the panes

| Gesture | Where | What it does |
|---|---|---|
| Tap | N Panel's tabs | Item, Tool and View in the 3D view; another main editor shows its own sidebar |
| Tap | A row in Add-ons | <mark>Opens or closes that add-on's panels, right there (1.06)</mark> |
| Tap | Show in Blender's Sidebar | <mark>For a panel -=S=- can't read whole, in the 3D view: shows it as Blender draws it (1.06)</mark> |

#### The Asset Browser, in the drawer

| Gesture | Where | What it does |
|---|---|---|
| Tap | The library, on top of the catalog list | <mark>Your asset libraries, to pick one (1.06)</mark> |
| Tap | A catalog | <mark>Shows only its assets, and those of the catalogs inside it (1.06)</mark> |
| One-finger drag | The assets | <mark>Scrolls them from anywhere, also between two columns (1.06)</mark> |
| Hold, then drag | An asset | <mark>Picks it up; drop it in the 3D view (1.06)</mark> |
| Tap | The arrow beside a catalog | <mark>Shows the catalogs inside it: they unfold under it and its row stays where it is, or moves up just enough to show the first ones (1.06)</mark> |

### Properties and other panels

| Gesture | Control | What it does |
|---|---|---|
| Tap / swipe | Tab rail | Picks a tab; a swipe along the rail steps to the next or previous one |
| One-finger drag | Panel | Scrolls. <mark>There is no scroll bar; a soft blue light at an edge shows that there is more beyond it (1.06)</mark> |
| Tap | Section header | Opens or closes the section |
| Drag across | Section headers | Opens or closes every header you pass |
| Long press | Any property | Blender's property menu: Insert Keyframe, Reset to Default, Copy Data Path... |
| Tap | Keyframe dot | Inserts a key; tap again to delete it |
| Hold, then drag across | Switches and checkboxes | Sets them all like the first one |
| Tap or drag across | Segmented control (choices side by side) | Picks the segment under the finger. <mark>A choice that does not apply right now is greyed, as a switch is; it still takes a tap (1.06)</mark> |
| **Hold** | A button with a corner triangle | Its hold action (never also the tap) |
| Hold, then drag | A modifier card's grip | Reorders the modifier stack |
| Tap / hold-drag / long press | Color swatch | Opens the color picker / drags the color to another swatch / Copy and Paste |
| Drag starting on it | Color wheel or value bar | Changes the color (the panel does not scroll) |
| Tap / drag / hold | Color ramp | Picks a stop / moves it / adds a stop on an empty track or opens a stop's menu |
| Tap / drag / pinch / hold | Curve widget | Adds a point on empty space / moves a point / pans or zooms / opens the menu |
| Tap / double tap / hold-drag / hold | Lists (vertex groups, material slots...) | Picks / renames / reorders / opens the row's menu. <mark>A tap no longer opens the menu too; a right click does (1.06)</mark> |

### Number fields

| Gesture | What it does |
|---|---|
| Tap | Opens the number pad: type a value, with units |
| Drag sideways | Scrubs the value (Shift on the puck or a keyboard: finer; Ctrl: snaps) |
| Hold, drag down over several fields, then sideways | Edits them together (X, Y and Z at once) |
| Rest your finger for a moment, then drag | <mark>In a drawer's bar that doesn't fit (the frame, Start and End): changes the number. A quick swipe scrolls the bar instead. The Pencil and a mouse drag at once (1.06)</mark> |
| Tap outside the number pad | Applies the value |

### Menus, sheets and search

| Gesture | What it does |
|---|---|
| Tap a row | Picks it; a submenu row slides its submenu in |
| Press the button, drag, release on a row | Picks it |
| Rest a finger on a row for 0.6 s | The row's right-click menu (Add to Quick Favorites...). <mark>It has no Assign, Change or Remove Shortcut in Touch (1.06)</mark> |
| Tap outside, or swipe down | Closes a sheet (settings, Save, welcome) as Cancel |
| Tap the search field | Shows the keyboard (it does not pop up on its own) |
| OK in a settings sheet | <mark>Runs the tool once with your settings. For Select Pattern, Set Attribute and others that Blender runs as you change a value, use Adjust Last Operation after (1.06)</mark> |
| Rename (F2, a marker's double tap) | A native sheet with the name: Rename or Cancel, one undo step (1.05) |

### The puck

The puck is a small floating control with Shift (top), Ctrl (right), Alt (bottom) and the Quick Menu (left), and an on-screen stick with L1 and L2 above it. Since beta 1.05 it shows by default as its small dot at the lower left, and a hardware keyboard no longer hides it (in 1.04 it started hidden). The dot keeps clear of the tool column and the other controls. Show or hide it with the Puck switch in the Gizmos popover (hold Gizmos).

<mark>**Two styles.** Under the Puck switch, **Puck Style** offers **Controller**, the puck with the stick, L1 and L2 over it (the default), and **Slim**, only Shift, Ctrl, Alt and the Quick Menu. During a move, rotate or scale the Slim puck shows the axis buttons over it, and hides them after. In Touch mode the Slim puck has no stick to turn the view: use three fingers, a controller, the navigation gizmo or a mouse's middle button (1.06).</mark>

| Gesture | Part | What it does |
|---|---|---|
| Tap | Shift, Ctrl, Alt | Holds the key for your next touch |
| Double tap | Shift, Ctrl, Alt | Locks it on (a small lock shows) |
| Hold | Shift, Ctrl, Alt | Holds it like a held key while another finger works |
| Tap | Quick Menu | Quick Favorites |
| Hold, drag, release | Quick Menu | Blender's mode pie |
| Drag | Center | Moves the puck (it remembers where) |
| Tap | Center | Shrinks it to a dot, or grows it back |
| Hold the center, then a second finger | Center | Resizes the puck |
| Push | On-screen stick | **Orbits the view** around the selection; with L1 held it sets the brush size |
| Push, with Orbit Method at Trackball | On-screen stick | Turns the view freely, like Blender's Trackball (1.05) |
| Tap | On-screen stick | The stick click: opens the mode's pie, picks in an open pie, or confirms a running tool |
| Push | Stick, while a move, rotate or scale runs | The **axis puck**: up Z, right Y, down X (Blender's X, Y and Z keys). Its left button frames the selection without moving it; a tap on its center confirms (1.04) |
| Hold | L1, L2 | Edit Mode: L1 vertex, L1+L2 edge, L2 face. Sculpt and paint: L1 size, L1+L2 strength |

## The Outliner

| Gesture | What it does |
|---|---|
| Tap a row | Selects it (Ctrl extends, Shift selects a range) |
| Tap the arrow | Opens or closes the row |
| Double tap the name | Renames it |
| Tap the eye, camera or checkbox | Hides, turns off in renders, or excludes a collection, without selecting |
| Hold, then drag a row | Onto a collection: moves it there; onto an object: parents it. <mark>The row's menu closes as you begin to move (1.06)</mark> |
| Long press | The item's Outliner menu |
| Pinch | Scales the text and rows |
| One-finger drag sideways | Scrolls the Outliner sideways (1.05) |

## Node editors, animation editors, Sequencer, Image and Movie Clip

These editors draw on a native canvas and follow one rule: **a finger on empty space pans, a finger on an item moves it** (a node, a key, a strip, a handle). The Pencil on empty space box-selects. They work the same in Touch mode and Pencil mode for now.

<mark>Blender's two round buttons at the top right of the UV Editor, the Image Editor and the Movie Clip Editor, zoom and pan, don't show in Touch: drag and pinch with two fingers (1.06).</mark>

| Gesture | What it does |
|---|---|
| One-finger drag on empty space | Pans |
| One-finger drag on an item | Moves it, links it or slides it (reaches about 22 pt) |
| One-finger drag where a click paints (Image Paint, the Sequencer's Blade) | Pans; only the Pencil paints or cuts |
| Tap | Selects (a tap on empty space deselects) |
| Double tap on empty space | View All |
| Double tap on an item | Blender's double click there (enter a node group, rename a channel) |
| Long press | The editor's context menu at your finger |

| Editor | Gesture | What it does |
|---|---|---|
| Node editors | Tap a node / empty space | Selects it / deselects all |
| | Tap a control inside a node | Opens just that control: a pull-down its menu, a number the number pad, a checkbox flips (1.05) |
| | Tap a node's label, or the active node again | The node's settings in a popover |
| | Double tap a group node | Enters the group |
| | Double tap a Comment node | <mark>Opens the node's own settings, with its text in a box of several lines; a tap elsewhere keeps what you typed (1.06)</mark> |
| | Drag from a header / socket / edge | Moves the node / draws a link (drop on empty space for link search) / resizes |
| | Long press a node / empty space | The node menu / the Add sheet |
| | Hold a socket | The socket's tooltip |
| | Tool strip (Cut Links, Mute Links, Add Reroute, Lasso, Circle, Annotate) | A drag is the tool's stroke |
| Dope Sheet, Timeline | Tap / drag a key | Selects / moves it; long press opens the context menu |
| Graph Editor | Drag a key or handle | Moves it; elsewhere pans; long press: the context menu |
| NLA | Drag a strip | Moves it |
| Channel lists | Tap / double tap a name | Selects / renames it |
| | Drag | Scrolls (the Pencil box-selects) |
| | Long press a row | Its channel menu (Grease Pencil layers too) |
| | Search field | Channel search, with Invert |
| Frame strip | Tap or drag | Sets the frame or scrubs |
| | Tap / drag / double tap / long press a marker | Selects / moves / renames it (in a native sheet) / its Marker menu |
| Sequencer | Tap / drag a strip | Selects / moves it in time |
| | Blade tool | The Pencil's tap cuts; a finger pans |
| | Channel rows | Tap mute or lock; long press for the channel's settings |
| | Tool column | The Sequencer's tools in native columns, the timeline's and the preview's (1.05) |
| Image and UV editor | Tool column | The Image Editor's tools in a native column, in the main view and the drawer (1.05) |
| | Drag a UV (Tweak) or the Move gizmo | Moves the UVs; on empty space pans |
| | Mask mode: drag a point | Slides it |
| | Paint mode | Fingers pan; only the Pencil paints |
| | Double tap | Frames the selected UVs, else the whole image |
| Movie Clip | Drag a marker / point | Moves it; elsewhere pans |
| Spreadsheet | Data Sets in its bar | Shows or hides the data sets as a native list (1.05) |
| Asset Browser in the drawer | Catalogs | A native list of the catalogs (1.05); see [the Asset Browser](#the-asset-browser-in-the-drawer) |
| File Browser in the drawer | Tap a file | <mark>The iPad's own browser: a `.blend` opens, a model shows its import options, a picture or movie goes to the main editor, an add-on asks, then installs (1.06)</mark> |

## 2D drawing views

Since beta 1.04, in files from the **2D Animation** and **Storyboarding** templates the view stays flat to the camera:

- A one-finger drag (where it would orbit), two fingers and the sticks **pan and zoom** inside the camera's frame, and never turn the view.
- Only a drag on the navigation gizmo's ball turns it; the gizmo's **camera button** brings you back to the camera, centered and fitted.
- The Pencil (and a finger in Touch mode) draws as always.
- The gizmo's ball drag works on the iPad in every file.

## The sculpting style's own panels

| Gesture | Control | What it does |
|---|---|---|
| Tap | Objects, Divide, Brush buttons | Opens the panel; tap again to close; several can be open |
| Tap / tap again | An object row | Sculpts that object / renames it |
| Tap | Folder, eye | Opens or closes the folder / hides or shows the object |
| Lift a row and drop it | Between rows, on a folder, on another object | Moves it / files it in the folder / **joins** it into the other object |
| Tap / hold | Symmetry | Switches the mirror / the axis menu |
| Tap | Divide buttons | Divide, Reconstruct, levels, Delete Higher |
