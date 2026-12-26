# What's different from Blender

-=S=- is Blender 5.3 running natively on the iPad. Under the surface it is Blender: the same
tools, the same data and the same `.blend` files. What changes is how you reach it: a **Touch**
interface built from native iPadOS controls, made for fingers and the Apple Pencil, plus the work
needed to run well on an iPad's Metal GPU.

This page lists what -=S=- changes compared with desktop Blender 5.3, what works differently or
isn't available yet, and what is planned. Items marked *(new in beta 1.06)* arrived with beta
1.06, the current release, in the
[latest release](https://github.com/arshlevon/-S-/releases/latest) (TestFlight is down for now:
sideload it or build from source); *(new in beta 1.05)*, *(new in beta 1.04)*,
*(new in beta 1.02)* and *(new in beta 1.01)* mark earlier releases. For every change, release by
release, see
[the -=S=- guide](guide/01-whats-different.md).

## Running on the iPad

- **Native on iPadOS, Metal only.** Blender's drawing, viewport, sculpting and Cycles renders all
  run on the iPad's GPU through Metal. Blender's OpenGL and Vulkan backends are not part of the app.
- **Your `.blend` files move freely.** The file format and data are Blender's own, so a file
  saved on the iPad opens in Blender on a computer and the other way round.
- **The iPad's Files app.** Open, Save and the welcome screen use native iPadOS sheets and can
  reach files anywhere the Files app can. Recent files survive an app update. A `.blend` opened
  from another app is edited and saved back in place. *(new in beta 1.01)* The Desktop style uses
  the same file picker. *(new in beta 1.05)*
- **Photos.** Where Blender asks for an image or a movie, it can come from Photos; HEIC pictures
  arrive readable and upright. Render > Save to Photos saves the last render there. A file that is
  still downloading, a large file opening, a long import or export and an EEVEE or Workbench
  render show a wait card instead of freezing the app. *(new in beta 1.05)*
  The Photos and Files choices open their pickers again;
  in 1.05 they could do nothing. *(new in beta 1.06)*
- **Add-ons and extensions.** Blender's add-ons and extensions install and run: from
  extensions.blender.org in Preferences > Get Extensions, or from a `.zip` or `.py` with
  Preferences > Add-ons > Install from Disk. numpy is included. An add-on's panels are reached
  from the **Add-ons** list, a **+** in the toolbar on the right with one row for each add-on
  *(new in beta 1.06)*, and from an Add-ons section at the end of a Properties tab. See
  **[Add-ons and extensions](ADDONS.md)**. *(new in beta 1.02)* The panels, popovers and popups
  of an add-on that -=S=- can read whole show as native controls, and a `.zip` or `.py` opened
  with -=S=- from the Files app, or dropped on it, installs after a question.
- **A mouse.** A connected mouse is Blender's mouse in both interface styles: the left button
  selects and runs the active tool, in the 3D view the middle button orbits (Shift pans, Ctrl zooms), the right
  button opens the context menu or cancels a running tool, and the wheel zooms or changes the
  running tool's value. Fingers and the Apple Pencil keep their gestures.
  *(new in beta 1.06)*
- **A trackpad.** It works as in Blender on a Mac, in both interface styles. In the 3D view a two-finger
  scroll orbits (Shift pans, Ctrl zooms), a pinch zooms and turning two fingers orbits sideways. In the
  2D editors a scroll pans, with Ctrl zooms, and a pinch zooms. *(new in beta 1.06)*
  We have not tried it with a real trackpad yet.
- **A hardware keyboard.** A connected keyboard's keys reach Blender in both interface styles:
  its shortcuts work in every editor, the number pad and key repeat included, and Command works
  as on a Mac. In Touch a shortcut opens the native control a tap would open (Shift-A the native
  Add menu, for example). A text field, a menu or a sheet keeps the keys while it is open. A tap or a click
  elsewhere (the view, a tool, an Outliner row, a tab) ends typing and keeps the text, and the shortcuts work
  again. *(a tap elsewhere: new in beta 1.06)*
- **Shortcuts as in desktop Blender.** A tool you start with a key (G, R, S, E,
  Ctrl B...) begins at once and follows the pointer with no button held. A click confirms, a right click or
  Esc cancels, and no bar shows. A tool you start with a finger keeps its bar.
  Two things are different: at the edge of the screen a move stops, because iPadOS holds the pointer there,
  while on a computer Blender brings it in again on the other side; and in Touch mode, a finger resting on
  the 3D view gets in a shortcut's way. The tool can wait until you lift it, the object can jump when you next move the mouse,
  or the finger's context menu opens and keeps the tool from starting. Lift the finger before you press the key. *(new in beta 1.06)*
