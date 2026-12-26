# 5. Keyboard, mouse and trackpad

## A hardware keyboard

Connect any keyboard (Magic Keyboard, Smart Keyboard, a Bluetooth or USB keyboard) and **Blender's own shortcuts work**, in the Touch and Desktop styles and in every editor. -=S=- passes every key to Blender's keymap unchanged; it adds and removes no shortcuts of its own. *(beta 1.03)*

| What | How it works in -=S=- |
|---|---|
| **Command** | Works as on a Mac: every Ctrl shortcut also works with Command (Cmd-Z, Cmd-Shift-Z, Cmd-S, Cmd-C...). Ctrl works too. Blender makes no Command version of Ctrl-H, Ctrl-M, Ctrl-Space, Ctrl-W, Ctrl-\`, Ctrl-period and Ctrl-Tab |
| **Option** | Is Alt |
| **Number pad** | Works (0 to 9, period, Enter, + − * /). No number pad? Turn on **Emulate Numpad** in Preferences > Input > Keyboard (the number row then works as a number pad, and 1, 2, 3 no longer switch select modes in Edit Mode) |
| **F-keys** | F1 to F23 |
| **Key repeat** | Held keys repeat after 0.5 s, every 0.08 s (iPadOS's own repeat settings can't be read) |
| **Which editor gets the key** | The one under your last touch, Pencil hover or pointer |
| **Native controls** | In Touch, a shortcut opens the native control a tap would: Shift-A the native Add menu, Z the shading pie, F3 the native search. Esc closes it<br><mark>Esc also closes the Overlays and Shading popovers opened from their icons; if a tool is running, it cancels the tool first (1.06)</mark> |
| **Text fields, menus, sheets** | While one is open, it keeps the keys. <mark>After typing a name, a search or a number, tap or click elsewhere (the view, a tool, an Outliner row, a tab): what you typed is kept and the shortcuts work again (1.06)</mark><br><mark>A finger's swipe over a search field leaves the keys with Blender; only a tap starts typing (1.06)</mark> |
| **Number fields** | With a keyboard attached, a tap opens a text field instead of the number pad |
| **The puck** | Stays on screen with a keyboard attached since beta 1.05 (in 1.04 a keyboard hid it) |
| **Keyboard layouts** | Letters follow your layout (a German Z is Z); digits by position |
| **Shift or Ctrl with a Pencil squeeze** | Hold the keyboard's Shift and squeeze the Apple Pencil Pro for Blender's middle button, or Ctrl for its right button (see [chapter 4](04-pencil-and-controller.md)) (1.05) |
| **Changing shortcuts** | Preferences > Keymap is hidden in Touch. Switch to the Desktop style to edit keys there. <mark>A menu row's Assign, Change and Remove Shortcut don't show in Touch either (1.06)</mark> |

> **No Esc key?** The Magic Keyboard for iPad has none. In iPadOS Settings > General > Keyboard > Hardware Keyboard > Modifier Keys, map Caps Lock (or Globe) to Escape. Also: the bar's Cancel button and a two-finger tap cancel a running tool.

### Shortcuts with a mouse, as on a computer

<mark>With a keyboard and a mouse or trackpad, a shortcut does what it does in Blender on a computer (1.06).</mark>

| You do | What happens |
|---|---|
| Press <kbd>G</kbd>, <kbd>R</kbd>, <kbd>S</kbd>, <kbd>E</kbd>, <kbd>Ctrl B</kbd>, <kbd>F</kbd>... | <mark>The tool starts at once from where the pointer stands and follows it, with no button held. No bar shows</mark> |
| Click, or <kbd>Return</kbd> | <mark>Confirms</mark> |
| Right click, or <kbd>Esc</kbd> | <mark>Cancels</mark> |
| <kbd>X</kbd> <kbd>Y</kbd> <kbd>Z</kbd>, a number, <kbd>Shift</kbd>, <kbd>Ctrl</kbd>, the middle button, the wheel | <mark>An axis, an exact amount, finer steps, snapping, picking the axis, the tool's count, as in Blender</mark> |
| Press <kbd>Shift A</kbd>, <kbd>X</kbd>, <kbd>Ctrl A</kbd>, <kbd>F3</kbd>, <kbd>Q</kbd>, <kbd>Z</kbd>... | <mark>The menu, search or pie opens at the pointer, a menu with the row you used last under it</mark> |
| In that menu: the arrows, <kbd>Return</kbd>, <kbd>Esc</kbd>, a letter | <mark>Up and Down move the light, Right and Left go into a submenu and back, <kbd>Return</kbd> runs the lit row, <kbd>Esc</kbd> closes. A letter runs the row where it is underlined; in <kbd>Shift A</kbd>, typing searches</mark> |
| Press <kbd>X</kbd> on an object | <mark>The question stands at the pointer with Delete under it: click, or press <kbd>Return</kbd>. <kbd>Esc</kbd> keeps the object. The <kbd>Delete</kbd> key asks nothing</mark> |
| Press a key with the pointer over the Outliner or Properties | <mark>It works on that editor, not on the 3D view. Over the N Panel and the Add-ons pane only a sidebar's own keys work, such as <kbd>N</kbd></mark> |
| Press a key, then use the Apple Pencil | <mark>The hovering tip moves the tool; a tap confirms</mark> |
| Put a finger on the view while the tool runs | <mark>In Touch mode the bar with Confirm and Cancel comes up, and the finger works as always</mark> |

<mark>**What is different:**</mark>

- <mark>At the edge of the screen a move stops, because iPadOS holds the pointer there. On a computer Blender brings it in again on the other side. Start the move nearer the middle, or type the amount.</mark>
- <mark>In Touch mode, a finger that has slid over the 3D view and still rests there holds a tool back: G begins when you lift it.</mark>
- <mark>In Touch mode, if a finger is resting on the 3D view when you press G, R or S, the object can jump when you next move the mouse. Lift the finger, or move the mouse a little before you press the key.</mark>
- <mark>In Touch mode, a finger held still on the 3D view opens the context menu, and while that menu is open, G and the other shortcuts don't start their tools. Lift the finger and press Esc to close the menu, then press the key again.</mark>
- <mark>The question after <kbd>X</kbd> stays when the pointer moves away. On a computer it closes.</mark>
- <mark>Renaming (<kbd>F2</kbd>) and an operator's settings open in the middle of the screen, not at the pointer.</mark>
- <mark>Over the top row and the tool column a key goes to the 3D view. On a computer it mostly does nothing there.</mark>

### Shortcuts iPadOS keeps for itself

iPadOS takes these before any app sees them. Use the Blender alternative.

| Keys | iPadOS does | In -=S=- use |
|---|---|---|
| Cmd-Tab | App switcher | **Ctrl-Tab** for the mode pie |
| Cmd-Space | Spotlight | **Ctrl-Space** to maximize an area (or a four-finger tap) |
| Ctrl-Space, Globe | Next input language (only with several keyboards installed) | A four-finger tap for Focus Mode |
| Cmd-H | Home Screen | **Ctrl-H** to hide |
| Cmd-Shift-3, Cmd-Shift-4 | Screenshot | |
| Globe + A, C, N, Q, H, arrows | Dock, Control Center, notifications, Quick Note, Home, window tiling | |

### The most-used shortcuts

All of these are Blender's own and work unchanged. Where Ctrl is shown, Command works too (except the keys listed above).

#### Everywhere

| Keys | Does |
|---|---|
| <kbd>Ctrl Z</kbd> / <kbd>Shift Ctrl Z</kbd> | Undo / redo |
| <kbd>Ctrl S</kbd>, <kbd>Ctrl O</kbd>, <kbd>Ctrl N</kbd> | Save, open, new (native sheets in Touch) |
| <kbd>F3</kbd> | Menu search |
| <kbd>F2</kbd> | Rename the active item (a native sheet in Touch, 1.05) |
| <kbd>F9</kbd> | Adjust Last Operation<br><mark>In Touch, its own settings; a message says why when there is nothing to adjust (1.06)</mark> |
| <kbd>Ctrl Space</kbd> | Maximize the area |
| <kbd>Space</kbd> | Play / stop |
| <kbd>Shift</kbd> + a function key | Changes the editor under the pointer or your last touch. <mark>In the drawer the other tabs stay (1.06)</mark> |
| <kbd>Ctrl Tab</kbd> over the Dope Sheet, Graph Editor or Sequencer | From the Dope Sheet to the Graph Editor and back; the Sequencer's other view. <mark>In the drawer the other tabs stay (1.06)</mark> |
| <kbd>N</kbd> / <kbd>T</kbd> | Sidebar <mark>(in Touch the N Panel, a pane on the right, 1.06)</mark> / toolbar |
| <kbd>Q</kbd> | Quick Favorites |
| <kbd>Tab</kbd> / <kbd>Ctrl Tab</kbd> | Edit Mode / the mode pie |

#### 3D view

| Keys | Does |
|---|---|
| <kbd>Numpad 1</kbd> <kbd>3</kbd> <kbd>7</kbd> | Front, right, top view (with Ctrl: back, left, bottom) |
| <kbd>Numpad 0</kbd> | Camera view |
| <kbd>Numpad 5</kbd> | Perspective / orthographic |
| <kbd>Numpad 2</kbd> <kbd>4</kbd> <kbd>6</kbd> <kbd>8</kbd> | Orbit in steps (with Ctrl: pan) |
| <kbd>Numpad +</kbd> / <kbd>Numpad −</kbd> | Zoom in / out |
| <kbd>Numpad .</kbd> | View selected |
| <kbd>Numpad /</kbd> | Local view |
| <kbd>Home</kbd> | View all |
| <kbd>Shift C</kbd> | Reset the 3D cursor and view all |
| <kbd>Z</kbd> / <kbd>Alt Z</kbd> | Shading pie / X-ray |
| <kbd>\`</kbd> | View pie |
| <kbd>.</kbd> / <kbd>,</kbd> / <kbd>Shift S</kbd> | Pivot, orientation and snap pies |

#### Object Mode

| Keys | Does |
|---|---|
| <kbd>G</kbd> <kbd>R</kbd> <kbd>S</kbd>, then <kbd>X</kbd> <kbd>Y</kbd> <kbd>Z</kbd>, a number, <kbd>Return</kbd> | Move, rotate, scale, along an axis, by an exact amount |
| <kbd>Shift A</kbd> | Add menu |
| <kbd>X</kbd> / <kbd>Delete</kbd> | Delete |
| <kbd>Shift D</kbd> / <kbd>Alt D</kbd> | Duplicate / linked duplicate |
| <kbd>Ctrl A</kbd> | Apply |
| <kbd>Ctrl P</kbd> / <kbd>Alt P</kbd> | Parent / clear parent |
| <kbd>Ctrl J</kbd> | Join |
| <kbd>M</kbd> | Move to collection |
| <kbd>H</kbd> / <kbd>Alt H</kbd> / <kbd>Shift H</kbd> | Hide / show / hide the rest |
| <kbd>A</kbd> / <kbd>Alt A</kbd> / <kbd>Ctrl I</kbd> | Select all / none / invert |
| <kbd>I</kbd> / <kbd>Alt I</kbd> | Insert / delete keyframe |

#### Edit Mode (mesh)

| Keys | Does |
|---|---|
| <kbd>1</kbd> <kbd>2</kbd> <kbd>3</kbd> | Vertex, edge, face select |
| <kbd>E</kbd> | Extrude |
| <kbd>I</kbd> | Inset |
| <kbd>Ctrl B</kbd> | Bevel |
| <kbd>Ctrl R</kbd> | Loop cut |
| <kbd>K</kbd> | Knife |
| <kbd>M</kbd> | Merge |
| <kbd>P</kbd> | Separate |
| <kbd>V</kbd> | Rip |
| <kbd>F</kbd> / <kbd>J</kbd> | Fill / connect vertices |
| <kbd>L</kbd> / <kbd>Ctrl L</kbd> | Select linked (under the cursor / all) |
| <kbd>Alt</kbd> + tap | Loop select |
| <kbd>G</kbd> <kbd>G</kbd> | Edge or vertex slide |
| <kbd>Shift N</kbd> / <kbd>Alt S</kbd> | Recalculate normals / shrink-fatten |

#### Sculpt Mode

| Keys | Does |
|---|---|
| <kbd>F</kbd> / <kbd>Shift F</kbd> | Brush size / strength (radial control) |
| <kbd>[</kbd> / <kbd>]</kbd> | Brush smaller / larger |
| <kbd>V</kbd> <kbd>S</kbd> <kbd>P</kbd> <kbd>I</kbd> <kbd>G</kbd> <kbd>C</kbd> <kbd>K</kbd> <kbd>M</kbd> | Draw, Smooth, Pinch, Inflate, Grab, Clay Strips, Snake Hook, Mask brushes |
| <kbd>Ctrl</kbd> / <kbd>Shift</kbd> / <kbd>Alt</kbd> + stroke | Invert / smooth / mask |
| <kbd>A</kbd> / <kbd>Alt A</kbd> / <kbd>Alt W</kbd> | Mask, auto-masking and face set pies |
| <kbd>B</kbd> | Box mask |
| <kbd>Alt M</kbd> / <kbd>Ctrl I</kbd> | Clear / invert the mask |
| <kbd>H</kbd> / <kbd>Shift H</kbd> / <kbd>Alt H</kbd> | Face set visibility |
| <kbd>R</kbd> / <kbd>Ctrl R</kbd> | Voxel size / voxel remesh |
| <kbd>Alt 1</kbd> / <kbd>Alt 2</kbd> | Multiresolution level down / up |

#### Grease Pencil Draw Mode

| Keys | Does |
|---|---|
| <kbd>[</kbd> / <kbd>]</kbd> | Brush size |
| <kbd>Ctrl</kbd> / <kbd>Shift</kbd> + stroke | Erase / smooth |
| <kbd>X</kbd> / <kbd>Shift X</kbd> | Swap colors / sample a color |
| <kbd>U</kbd> / <kbd>Y</kbd> | Material / layer menus |
| <kbd>I</kbd> / <kbd>Shift I</kbd> / <kbd>Alt I</kbd> | Insert keyframe / blank frame / delete frame |
| <kbd>B</kbd> | Box erase |
| <kbd>Ctrl E</kbd> / <kbd>Shift Ctrl E</kbd> | Interpolate / interpolate sequence |

#### Pose Mode

| Keys | Does |
|---|---|
| <kbd>G</kbd> <kbd>R</kbd> <kbd>S</kbd> | Move, rotate, scale bones |
| <kbd>Alt G</kbd> <kbd>Alt R</kbd> <kbd>Alt S</kbd> | Clear location, rotation, scale |
| <kbd>Ctrl C</kbd> / <kbd>Ctrl V</kbd> / <kbd>Shift Ctrl V</kbd> | Copy / paste / paste flipped pose |
| <kbd>M</kbd> | Bone collections |

#### Node editors

| Keys | Does |
|---|---|
| <kbd>Shift A</kbd> | Add a node (a long press on empty canvas opens the Add sheet too) |
| <kbd>Ctrl G</kbd> / <kbd>Tab</kbd> / <kbd>Ctrl Alt G</kbd> | Make group / enter or leave / ungroup |
| <kbd>J</kbd> / <kbd>Ctrl J</kbd> | Make links / join in a frame |
| <kbd>M</kbd> | Mute |
| <kbd>H</kbd> / <kbd>Ctrl H</kbd> | Collapse / hide unused sockets |
| <kbd>Ctrl X</kbd> | Dissolve, keeping links |
| <kbd>Shift S</kbd> | Swap node |
| <kbd>Home</kbd> | View all |

#### Timeline, Dope Sheet and Graph Editor

| Keys | Does |
|---|---|
| <kbd>Space</kbd> | Play / stop |
| <kbd>←</kbd> / <kbd>→</kbd> | Previous / next frame |
| <kbd>Shift ←</kbd> / <kbd>Shift →</kbd> | First / last frame |
| <kbd>↑</kbd> / <kbd>↓</kbd> | Next / previous keyframe |
| <kbd>I</kbd> | Insert keyframe |
| <kbd>M</kbd> | Add a marker |
| <kbd>T</kbd> / <kbd>V</kbd> | Interpolation / handle type (Graph Editor) |
| <kbd>G</kbd> <kbd>S</kbd> <kbd>Ctrl C</kbd> <kbd>Ctrl V</kbd> | Move, scale, copy, paste keys |

## Mouse

<mark>**A mouse is Blender's mouse** (1.06), in the Touch and Desktop styles. Connect any mouse iPadOS supports, by Bluetooth or USB. Your fingers and the Apple Pencil keep their own gestures, and you can switch between them at any time.</mark>

### In the 3D view

| Mouse | What it does |
|---|---|
| Move | Blender's cursor and the brush circle follow; the gizmo's handle under the pointer lights up |
| **Left click** | <mark>Selects what is under the pointer; on empty space, deselects. With Shift, adds to the selection (1.06)</mark> |
| **Left drag** | <mark>Runs the active tool: Select Box draws its box, the Move gizmo's arrow moves along its axis, a brush sculpts or paints at full pressure. It no longer turns the view (1.06)</mark> |
| **Middle drag** | <mark>Orbits; with Shift pans; with Ctrl zooms (1.06)</mark> |
| **Right click** | <mark>The context menu of the mode: a native menu in Touch, Blender's own in Desktop (1.06)</mark> |
| **Wheel** | <mark>Zooms at the pointer (1.06). With Shift or Ctrl it does nothing here, as in Blender 5.3</mark> |

### While a tool runs

| Mouse | What it does |
|---|---|
| **Move, then left click** | <mark>Sets the value, then confirms, as in Blender: G, move, click; or F in Sculpt Mode for the brush size (1.06)</mark> |
| **Right click** | <mark>Cancels: a move goes back to where it started, a Bevel is undone. It also cancels what you are dragging with the left button, such as a gizmo's arrow or a box select (1.06)</mark> |
| **Wheel** | <mark>Changes the tool's count where it has one, such as Bevel's segments (1.06)</mark> |

### Over panels, lists and the other editors

| Mouse | What it does |
|---|---|
| Move | <mark>Buttons and tabs highlight in their own shape, a button standing alone lifts a little, fields and headers get a soft tint, and a text field shows the text cursor (1.06).</mark> <mark>The Outliner's row under the pointer is highlighted (1.06)</mark><br><mark>Rest the pointer on an icon or a setting for half a second and its tooltip shows; a click, a scroll or a key takes it away (1.06)</mark> |
| Left click, left drag | The control under the pointer takes it |
| **Right click** | On a setting, its menu (Reset to Default Value, Insert Keyframe, Copy Data Path...). <mark>On a tool in the tool column, nothing; it no longer picks the tool (1.06)</mark> |
| **Wheel** over Properties, the N Panel, a list or the tool column | Scrolls it |
| **Wheel** over a node editor | <mark>Zooms (1.06)</mark> |
| **Wheel** over the Timeline, Dope Sheet and Graph Editor | <mark>Zooms; with Shift it scrolls up and down, with Ctrl sideways, as in Blender on a Mac (1.06)</mark> |
| **Middle drag** in the UV, Image, node, Timeline, Dope Sheet, Graph, NLA and Sequencer editors | <mark>Pans; with Ctrl zooms (1.06)</mark> |
| **Right click** in the same editors | <mark>The editor's menu, where Blender has one; while a move runs, cancels it (1.06)</mark> |
| Left drag between two open panes | <mark>Makes one taller and the other shorter; a double click brings back the default heights (1.06)</mark> |
| Left drag on the panes' edge, on the right | <mark>Makes the column wider or narrower; a double click brings back the default width (1.06)</mark> |

- <mark>**No middle button?** Turn on **Emulate 3 Button Mouse** in Preferences > Input > Mouse: Option and a left drag then orbit. As in Blender, Option-click no longer selects loops while it is on (1.06).</mark>
- A mouse's side buttons do nothing.
- While you hold the button to sculpt, the brush circle is hidden, as in Blender.

## Trackpad

<mark>**A trackpad works as in Blender on a Mac** (1.06), in the Touch and Desktop styles.</mark> <mark>We have not tried it with a real trackpad yet: please tell us how it feels.</mark>

| Trackpad | In the 3D view | In the 2D editors |
|---|---|---|
| **Two-finger scroll** | <mark>Orbits (1.06)</mark> | <mark>Pans (1.06)</mark> |
| **Shift** + scroll | <mark>Pans (1.06)</mark> | |
| **Ctrl** + scroll | <mark>Zooms (1.06)</mark> | <mark>Zooms (1.06)</mark> |
| **Pinch** | <mark>Zooms; at the pointer when Zoom to Mouse Position is on (1.06)</mark> | <mark>Zooms (1.06)</mark> |
| **Turn two fingers** | <mark>Orbits sideways (1.06)</mark> | |
| **Click, click and drag** | As a mouse's left button | Same |
| **Secondary click** (as set in iPadOS) | <mark>As a mouse's right button (1.06)</mark> | <mark>Same (1.06)</mark> |

- Over native panels, lists and menus a scroll scrolls them.
- <mark>**Natural Scrolling off?** iPadOS doesn't tell an app. Set Preferences > Input > Touchpad > **Scroll Direction** to **Traditional**, so that the orbit follows your fingers. Pans follow iPadOS's setting by themselves (1.06).</mark>
- A scroll stops when your fingers lift: there is no momentum. A two-finger double tap does nothing.

## The middle and right buttons without a mouse

| You want | Do this |
|---|---|
| **Right click** (context menu) | Hold a finger still for about half a second. With the Pencil, hover over a menu row and squeeze. In Desktop, double tap the Pencil's side |
| **Right click** with the Apple Pencil Pro | Hold Ctrl (keyboard, puck or controller) and squeeze: Blender's right button where the tip hovers, in every style (1.05) |
| **Middle click or middle-drag** with the Apple Pencil Pro | Hold Shift and squeeze; keep squeezing and move the hovering tip for a middle drag (orbit, pan). A quick squeeze is a middle click (1.05) |
| **Cancel a tool** | <kbd>Esc</kbd>, the bar's Cancel, or a two-finger tap |
| **Confirm a tool** | <kbd>Return</kbd>, the bar's Confirm, a squeeze, or L3 / a tap on the puck's stick |