- **Menus at the pointer.** A menu opened by a key or the mouse is native and stands at the
  pointer, with the row you used last under it. The arrows and Return pick, Right and Left go into a submenu and back, a
  letter runs its row, and typing in Shift A searches. Opened by a key, a menu underlines the letters. X on an object asks at the
  pointer with Delete under it, and F3 opens there. By finger or Pencil, menus open as before.
  Two things are different: the question after X stays when the pointer moves away (Blender closes it), and
  renaming (F2) and an operator's settings open in the middle of the screen. *(new in beta 1.06)*
- **A key goes to the editor under the pointer,** over the Outliner and Properties too. Over the
  N Panel and the Add-ons pane only a sidebar's own keys work, such as N, which closes it. Over the top row and the tool
  column a key still goes to the 3D view; on a computer it mostly does nothing there. *(new in beta 1.06)*
- **Show Input, for tutorial videos.** Preferences > Input > Show Input draws your touches,
  the Apple Pencil, the mouse with its buttons and wheel, and the shortcuts you press on the screen.
  **Input Sounds** adds a soft, quiet sound to taps and clicks. Both are off at first. What you type in a text
  field never shows, and touches in windows that iPadOS draws itself can't be shown.
  [How it works](guide/06-show-input.md). *(new in beta 1.06)*
- **Layouts stay intact.** Touch shows a workspace its own way (see below), but your file's own
  layout is kept: open it in the Desktop style, or on a computer, and it is as you left it.
- **Cycles warms up in the background.** The first Cycles render after an install needs its Metal
  kernels compiled; -=S=- starts that quietly shortly after launch. After an update they compile
  once more. A render started in that time waits for them. On an iPad Pro with M5
  the first render was ready within about 40 seconds of the first launch; older iPads will probably take
  longer, we have not measured them. Leaving the app open first helps.
- **Denoising and volumes in Cycles.** OpenImageDenoise runs on the iPad's GPU: for Cycles' final
  render and its viewport, and for the compositor's Denoise node. A volume in Cycles scatters light
  as on a computer; before, it rendered black. *(new in beta 1.06)*

## Three interface styles

The first launch starts in Touch; switch styles in Preferences > Interface. **Startup Interface**
in the same section sets the style -=S=- starts in, Touch or Desktop, and the choice is kept
across launches and updates. *(Startup Interface: new in beta 1.04)*

- **Touch** (the default): Blender's engine and editors with native iPadOS controls in Liquid Glass.
- **Desktop**: Blender's own interface, drawn as on a computer, for when you want the familiar
  layout. It has a ≡ Menus button for File, Edit, Render, Window and Help. *(new in beta 1.01)*
  A crash when switching to Desktop right after launch, in a file that was never saved, is likely
  fixed. *(new in beta 1.04)*
- **A sculpting style (beta)**: a pared-down interface just for sculpting: every file opens in the Sculpting workspace,
  with three glass panels at the right: **Objects** (thumbnails, folders, drag a row to reorder,
  file or join objects), **Divide** (multiresolution levels) and **Brush**.

## The Touch interface

### Fingers and the Pencil

- **Touch mode and Pencil mode.** -=S=- starts in Touch mode, where fingers select, move and
  model in Object and Edit Mode, and two fingers pan and zoom. The hand / Pencil button in the top
  row switches between the two; press it with the Apple Pencil to turn Pencil mode on.
  *(new in beta 1.04)*
- **The Pencil switches to Pencil mode.** In Touch mode, the Apple Pencil's first touch in the
  view, or on any editor's canvas, switches to Pencil mode, that stroke included. What your hand began in the half second
  before is taken back, and until the Pencil lifts, a finger or a resting hand draws, turns, opens and undoes nothing. The
  Pencil on a button, a panel or a menu switches nothing. The mode button brings you back, and Switch to Pencil Mode When Apple Pencil Draws,
  beside Work With in Preferences > Input > Touch, turns this off.
  A hand that lands between two strokes and slides can still turn the view, and a two-finger tap just before the Pencil
  still undoes. A menu the hand had already opened stays open. *(new in beta 1.06)*
- **A log of the touches that counted for nothing.** For each one, `hand_touches.txt` in
  Files > On My iPad > -=S=- gets a line: the date and time, the reason, the size of the contact, when it landed beside the
  Pencil and how long it lasted. No names and nothing of your work. The file stays on your iPad: -=S=- sends it nowhere, and only you can
  send it to us. It is kept to about 200 KB: past that, the older half goes. You can delete it at any time. *(new in beta 1.06)*
- **Three fingers turn the view** in Touch mode: drag them over the 3D view. In a camera's view they
  do nothing, unless Lock Camera to View is on; then they turn the camera. Three-Finger Orbit in
  Preferences > Input > Touch turns this off. *(new in beta 1.06)*
  With Lock Camera to View on, a two-finger pan and a pinch move the camera too.
- **In Pencil mode, fingers navigate and the Pencil works.** One finger orbits, two fingers pan
  and pinch to zoom. The Pencil selects, draws, sculpts and runs the active tool. The same rule
  holds in every editor: a finger drag on empty space pans, while a finger drag on an item (a
  node, a keyframe, a strip, a handle) moves it.
- **Navigation stays under your fingers.** A two-finger pan or pinch keeps the view under your
  fingers. A finger can press the navigation gizmo's buttons. In 2D files only the navigation
  gizmo turns the view. *(new in beta 1.04)* A pinch also zooms while another finger already rests on
  the screen. *(new in beta 1.06)*
- **No round zoom and pan buttons in the 2D editors.** Blender's two buttons at the top right of
  the UV Editor, the Image Editor and the Movie Clip Editor don't show in Touch. Fingers, the wheel, the
  trackpad and the keys navigate. So there is no Navigate switch in these editors or in the Sequencer's
  Preview. In the UV and Image Editors the Gizmos button is a switch; the Movie Clip Editor has none. *(new in beta 1.06)*
- **Taps for common actions.** A finger tap selects. A two-finger tap is Undo, a three-finger tap
  is Redo. A double tap on an editor's empty canvas frames everything. A long press opens
  Blender's context menu.
- **Trackball orbit.** With Preferences > Navigation > Orbit Method at Trackball, a finger's
  orbit, a controller's stick and the on-screen stick turn the view as Blender's trackball does.
  *(new in beta 1.05)*
- **A drag starts under the tip.** A move begun by dragging a handle starts where the finger or
  the Pencil came down, so the handle stays under it. *(new in beta 1.05)*
- **Pencil squeeze and double tap.** With a selection tool active, a squeeze opens the pie menu;
  a double tap brings back the previous tool. While a modeling or transform tool is in use (Knife,
  Loop Cut, Bevel, a move...), a squeeze confirms it and returns to your last selection tool (in the Knife, the first squeeze
  ends the cut line and the next one makes the cut).
  *(confirming: new in beta 1.01)* Both follow your Apple Pencil setting in iPadOS. On the Apple
  Pencil Pro, hold Shift (on the puck, a controller or a keyboard) and squeeze for Blender's
  middle button (move the hovering tip to orbit or pan), or Ctrl and squeeze for its right
  button, in every interface style. *(Shift and Ctrl with a squeeze: new in beta 1.05)*
- **Context menus on menu rows.** Hover the Pencil over a menu item and squeeze, or rest a finger
  on it for a moment, to get Blender's right-click options such as Add to Quick Favorites.
  *(new in beta 1.01)*
- **Pies remember.** Each pie menu reopens on the page you last used in it, however you open it.
  *(new in beta 1.01)* Swipe right on a pie's center for the next palette, or left for the one
  before; one swipe is one step. *(new in beta 1.06)* With a finger, tap an entry that has a small
  chevron to open the others behind it, then tap the one you want, or slide to it in one touch.
  *(new in beta 1.06)*
- **The Apple Pencil's battery.** The hand / Pencil button shows the Pencil's charge: green, then
  yellow from 50%, red below 25%, and only an outline at 10% and under. A short tip warns you once
  at 10% and once at 5%. A Pencil that doesn't report its level shows the plain button.
  *(new in beta 1.06)*
- **Extrude by dragging.** With an Extrude tool active and Tweak chosen as the select tool, a drag
  on a face selects it and extrudes it in one move. *(new in beta 1.01)*
- **A resting hand is ignored while you draw.** The Pencil has its own touch handling: a palm on
  the screen no longer blocks a stroke, joins it or leaves marks of its own. Fingers can paint
  until a Pencil is used; after that they navigate, and a finger held on the canvas opens the
  context menu.

### Controls

- **Nothing Blender-drawn in Touch.** Blender's own windows, tooltips and sidebars no longer show
  in the Touch style. Preferences open as Touch's own sheet, and a render shows in the main editor
  with a native header and Back. What Touch can't show natively yet is left out of Touch (see
  below) and is still in the Desktop style. *(new in beta 1.05)*
- **More of Blender's dialogs are native.** "Save changes before closing?" is an alert whose buttons say
  what they save, or a sheet with a switch each when both images and asset catalogs are unsaved.
  Batch Rename, Replace Action, Remap Users, New Project, Set Stereo 3D and Insert Unicode are native
  sheets. *(new in beta 1.06)*
- **Settings sheets in place of small popups.** In Blender, Select Pattern, Set Attribute, Set Curve
  Radius and others open a popup that shows the result as you change a value and closes when the pointer
  leaves it. In Touch they open a settings sheet and run once, on OK. Adjust Last Operation gives you
  the live result after; F9 opens it too. *(new in beta 1.06)*
- **A settings sheet's rows follow your settings.** Edit Property shows the fields of the Type you
  pick, and New Image drops Color when the type is a grid. *(new in beta 1.06)*
- **Native rename.** Rename (F2), a marker's name and a node's label open the iPad's rename
  sheet. *(new in beta 1.05)*
- **Native panels, menus and headers.** Properties, the Outliner, modifiers, menus, popovers,
  search, the color picker and the number pad are native iPadOS controls. Settings use Apple's
  layouts (for example, a switch's name on the left and the switch on the right). Text fields in
  headers are full touch size. *(text fields: new in beta 1.04)*
- **Pull-down menus open with a tap.** A tap on a pull-down opens its menu, and your pick stays.
  Pull-downs that showed nothing before now work, such as Grease Pencil's Stroke Placement and
  the operation of a Math or Vector Math node. *(new in beta 1.04)*
- **A bar for every running tool.** While Move, Bevel, Loop Cut and the rest are running, a bar
  shows the tool's options with **Confirm** and **Cancel** always on it. A tap in the view never
  ends a tool by accident; you can also type exact values on the number pad.
- **While a tool runs, other commands do nothing.** Undo cancels the tool. Redo, Delete in the Outliner, Menu Search,
  another workspace, and a new or another file do nothing until you confirm or cancel it. The view, the panes and the
  tool's bar work as always. The same goes for Adjust Last Operation, Repeat Last, Repeat History, picking another shape key, tapping an Outliner row, and putting an editor full screen or changing its type.
  While an eyedropper waits for its pick, you can still change the workspace and tap Outliner rows. *(new in beta 1.06)*
- **Modifier cards.** Every mesh modifier can be added, set, applied and removed by touch.
  Delete sits at the end of a card's Options menu, and Undo brings it back.
- **The tool column folds away.** The toolbar folds into one Tools button (it starts folded) and
  unfolds when you tap it; the tool in use is lit in blue. Undo and Redo sit below it and move out
  of a drawer's way. *(new in beta 1.01)* While you scroll the column a soft glow follows your
  finger; there is no scroll bar.
- **Undo and Redo start hidden.** The two arrows are hidden at first; an **Undo and Redo** switch
  under Puck in the Gizmos popover turns them on, and the choice is saved. A two-finger tap
  undoes and a three-finger tap redoes either way. *(hidden at first: new in beta 1.04)*
- **One look for what is lit.** The Tools button, the tool in use, a chosen tab, segment or list
  row, and the Radius and Strength bars are lit with the same quiet blue glass, with their icon
  or text in yellow. The 2D Animation workspace keeps the dark glass over its light canvas. A
  submenu's arrow points to the side the submenu opens on.
- **Header buttons: tap to toggle, hold for options.** Snap, Proportional Editing, Gizmos and
  Overlays turn on and off with a tap and show their options when held. Transform Orientation
  and Pivot Point show a list with Blender's names and icons. *(new in beta 1.01)*
- **Selectability & Visibility.** The 3D view's visibility popover has one row for each object
  type: its icon and name, a pointer for whether it can be selected and an eye for whether it
  shows.
- **Native Preferences.** Preferences open as a native sheet, and every section is native
  *(new in beta 1.01)*, Asset Libraries, Add-ons and Get Extensions included *(new in beta 1.02)*.
- **A clean start.** New files open without the navigation gizmo, the view's text, the 3D cursor
  or object origins; turn each on in Gizmos and Viewport Overlays. *(new in beta 1.01)*
- **Messages never block you.** Blender's reports and errors show in a capsule that fades by
  itself; a message never takes a touch meant for your work. *(new in beta 1.01)* A long report
  wraps onto more lines. *(new in beta 1.04)*
- **Accessibility.** Native controls carry VoiceOver names, and Reduce Motion and Reduce
  Transparency are respected.

### The puck

- **Modifier keys under your thumb.** The puck is a small floating control that holds Shift,
  Ctrl and Alt for touch, plus the Quick Menu key: tap it for Quick Favorites, hold it for the
  mode pie.
- **Laid out like a controller's D-pad:** Shift on top, Ctrl right, Alt bottom, Quick Menu left,
  with an on-screen analog stick and L1/L2 buttons above the expanded puck that work like a game
  controller's. Its controls light up as a connected controller is pressed. *(new in beta 1.01)*
- **An axis puck while you transform.** While a move, rotate or scale runs, the on-screen stick
  turns into an axis puck: up for Z, right for Y, down for X, like Blender's X, Y and Z keys. Its
  left button frames the selection, with room around it, without moving it, and the transform
  carries on from where your finger is. A tap on its center confirms. *(new in beta 1.04)*
- **Starts small.** The puck is a small dot; tap it to open it, and drag it anywhere.
  *(new in beta 1.01)*
- **Two puck styles.** **Puck Style**, under the Puck switch in the Gizmos
  popover, offers **Controller** (the puck with the stick, L1 and L2 over it; the default) and
  **Slim** (only Shift, Ctrl, Alt and the Quick Menu). *(new in beta 1.06)*
- **Shown at first.** The puck shows by default as a small dot at the lower left; tap it to open
  it. A Puck switch in the Gizmos popover hides or shows it, and the choice is saved. A hardware
  keyboard no longer hides it, and the dot keeps clear of the tool column and the other controls.
  *(new in beta 1.05; in beta 1.04 it started hidden)* It stays where you put it when you change
  workspaces, UV Editing included. *(new in beta 1.06)*

### Workspaces and editors

- **One main editor, a drawer and a toolbar.** Each workspace opens with Blender's editors in
  Blender's places: the main editor fills the screen, a second editor sits in a drawer beside or
  below it (up to two thirds of the screen, with a fill-the-screen button), and the toolbar on the
  right opens the rest.
- **The toolbar on the right.** Its icons are, from the top, **Outliner**, **Properties**,
  **N Panel** (N), **Add-ons** (+) and **Drawer**; in Sculpt Mode, Symmetry and
  Subdivision come first. Each one but the Drawer
  opens a pane in the same column, and panes stack in the toolbar's order. When there is no room for
  one more, the pane you opened longest ago closes. *(new in beta 1.06)*
- **The column's width is yours.** Drag the column's edge toward the view or away from it; a double
  tap on the edge brings back the default width. *(new in beta 1.06)*
  Drag between two open panes to give
  one more height and the other less; a double tap brings back the default heights. *(new in beta 1.06)*
  You can start either drag a little to the side of the edge. The handles draw nothing until you use
  them; a soft light shows while you hold one or point at it. *(new in beta 1.06)*
- **The Drawer always opens,** also in a workspace that has nothing for it: it then shows the editor
  you last had in it, or the Timeline. Tap the name of the editor that shows to pick another, from
  Blender's groups (General, Animation, Scripting, Data), or to change its mode, where it has modes.
  This replaces the Editors list. *(new in beta 1.06)*
- **Tabs in the drawer.** The **+** beside the name adds a tab with another editor, three at most. Tap a
  tab to show it; **Close Tab** is in the menu of the tab that shows. Each tab keeps its editor as you
  left it, and the tabs are saved with the file. No workspace starts with the same editor and mode in
  two tabs. *(new in beta 1.06)*
- **A bar that doesn't fit the drawer scrolls** sideways. There a swipe that starts on a number (the frame,
  Start or End) scrolls the bar; rest your finger on the number for a moment, then drag, to change it.
  *(new in beta 1.06)*
- **The drawer over the panes.** Dragged up, the drawer covers the panes on the right
  smoothly. *(new in beta 1.06)*
- **No scroll bars.** Panes, lists and menus of -=S=-'s own show no scroll bar. A soft blue light at an edge shows that
  there is more beyond it, stronger the more there is. *(new in beta 1.06)*
- **No free splitting.** Touch doesn't split areas freely. A file saved with splits opens with
  its largest area as the main editor.
- **Editors by touch.** The Image and UV editors, Timeline, Dope Sheet, Graph Editor, NLA, node
  editors, Sequencer and Movie Clip editor take touch input; their content is Blender's own
  drawing inside the native frame. Markers can be worked by touch in the frame strip.
- **Animation channels.** The Dope Sheet, Graph Editor and NLA have a native search field for
  channels, with Invert. A long press on a channel or a Grease Pencil layer selects it and opens
  its menu.
- **Native headers in the drawer.** The Asset Browser and Spreadsheet have native headers there, as
  the other editors do. The Dope Sheet, Spreadsheet and Text Editor keep their controls in native
  bars. *(native bars: new in beta 1.04)*
- **The File Browser is the iPad's own.** In the drawer it is iPadOS's browser, with Recents, iCloud
  Drive, On My iPad and your other places. A `.blend` you choose opens, after asking about unsaved
  changes; a model shows its import options first; a picture or a movie goes to the main editor, as a
  drop there would; an add-on asks, then installs. Blender's own File Browser is still in the
  Desktop style. *(new in beta 1.06)*
- **The N Panel** is Blender's sidebar, as a native pane: the **N** in the toolbar and the N key open
  and close it. In the 3D view it has Blender's tabs, and with another main editor it has that
  editor's sidebar. Location, Rotation and Scale are grouped fields, as in Properties.
  *(new in beta 1.06)*
- **The Asset Browser by catalog.** It is one of the drawer's editors. Its list of catalogs always shows,
  with the library on top (All Libraries, Current File, Essentials or one of yours): pick a catalog,
  and only its assets show. The **Catalogs** button in the drawer's bar hides the list and brings it back;
  in a narrow drawer it opens the list over the assets. The Display Settings follow the display mode at once. *(new in beta 1.06)*
  Every catalog has its own color, also the ones inside another: one gradient down the list, from warm to cool. A dot shows it in the list, and each asset's tile has the color of its catalog. A selected asset has a white outline. Catalog Colors in the View menu turns this off; it is on at first. *(new in beta 1.06)*
  One finger's drag scrolls the assets from anywhere; hold an asset, then drag, to drop it in the 3D view. *(new in beta 1.06)*
  An asset darkens while a finger or the Pencil presses it. A Pencil that lands without hovering first, and rests,
  darkens nothing until it moves or lifts.
  An asset without a preview shows its
  type's icon. *(new in beta 1.06)*
- **Native sidebars.** The Dope Sheet's, Graph Editor's, Drivers', NLA's and the node editors'
  sidebars open natively from the drawer bar; full screen, they open from the N Panel. The
  Sequencer's tools are native columns, the Spreadsheet's data sets and the Asset Browser's
  catalogs native lists. *(new in beta 1.05; from the N Panel: new in beta 1.06)*
- **Headers fold, then scroll.** A header that doesn't fit folds its groups to their icons, then
  scrolls; its buttons never overlap. *(new in beta 1.05)*
- **Geometry Nodes.** An Add sheet, a node tool strip, and values set on a node by touch. A tap on
  a control inside a node opens just that control: a pull-down its menu, a number the number pad,
  a checkbox flips. *(tap on a control: new in beta 1.05)*
- **A Comment node's text.** A double tap on the node, or F2 on a keyboard, opens a box of
  several lines in the node's own settings. With a hardware keyboard, Return finishes, Shift Return makes a new line and Esc brings the
  old text back; the on-screen keyboard's Return makes a new line. A tap elsewhere keeps what you typed. *(new in beta 1.06)*
- **The Outliner's display modes.** Touch has View Layer and Blender File. A file saved with its Outliner in
  another mode (Scenes, Video Sequencer, Data API, Library Overrides, Unused Data) shows View Layer; if you save
  it in Touch, it keeps View Layer on a computer too. *(new in beta 1.06)*
- **Menu Search** is in the Edit menu.

### Game controllers

- **Any controller iPadOS supports.** Switch 2 Joy-Con (through -=S=-'s own driver), and Xbox,
  PlayStation (DualShock 4, DualSense), Switch Pro and MFi controllers. The left stick orbits
  around the selection. The D-pad gives Shift (up), Ctrl (right), Alt (down) and the Quick Menu
  (left: tap for Quick Favorites, hold for the pie). L1 and L2 pick vertex, edge or face in Edit
  Mode and set brush Size, Falloff and Strength in Sculpt Mode. L3 confirms a modeling tool, and
  the controller can drive the pie menu. *(controllers other than Joy-Con: new in beta 1.01, and
  not yet tested on every model)*
- **Either hand.** The right side mirrors the left: R1, R2, R3, the right stick and the four face
  buttons do the same jobs. *(new in beta 1.01)*
- **See what's pressed.** With the puck open, its on-screen controls light up as you press the
  controller's, which helps in tutorials. *(new in beta 1.01)*
- **Battery at a glance.** A controller icon in Touch's top bar names the connected controller and
  shows its battery when it reports one; Preferences > Navigation > Gamepad shows it too.
  *(new in beta 1.01)* A controller that connects while the app is idle wakes it.
  *(new in beta 1.05)*

## Sculpting and painting

- **Sculpting on the GPU.** Brushes and filters run on the iPad's GPU with Metal, with Blender's
  results kept as the reference. That includes the dense-mesh tools: Pose, Sharpen, Enhance
  Details, Draw Face Sets, Vector Displacement, Smooth Mask, the mesh filters, Expand and the
  voxel remesher. *(dense-mesh tools: new in beta 1.01)*
- **Multiresolution included.** Multires sculpting works on the GPU.
- **A fast sculpt view.** In Sculpt Mode the viewport draws with a fast clay matcap built for
  speed; your lighting comes back when you leave the mode. While the view moves, dense meshes are
  drawn more coarsely and return to full detail when you stop. Wireframes on dense meshes are
  drawn by the fast view too. *(wireframes: new in beta 1.01)*
- **A background for Sculpt Mode.** Sculpt Mode shows a background of its own, a dark
  gradient that is lighter in the middle. In Preferences > Viewport > Sculpt Mode Background you can turn it off (Own Background),
  choose Single Color, Linear or Radial, and set the colors. The other modes keep Blender's, and a view whose Background is set to World or Viewport keeps
  that. *(new in beta 1.06)*
- **Sculpt controls.** Radius, Strength and Hardness are native fields in the header. Symmetry
  (lit while a mirror is on) and Subdivision sit at the top of the right column. Subdivision
  opens Multiresolution: level, Subdivide, Rebuild Subdivisions, Delete Higher and Delete Lower.
  *(new in beta 1.01)* A tap on Symmetry switches the mirror on or off, and a hold opens the full
  symmetry options. *(tap and hold: new in beta 1.04)*
- **Native brush picker** with catalogs and search.
- **Grease Pencil keeps up.** Drawing no longer falls behind the Pencil as a canvas fills with
  strokes. Material Preview and Rendered draw much faster while a file shows only strokes on a
  plain world: about 4 times faster on a canvas of 3,000 strokes. Draw Mode has its pie menu.
  *(Material Preview, Rendered and the pie: new in beta 1.04)*
- **The color wheel follows your finger.** A drag that begins on a color wheel or its value
  bar changes the color, with a finger or the Pencil, and no longer scrolls the panel; a drag
  that begins beside them still scrolls.
- **Its own logo.** The app's icon, the splash and the app menu show the S mark, a hand-drawn S in a red seal;
  in small places the S stands without its frame. *(this logo: new in beta 1.06)*
- **Annotate Line draws in Curves Sculpt.** In Blender 5.3 the curves brush takes
  that drag and combs the hair instead. *(new in beta 1.06)*

## Files, sound and exchange

- **USD import and export** on Pixar's OpenUSD, checked kind by kind: meshes, materials,
  cameras, lights, curves, armatures and animation, instances and more. *(new in beta 1.01)*
- **USD from other apps.** Open a `.usd` or `.usdz` from the Files app, or drag one in from
  another app, and it is imported. **Share as USDZ** in the Export menu sends your scene to other
  apps, such as AR Quick Look. *(new in beta 1.01)*
- **Import in one step.** Import opens the file picker at once and picks the importer from the
  file you choose. *(new in beta 1.04)* Import options appear in a native sheet
  *(new in beta 1.01)*, also for a file opened with -=S=- from the Files app, chosen in the drawer's
  File Browser or dropped on the app. *(new in beta 1.06)*
- **Sound.** Audio plays with the timeline, scrubs, and follows a strip's volume, pan and mute;
  Render Audio, speakers and waveforms work. Opening -=S=- does not stop your music. Playback pauses for a
  call or Siri and when headphones disconnect, and stops when you leave the app.
  *(new in beta 1.01)* Preferences > System > Sound offers CoreAudio and None and shows the iPad's
  output. *(new in beta 1.05)*

## Works differently or not available yet

- **Trackpads.** A scroll stops when your fingers lift (no momentum), and a two-finger double tap does
  nothing. iPadOS doesn't tell an app whether Natural Scrolling is on: if yours is off, set
  Preferences > Input > Touchpad > Scroll Direction to Traditional.
- **The mouse over the 2D editors.** The wheel zooms a node editor, the Timeline, the Dope Sheet and
  the Graph Editor; with Shift it scrolls up and down, with Ctrl sideways, as in Blender on a Mac.
  In the UV, Image, node, Timeline, Dope
  Sheet, Graph, NLA and Sequencer editors the middle button pans, with Ctrl zooms, and the right
  button opens the editor's menu or cancels a move, also one you are dragging with the left button.
  A mouse's side buttons do nothing.
- **Left out of Touch, still in the Desktop style.** What Touch can't show natively yet: some
  sidebar panels (the Dope Sheet's Sidebar row, the Movie Clip editor's Objects and 2D
  Stabilization, the Image Editor's Scopes, Node > Node, the Sequencer's Custom Properties), the
  Asset Browser's sidebar full screen, the Texture Node Editor's tools full screen, the Compositor's
  asset shelf in the drawer, the Asset Browser's Filter button, Asset Details and online banner,
  Project Settings (File > Project > New still makes and opens the project) and Set Stereo 3D's Time Sequential mode *(both left out since beta 1.06)*, Preferences
  and Project Settings as editors (a file's area of them is skipped; the file is unchanged), and
  Close Area, Split, Duplicate Area into New Window, New Window, New Main Window and Manage Unused
  Data. *(new in beta 1.05)*
- **Add-on panels -=S=- can't read whole** still show as Blender draws them in the 3D view and in
  Properties, when you ask for them. In the other editors they are left out of Touch.
- **Putting any editor full screen** goes through the drawer: show the editor there, then tap the
  drawer's fill-the-screen button. Workspaces change the main editor.
- **Add-ons with compiled code.** An add-on that brings compiled libraries for Windows, macOS or
  Linux, or that starts another program, cannot run: iPadOS only runs code that is part of the app.
- **The Keymap section of Preferences** is not in Touch's Preferences yet; Blender's own
  Preferences, in the Desktop style, have it.
  So a single shortcut can't be changed in Touch, and Assign Shortcut, Change Shortcut and Remove
  Shortcut don't show on a menu's rows there. To change a single shortcut, switch to the Desktop style and open Preferences > Keymap.
- **Text of several lines.** In Touch's one-line fields, such as a text strip's
  (Properties > Strip > Text) or a String node's, a text that has several lines shows dimmed and can't be edited, and a finger can't add a
  second line to a text of one. With a hardware keyboard you can edit a text strip: select it in the Sequencer's Preview, press Tab, type, press Return for a new line and Esc to finish.
  A Comment node's text has a box of several lines. *(new in beta 1.06)*
- **Presets in a settings sheet.** Convert to Mesh Plane has no row of presets in Touch. The Desktop style has it.
  *(new in beta 1.06)*
- **Landscape first.** Touch is laid out for landscape; portrait is not supported yet.
- **One window.** Blender's extra windows don't become separate iPadOS windows yet.
- **Not available on the iPad:** OSL shaders in Cycles (iPadOS doesn't allow the code generation
  they need; Cycles works without them), Hydra render delegates, VR (OpenXR), 3D mice, and
  complex text shaping for scripts that need it (right-to-left text, for example).
- **Meshes first.** Touch has been checked most thoroughly on meshes. Grease Pencil drawing had
  a first pass in beta 1.03; curves, armatures and the other object types haven't had theirs yet.
- **Rough edges.** This is a beta: some editors are only partly converted to touch, and it can
  crash. Save often.

## Roadmap

Planned or in progress, **not done yet**. No dates and no promises: plans change as testing shows
what matters.

### Touch interface
- **Native versions of what is left out of Touch,** and of the add-on panels that aren't read
  yet.
- **Playback and keying controls for the animation editors,** as a native bar.
- **A new home for Menu Search.**
- **Tool handles sized for a finger and the Pencil,** checked tool by tool.
- **Every non-mesh object type made easy by touch,** and Geometry Nodes made easier still.
- **The editors finished one at a time:** every control inside each editor, single header rows.
- **Keyboard hints** shown only while a hardware keyboard is attached.

### Input and windows
- **A native Keymap section** in Preferences, and changing single shortcuts in Touch.
- **Multiple windows:** each Blender window as its own iPadOS window.
- **Portrait orientation.**
- **3D mouse support** is under consideration.
- **More controllers checked on real hardware** (Xbox, PlayStation and others).

### Rendering
- **Renders that aren't lost** when you leave the app, and settings that suit the iPad in new files.
- **EEVEE tuned for the iPad's GPU.**

### Sculpting and viewport
- **Faster dense meshes:** the clipping region in the fast sculpt view, and more multiresolution
  brushes on the GPU.
- **A multiresolution system built for sculpting,** where every level follows what you sculpt on
  the others.

### Formats and text
- **Hydra** render delegates, later.
- **Complex text shaping** for every script.

---

-=S=- is an independent, unofficial port and is not made or supported by the Blender Foundation.
Please report -=S=- bugs on this repository's [issues page](https://github.com/arshlevon/-S-/issues).
