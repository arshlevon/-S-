# What to test in beta 1.06

Beta 1.06 (build 10, 2026-12-26). A mouse works as Blender's mouse, the toolbar on the
right and the drawer are new, three fingers turn the view, and Cycles denoises. Every test below is for a feature that is new since
beta 1.05, or one that testers reported broken. Each says what to do and what you should see.

## Before you start

- Use the Touch style (the default) unless the test says otherwise. Desktop is the fallback and keeps
  everything, including what Touch leaves out.
- Start each area from a new file (File > New > General) unless the test says otherwise.
- The tests are written for the 13-inch iPad in landscape.
- The mouse tests need a mouse with a wheel and a middle button.
- The trackpad test needs a trackpad, or a keyboard that has one.
- An Apple Pencil and a keyboard are needed only for their own tests.
- When you touch the view with the Apple Pencil, -=S=- goes to Pencil mode. For the finger tests, tap the mode button in the top row to go back to Touch mode.

## Please try these first

These pass our tests on a Mac, as far as a Mac can show them, but we have not confirmed them on a real iPad yet:

- **Mouse, trackpad and keyboard:** the wheel over the 2D editors (7), the Outliner's highlight (12), tooltips (13), the keyboard after
  typing (14), the trackpad (15), and tools, menus and keys that work as on a computer (18 to 21).
- **Touch and the Apple Pencil:** three fingers (56, 57), the warning at a low Pencil battery (65), the switch to Pencil mode and your resting hand
  (66, 67), the Slim puck (68) and Undo while a tool runs (70).
- **Files:** a catalog that opens in place (49), a pick from Photos and from Files (77), and a large file in the sideloaded app (92).

## How to report

For each test, note pass or fail. For a failure, note what you did, what you saw, the iPad model
and orientation, and a screenshot or screen recording. For a mouse, note its make and how it is
connected. Open a [GitHub issue](https://github.com/arshlevon/-S-/issues) or post it in the -=S=-
Discord (the link is in the app's Help menu and in the [README](../../README.md)).

## Tests by area

92 tests in 8 areas.

### Mouse, trackpad and keyboard

| # | Test | Steps | Expected |
| --- | --- | --- | --- |
| 1 | Left click and drag | In the 3D view, click an object, then empty space. With Select Box, drag on empty space. With Move, drag one of the gizmo's arrows. | The click selects, then deselects. The drag draws a selection box. The object moves along the arrow. The view never turns. |
| 2 | Middle button | Drag with the middle button in the 3D view; then with Shift, then with Ctrl. | The view orbits, pans, then zooms. A middle click without a drag does nothing. |
| 3 | Right click | Right click an object, then empty space, then a mesh in Edit Mode. | A native context menu opens each time, the one for that mode. |
| 4 | Right click cancels | Press G and move the cube, then right click. Do the same in a Bevel (Ctrl B). Then drag one of the Move gizmo's arrows with the left button and right click before you let go. | The cube jumps back to where it was. The bevel is gone. The drag is cancelled too. |
| 5 | The wheel in the 3D view | Turn the wheel over the 3D view. Start a Bevel and turn it again. | The view zooms at the pointer. In the Bevel, the wheel changes the number of segments. |
| 6 | The wheel over panels | Turn the wheel over Properties, the N Panel and the tool column. | Each scrolls, and the 3D view behind it does not move. |
| 7 | The wheel over the 2D editors | Turn the wheel over a node editor, the Timeline, the Dope Sheet and the Graph Editor. Then hold Shift, then Ctrl. | The plain wheel zooms. With Shift the editor scrolls up and down, with Ctrl sideways, as in Blender on a Mac. |
| 8 | Middle and right buttons in the 2D editors | In the UV, Image, node, Timeline, Dope Sheet, Graph, NLA and Sequencer editors, drag with the middle button, then with Ctrl. Then right click. In a node editor press G, then right click. In the Image Editor's Paint mode, right click the picture. | The editor pans, then zooms. The right click opens its menu (the Image Editor's View mode has none, as in Blender), cancels the move, and paints nothing. |
| 9 | Native controls | Click a button in the top row, a tool in the tool column and a checkbox in Properties. Right click a slider. | Each works on the first click. The right click opens the control's menu (Reset to Default Value, Insert Keyframe...). |
| 10 | Sculpting with a mouse | In Sculpt Mode, drag with the left button, turn the wheel, right click, then press F and move the mouse. | The drag sculpts at full pressure, the wheel zooms, the right click opens the brush's settings, and F sets the size until you click. |
| 11 | Mouse, then fingers and Pencil | Use the mouse, then a finger, then the Pencil. | Fingers and the Pencil work as before. |
| 12 | Rows under the pointer | Move the pointer over the Outliner's rows, the buttons in the top row, a number field and the puck, without clicking. | The row is highlighted, a button lights in its own shape, the field gets a soft tint and the puck lifts a little. The app stays open. |
| 13 | Tooltips | Rest the pointer on an icon in the toolbar, the eye of an Outliner row and a setting in Properties. Then use a finger and the Apple Pencil. | A tooltip shows after half a second and goes when you move on, click or press a key. A finger and the Pencil show none. |
| 14 | Keyboard after typing | With a keyboard, double tap a name in the Outliner, type a new one, then tap the 3D view and press G. Do the same after typing in the Outliner's search and on the number pad. Then type in the Outliner's search, tap a tool in the tool column and press X over the 3D view. | The name is kept, and G moves the object each time. X asks about deleting; no letter goes into the search. If shortcuts still stop, tell us what you did just before. |
| 15 | Trackpad | Over the 3D view, scroll with two fingers, then with Shift, then with Ctrl. Pinch. Turn two fingers. Do the scroll, Ctrl and the pinch over the UV Editor and the Timeline too, and scroll Properties. | The 3D view orbits, pans, zooms, zooms, then orbits sideways. The 2D editors pan and zoom. Properties scrolls. If the orbit goes against your fingers, tell us whether Natural Scrolling is on in iPadOS, and try Preferences > Input > Touchpad > Scroll Direction. |
| 16 | Esc closes popovers | With a keyboard, open Overlays and press Esc. Do the same with the Shading options. | Each closes, and nothing in the 3D view changes. |
| 17 | Swipe over a search field | With a keyboard, swipe with a finger from the Asset Browser's search field in the drawer, then press G over the 3D view. Then tap the field and type. | The swipe scrolls the bar if it is too long, and G moves the object. The tap puts the cursor in the field. |
| 18 | Shortcuts start at once | With a keyboard and a mouse, press G over the 3D view and move the mouse without a button. Click. Press R, then X, then type 45 and press Return. Press S, move, then right click. In Edit Mode try E, I, Ctrl R and Ctrl B. | Each tool starts at once and follows the pointer; no bar shows. The click and Return confirm. The right click cancels. It feels as in Blender on a computer; tell us where it doesn't. |
| 19 | Menus and pies from the keyboard | With a keyboard and a mouse, press Shift A over the 3D view, go into Mesh with the arrow keys and press Return. Press Shift A again and type a name. Press Ctrl A and then an underlined letter. Press X with an object selected and click without moving. Press F3 and type a name. Hold Z, move toward an entry and let go. Right click the view. | Each opens at the pointer and takes the keys at once, with no click first. A menu has a row lit, the one you used last under the pointer. The letter runs its row, and the click after X deletes. |
| 20 | Keys over the panes | Select an object. Rest the pointer over the Outliner and press A. Rest it over Properties and press X. Rest it over the N Panel and press G, then N. Then go back over the 3D view and press G. | The first A works on the Outliner's rows. X over Properties deletes nothing in the 3D view. Over the N Panel G does nothing and N closes the panel. Over the 3D view G moves the object. |
| 21 | A key, then a finger | In Touch mode, with a keyboard, press G, then put a finger on the view and drag. | The bar with Confirm and Cancel comes up, and the finger moves the object. |

### The toolbar on the right and its panes

| # | Test | Steps | Expected |
| --- | --- | --- | --- |
| 22 | The icons | Look at the toolbar on the right in Object Mode, then in Sculpt Mode. | From the top: Outliner, Properties, N, +, Drawer. The + is as bold as the N. In Sculpt Mode, Symmetry and Subdivision come first. |
| 23 | Panes stack | Open the Outliner, Properties, the N Panel and Add-ons, one after another. | They stack in one column in the toolbar's order. When there is no room for one more, the one you opened longest ago closes and its icon goes off. |
| 24 | Panes open at once | Tap N and + a few times, quickly. Then open and close the N Panel with its icon and with the N key. | The pane shows at once, with no fade, and ends as your last tap left it. It closes at once too. |
| 25 | The column's width | Drag the column's edge, on the side of the view, wider and narrower: with a finger, the Pencil and a mouse. Start the drag a little to either side of the edge too. Double tap the edge. Then hold an Outliner row right beside the edge. | Every pane follows the finger or the pointer, and its content fits at any width. The view keeps some room beside the tools. The double tap brings back the default width. The held row opens its menu. |
| 26 | The panes' heights | Open two panes and drag between them, up and down: with a finger, the Pencil and a mouse. Double tap there. Do the same with three panes. | One pane grows as the other shrinks, and each keeps some room. The double tap brings back the default heights. |
| 27 | The handles | Hold the column's edge, the gap between two panes and the drawer's edge. Then point at each with a mouse. | Nothing is drawn there at rest. A soft light shows while you hold or point, and fades when you leave. |
| 28 | No scroll bars | Scroll Properties, the Outliner, the assets, a long popover and Preferences. | No scroll bar shows. A soft blue light at an edge shows that there is more beyond it, and goes at the end. Tell us if you miss the bar, or if the light is too strong or too weak. |
| 29 | N Panel | Tap N, and press N on a keyboard. Open the Item, Tool and View tabs. Make another editor the main one and tap N again. | The icon and the key open and close the same pane. Location, Rotation and Scale are grouped fields. The other editor's own sidebar shows; the icon is dimmed when it has none. |
| 30 | Add-ons list | Turn on an add-on that has a sidebar tab. Tap +, then the add-on's row. | One row for each add-on; its panels open under it as native controls. With no such add-on, the list has a button to Preferences. |
| 31 | Workspaces keep the panes | With some panes open, switch workspace and come back. | The panes are still open. |
| 32 | Drag an Outliner row | Hold a row in the Outliner until its menu opens, then drag the row onto a collection. Hold another row and lift. | The menu closes as you begin to move, and the row lands in the collection. After the hold without a move the menu stays open. |
| 33 | Small buttons in lists | In Material Properties tap a little beside the small button at the end of a material slot. In Object Data Properties do the same with a shape key's buttons. Tap near the edge of the Outliner's search field. Then tap a slot's name, double tap it, and hold it. | Each button answers, never the one next to it, and the search field opens for typing. The tap on the name only picks the slot, the double tap renames it, and the hold opens its menu. |
| 34 | An Outliner from a computer | On a computer, save a file with its Outliner in Scenes or Data API. Open it on the iPad in Touch. | The Outliner shows the View Layer list, with nothing drawn by Blender. |

### The drawer and the File Browser

| # | Test | Steps | Expected |
| --- | --- | --- | --- |
| 35 | The Drawer always opens | Open the Modeling and Sculpting workspaces and tap the Drawer icon. Then tap it three times, quickly. | A drawer opens each time, with the editor you last had in one, or the Timeline. The quick taps end as the last one left it. |
| 36 | Pick the drawer's editor | Tap the name of the editor that shows in the drawer's bar and pick another. Then pick the Dope Sheet, tap its name and change its mode. | A menu of General, Animation, Scripting and Data opens, with the current editor checked. The one you pick shows, its whole name in the bar. The Dope Sheet's modes are at the top of its menu, and its tab takes the mode's name. |
| 37 | Tabs in the drawer | In the Layout workspace tap **+** beside the name and pick the Asset Browser. Tap **+** again and pick another editor. Go from tab to tab. Tap the tab that shows and pick Close Tab. Save the file and open it again. | Each pick adds a tab; with three there is no +. Each tab shows its editor as you left it. Close Tab takes away only that tab. The tabs are back with the file. |
| 38 | No editor twice | Open the Animation, Compositing and Shading workspaces and look at the drawer's bar. | No name shows twice, neither as two tabs nor in the tab and the bar. |
| 39 | A bar that does not fit | Put the Dope Sheet in the drawer. Swipe sideways along its bar, starting on the frame number. Then rest a finger on the number for a moment and drag. Then tap it. | The swipe scrolls the bar and the number stays. After the rest the drag changes it. The tap lets you type. |
| 40 | Function keys in the drawer | With a keyboard and two or three tabs in the drawer, put a finger on the drawer's editor and press Shift F3, then Shift F12. | The editor that shows changes; the other tabs stay. |
| 41 | Drag the drawer up | With Properties open on the right, drag the drawer up slowly, then down again. Then make Properties' pane short and scroll its column of tabs. | The drawer covers the pane smoothly, and nothing of it stays on top or pops back. Every tab can be reached. |
| 42 | The iPad's File Browser | In that menu pick Data > File Browser. | The iPad's own browser shows, with Recents, iCloud Drive, On My iPad and your other places. Nothing of Blender's File Browser is around it. |
| 43 | Asset Browser beside the File Browser | In the drawer, show the Asset Browser in one tab and the File Browser in another. Go back and forth. | One tab shows your assets, the other your files. |
| 44 | Open a .blend there | Change the scene, then tap a `.blend` in the drawer's File Browser. | -=S=- asks about the unsaved changes, then opens the file. |
| 45 | Import there | Tap an `.obj`, then a `.usdz`. | The import options show first; Import brings the model in. |
| 46 | A picture and a sound there | With the 3D view as the main editor, tap a picture. With the Sequencer as the main editor, tap a sound. | The picture becomes an image in the 3D view. The sound becomes a strip. |
| 47 | Spreadsheet in the drawer | Pick Data > Spreadsheet in the drawer's menu. | The Spreadsheet opens in the drawer, with its count of rows and columns in the bar. |
| 48 | Full screen | Tap the drawer's fill-the-screen button, then Exit Full Screen. | The drawer's editor fills the screen, then goes back to the drawer. The panes on the right have no such button. |

### The Asset Browser

| # | Test | Steps | Expected |
| --- | --- | --- | --- |
| 49 | Catalogs | Show the Asset Browser in the drawer. Tap the library on top of the catalog list and pick Essentials. Pick a catalog, then one inside it. Open catalogs by their arrows, in the middle and at the end of the list. | The list shows from the start. Only the assets of the catalog you pick show, with those of the catalogs inside it. An opened row stays under your finger and the catalogs inside it unfold below; at the foot, the list moves up just enough to show the first ones. |
| 50 | The Catalogs button | Tap Catalogs in the drawer's bar twice. Then, in UV Editing, show the Asset Browser in the drawer, make the drawer as narrow as it goes and tap Catalogs. Pick a catalog. | The list hides, then comes back. In the narrow drawer the list opens over the assets, with whole names, and the pick closes it. |
| 51 | Assets without a catalog | Mark an object as an asset. In the catalog list pick the library Current File, then Unassigned. | The object shows. All shows everything again. |
| 52 | Display Settings | Open the Display Settings. Switch between Thumbnails and Horizontal List without closing them. | The size settings change with the mode at once, and they work. |
| 53 | Catalog colors | Look at the assets of All, then at the catalog list, with some catalogs opened. Tap an asset. Turn Catalog Colors off and on, in the View menu. | Down the list the dots go from warm to cool, one color for each catalog. An asset's tile has the color of its catalog. The one you tap gets a white outline. The switch takes the colors away and brings them back. |
| 54 | Assets without a preview | In Essentials, pick Geometry Nodes, with the drawer wide and the icons small. | Every asset shows a picture or an icon; there are no empty places. |
| 55 | Scroll and drag assets | Drag one finger over the assets, starting on one, then between two columns. Then hold an asset and drag it into the 3D view. | Both drags scroll, nothing is selected, and no asset stays lit after them. The asset under a finger that presses is darker until you lift. The asset you held lands in the 3D view. |

### Touch, Apple Pencil and the puck

| # | Test | Steps | Expected |
| --- | --- | --- | --- |
| 56 | Three fingers turn the view | In Touch mode, drag three fingers over the 3D view, slowly and fast. Tap once with three fingers. Drag three over the UV Editor. | The view turns and never zooms. The tap is Redo. Over the UV Editor nothing happens. |
| 57 | Three fingers in a camera's view | Look through the camera and drag three fingers. Turn on Lock Camera to View (View tab of the N Panel) and drag again, then undo once. | At first nothing happens. With the lock the camera turns, and one undo puts it back. |
| 58 | Two fingers in a locked camera's view | Look through the camera with Lock Camera to View on. Drag two fingers, then pinch. Undo twice. Then turn the lock off and pinch. | The view stays the camera's: the drag moves it sideways, the pinch nearer or farther, and each undo takes one back. With the lock off, the pinch does not move the camera. |
| 59 | No round buttons in the 2D editors | Look at the top right of the UV Editor, the Image Editor and the Movie Clip Editor, in the drawer and full screen. Drag and pinch with two fingers. In the UV Editor, tap Gizmos with a tool that has a gizmo, such as Move. | No round zoom and pan buttons show. Two fingers pan and zoom. The Gizmos button hides and shows the tool's gizmo. The Movie Clip Editor has no Gizmos button. |
| 60 | Comment node | In a node editor add a Comment node. Double tap it and type a few words, on two lines, with the on-screen keyboard; tap elsewhere. Do it low in the drawer too. With a hardware keyboard press F2, change the text, make a new line with Shift Return and press Return. Paste a text of several lines. | A box of several lines opens in the node's own settings, whole above the on-screen keyboard. Every letter stays in it, X and G too, and the node shows all the lines. Return on the hardware keyboard finishes. |
| 61 | Pinch beside a resting finger | Rest one finger or your thumb on the 3D view for a moment, then pinch with two others. Do the same in a node editor. | The view zooms, does not turn, and no menu opens. |
| 62 | Swipe the pie's center | Open the Sculpt pie. Swipe its center to the right, then again, then to the left. Then swipe and keep holding. | Each swipe to the right goes to the next palette, each one to the left to the one before. The pie stays open. A held swipe goes one palette and stops. The old icons move out as the new ones come in; tell us if that is too slow or too fast. |
| 63 | The pie's second row | Open the Sculpt pie. With a finger, tap an entry that has a small chevron, then tap one of those that open. Open the pie again, go down on the same entry, slide to another and lift. | The first tap opens the others and picks nothing; the second picks. The slide picks in one touch. An entry with no chevron is picked by one tap. |
| 64 | Apple Pencil battery | With an Apple Pencil connected, look at the hand / Pencil button in the top row, in both modes. | In Pencil mode the pencil is filled by its charge: green, yellow from 50%, red below 25%, an outline at 10% and under. In Touch mode a small pencil beside the hand shows it. The gauge shows only when the Pencil reports a level; if yours shows none, tell us which Pencil you have. |
| 65 | Apple Pencil warning | Keep using a Pencil that is running low. | A short tip shows once at 10% and once at 5%, never in the middle of a stroke. |
| 66 | The Pencil switches the mode | In Touch mode, in a 2D Animation file, draw with the Apple Pencil. Then tap the mode button with a finger and tap a menu with the Pencil. Turn off Switch to Pencil Mode When Apple Pencil Draws (Preferences > Input > Touch) and draw again. | The first stroke is whole. The button turns to the Pencil and a short tip says "Pencil mode". The finger's tap brings Touch mode back, and the Pencil on a menu switches nothing. With the switch off, drawing stays in Touch mode. |
| 67 | Your hand on the glass | In Touch mode, rest your hand on the canvas as you would on paper and draw with the Pencil for a few minutes. Do the same in Sculpt Mode. | No mark comes from your hand, no menu opens, nothing is undone and the view stays put while you draw. If a mark stays, tell us where your hand was, and send us `hand_touches.txt` from Files > On My iPad > -=S=- if you like: it holds times, contact sizes and the reason each touch counted for nothing, no names and nothing of your work. If your own quick finger strokes vanish, tell us that too. |
| 68 | Slim puck | Hold Gizmos. Under Puck, set Puck Style to Slim, then start a move. Set it back to Controller. | Slim has only Shift, Ctrl, Alt and the Quick Menu. During the move the axis buttons show over it, and go when it ends. The style is kept after a restart. |
| 69 | The puck keeps its place | Drag the puck's dot to the left edge in Layout. Go to UV Editing, then back to Layout, then to Shading. | In Layout and Shading the dot is where you put it. In UV Editing it may move aside for the drawer. |
| 70 | Undo while a tool runs | In Edit Mode, start Move with a finger and drag, then tap the Undo button. Do it again with Edit > Undo in Menus. Start Move once more, tap Redo, then Delete in the Outliner, then another workspace, then Confirm. Try Inset too. Do it once more with Adjust Last Operation, another shape key and an Outliner row. | Undo cancels the tool and takes no other step back. The others do nothing while the tool runs, and Confirm keeps the move. The app stays open. |
| 71 | Sculpt Mode's background | Enter Sculpt Mode, then go back to Object Mode. In Preferences > Viewport > Sculpt Mode Background, change the type and a color, then switch Own Background off and on. Set the viewport's Background to World and enter Sculpt Mode again. | Sculpt Mode shows a dark gradient, lighter in the middle, at once. It looks smooth, with no bands. Object Mode has Blender's background. Each change shows in Sculpt Mode. With World, Sculpt Mode shows the world's. |

### Add-ons and settings

| # | Test | Steps | Expected |
| --- | --- | --- | --- |
| 72 | Install from Disk | Preferences > Add-ons > Install from Disk. Tap a `.zip` in iCloud Drive that is not on the iPad yet. | One tap picks it, and it installs. If it can't be read, a message says why. If Open still does nothing, tell us (issue 47). |
| 73 | Same add-ons in both styles | Turn an add-on on in Touch, switch to Desktop, and look in Preferences > Add-ons. Then the other way round. | It is on in both, with the same settings. An add-on you kept off in one style may come on there at the first switch after the update, only once. |
| 74 | Navigate gizmo | In the 3D view, hold Gizmos and change Navigate. Then File > New > General. Close the app and open it again. | Your setting is kept both times. |
| 75 | Settings and panes open quickly | Close and open Properties a few times. Open it for the first time after a launch. Open Preferences, a menu in the top row and the Overlays popover. | Each opens at once and complete, without a pause. Preferences is there without sliding up; tell us if you miss the slide. |
| 76 | Preferences after Keymap | Switch to the Desktop style, open Preferences > Keymap and close it. Switch back to Touch and tap Edit > Preferences in Menus. | Touch's own Preferences sheet opens. |
| 77 | Photos and Files for an image | In the Image Editor, open an image and choose Photos; then again with Files. Do the same for a movie. | The picker you chose opens, and the picture or movie loads. |
| 78 | Unsaved changes | Save a file, paint on an image in Texture Paint, then File > Save. Paint again, then File > New > General. Try Cancel, then Save File and Images. | Each time an alert asks, with buttons that say what they save. Cancel leaves everything as it was. After Save File and Images, the painting is there when you open the file again. |
| 79 | Batch Rename | Select a few objects, then Edit > Batch Rename. Change the Type, add a second action, remove it, and confirm. | A native sheet opens. Its rows change with the Type. The objects get their new names, and one undo takes them back. |
| 80 | Settings sheets | In Object Mode, Select > Select Pattern. Type a pattern, such as Cube*, and tap OK. Then change it in Adjust Last Operation. | A sheet opens and stays until you tap OK or Cancel. Nothing is selected before OK. In Adjust Last Operation the selection follows at once. |
| 81 | Rows that follow a setting | In the Image Editor, Image > New: change Generated Type to UV Grid, then back to Blank. Add a custom property to an object, open its settings and change the Type. | Color goes with the grid and comes back with Blank. The property's fields change with its Type. |
| 82 | Adjust Last Operation from the menu | Add a cube, then Edit > Adjust Last Operation; with a keyboard also F9. Then do the same in a new file, before you do anything. | Touch's own settings open. With nothing to adjust, a message says so. |
| 83 | Rename with nothing selected | With no active object, press F2 on a keyboard over the 3D view. | A short message says why; no window opens. |
| 84 | Show Input | Turn on Preferences > Input > Show Input. Tap, hold and drag with one, two and three fingers. Draw with the Apple Pencil. Hover, squeeze and double tap with it if yours can. Click each button of a mouse, drag with Shift held and turn its wheel; scroll with a trackpad. Press G, then Shift A. Then rename an object. Record the screen while you do it. | Each input shows its own mark, and the keys show low in the middle. The arrow points the way you scroll, and no click is lost. Nothing shows of what you type in the name. The marks take no touches and are in the recording. With the switch off, nothing shows. |
| 85 | Input Sounds | Turn on Input Sounds. Tap, click and draw while music plays. Record the screen with the microphone on. Then turn on the iPad's silent mode. | Soft, quiet sounds: a low, soft tone for a finger, a faint tick for the Pencil, two faint taps for a mouse click. None during a stroke. The music goes on. Tell us whether the sounds and your voice are both in the recording: we have not tried it. In silent mode there are none, except while Blender plays sound. |

### Rendering with Cycles

First, choose **Render Properties > Device > GPU Compute**, once per file. A new file renders on the CPU, several times slower.

If the file is already set to GPU Compute, open **Properties > Scene > Render** once after you open the app, before you render. Until those settings have been shown, Cycles can render on the CPU without a message (found on a Mac, not checked on an iPad yet).

After installing the update, leave the app open for a minute or so, longer on an older iPad, before the first GPU render: Cycles compiles for the GPU
first. Keep the app in front while it renders. More under [Known issues](#known-issues-and-what-comes-after-beta-106).

| # | Test | Steps | Expected |
| --- | --- | --- | --- |
| 86 | Denoise in Cycles | Render a scene with Cycles at a low sample count, with Denoise on. Then turn on Denoise in the viewport's Rendered view. | Both are clean, with no error about a denoising device. At a low sample count a few specks can stay in clear glass in the viewport. |
| 87 | Compositor Denoise | Add a Denoise node in the Compositor and render. | The image is clean. |
| 88 | Volumes in Cycles | Give a cube a Principled Volume and a light. Render it with Cycles, on the GPU. | The cube is a lit cloud, not a black shape. The first render after the update may wait while Cycles compiles; tell us how long, and on which iPad. |
| 89 | Volumes inside one another | Turn on Persistent Data (Render Properties > Performance). Render a cube with a Principled Volume in Cycles, on the GPU. Put three or four such cubes inside one another and render, then delete all but one and render again. | All three renders finish, and the last looks like the first. |
| 90 | Hide a volume around the camera | Turn on Persistent Data. Put the camera inside a cube with a Principled Volume and render with Cycles, on the GPU. Hide the cube in renders and render again. | Both renders finish, and the second shows no volume. |
| 91 | One shader on Surface and Volume | In a material, link the Principled BSDF to both Surface and Volume of the Material Output. Render with Cycles. | The object keeps its surface, as when only Surface is linked. |

### Installing

| # | Test | Steps | Expected |
| --- | --- | --- | --- |
| 92 | Sideloading | Install `S-beta-1.06.ipa` with AltStore or SideStore ([how](INSTALL.md#sideloading)). | It installs and opens, and your files from the last beta are still there. The icon on the Home Screen is the new logo, a red seal on white. If a large file closed beta 1.05, open it: tell us its size, your iPad and whether it opens. |

## Left out of Touch in 1.06

Touch leaves out 13 things whose native form is not built yet; check that each is absent in Touch.
Each is still in the Desktop style. A test fails if Blender's own drawing of any of them shows in
Touch.

| # | Left out | Where to look |
| --- | --- | --- |
| L1 | Blender's sidebar in full screen | Asset Browser, full screen |
| L2 | The Sidebar row | Dope Sheet |
| L3 | Objects and 2D Stabilization panels | Movie Clip Editor |
| L4 | Sample Line, Histogram, Vectorscope and Waveform (Scopes) | Image Editor |
| L5 | The Node > Node panel | Node editors, in the drawer and full screen |
| L6 | Custom Properties | Sequencer |
| L7 | The tools in full screen | Texture Node Editor |
| L8 | The asset shelf in the drawer | Compositor |
| L9 | Project Settings; Set Stereo 3D's Time Sequential mode; Preferences and Project Settings as editors | File > Project; Window > Set Stereo 3D (the mode can be picked, but OK only says that it works in Desktop mode for now); Menu Search; the drawer's editor menu; a file saved with one of them |
| L10 | Close, Split and Duplicate Area; New Window; New Main Window; Manage Unused Data | View > Area, Window, File > Clean Up. Touch has its own drawer split. |
| L11 | The online banner | Asset Browser. Preferences > System > Network > Allow Online Access still works. |
| L12 | Assign Shortcut, Change Shortcut and Remove Shortcut | Rest a finger on a menu's row, for example Add > Mesh > Quad Sphere |
| L13 | The row of presets in Convert to Mesh Plane | With a reference image (an Image empty) selected, Object > Convert > Convert to Mesh Plane |

Blender's own File Browser is gone from Touch for good: the iPad's own takes its place. The Editors
list is gone too: the drawer's name picks the editor, and its fill-the-screen button shows it full
screen.

## Known issues and what comes after beta 1.06

These are known; there is no need to report them.

- TestFlight is down for now. Sideload the `.ipa` or build from source
  ([how](INSTALL.md)).
- With a trackpad, a scroll stops when your fingers lift, and a two-finger double tap does nothing.
- A single shortcut can't be changed in Touch: a menu row's Assign Shortcut, Change Shortcut and Remove Shortcut
  don't show there. To change a single shortcut, switch to the Desktop style and open Preferences > Keymap.
- **Cycles: a new file renders on the CPU,** several times slower than the GPU. Choose Render Properties > Device > GPU
  Compute, once per file. On an M5 iPad Pro the GPU was 6.5 to 9 times faster in three scenes. (The speeds were measured,
  before 1.06; that every new file starts on the CPU was read in the code.)
- **Cycles: the first GPU render after an install or update waits** while Cycles compiles for the GPU. That starts by
  itself about 5 seconds after launch and goes on in the background. Leave the app open for a minute or so first, longer on
  an older iPad. On an iPad Pro with M5 the first render was ready within about 40 seconds of the first launch; older iPads will probably take longer, we have not measured them.
- **Leaving the app, or letting the screen lock, stops a render.** If iPadOS then ends the app, a still is lost; frames of
  an animation already saved stay. Keep the app in front, and set Auto-Lock to Never for long renders. (Read in the code; never measured on an iPad.)
- **The app can close on a heavy scene or a very large picture,** most likely on iPads with little memory. Use a smaller
  resolution or smaller textures, or fewer objects. (Read in the code. One contributor reported it for a tiled, denoised
  render of 3410 x 3000; we have not checked it.) Separately, one report has the app closing on an A16 iPad while shaders
  compile ([issue 43](https://github.com/arshlevon/-S-/issues/43)); its cause is not known.
- **A large file can close the sideloaded app,** not only with Cycles. A tester reported it for beta 1.05, with a file of
  54.7 MB that the TestFlight app opened ([issue 50](https://github.com/arshlevon/-S-/issues/50)). The likely cause is
  repaired in 1.06's file, but nobody has checked it on an iPad yet. The TestFlight build is the way around it, once
  TestFlight is back.
- **OSL shaders do not work** in Cycles: they are switched off in the iPad build. Use the built-in nodes.
- At the edge of the screen a move stops, because iPadOS holds the pointer there. On a computer Blender brings the
  pointer in again on the other side.
- In Touch mode, a finger that has slid over the 3D view and still rests there holds a tool back: G begins when you lift it.
- In Touch mode, if a finger is resting on the 3D view when you press G, R or S, the object can jump when you next move the mouse. Lift the finger, or move the mouse a little before you press the key.
- In Touch mode, a finger held still on the 3D view opens the context menu, and while that menu is open, G and the other shortcuts don't start their tools. Lift the finger and press Esc to close the menu, then press the key again.
- While a tool runs, a command that would change your work does nothing, and no message says why. Confirm or cancel the tool first.
- Don't change a setting in Properties while a tool runs. It adds an undo step that holds the half-finished change, and Cancel leaves that step. Confirm or cancel the tool first.
- An eyedropper picks an object in the 3D view, not from an Outliner row: a tap on a row selects it.
- Show Input can't show touches in windows that iPadOS draws itself: its file browser, the share sheet, the on-screen keyboard.
- A text that has several lines shows dimmed in Touch's one-line fields and can't be edited there: a text strip's
  (Properties > Strip > Text), a String node's and others. A text of one line can be edited as before, but a finger can't add a second line.
  With a hardware keyboard you can edit a text strip: select it in the Sequencer's Preview, press Tab, type, press Return for a new line and Esc to finish. There each letter is an undo step of its own, as in Blender. A Comment node is not affected.
- A file saved in Touch keeps its Outliner in View Layer or Blender File, whatever mode it had on a computer.
- A Pencil that lands without hovering first, and rests, darkens no asset until it moves or lifts.
- While you hold the mouse's button in Sculpt Mode, the brush circle is hidden, as in Blender.
- **Undo after an add-on enters Sculpt Mode.** An add-on's button can add an object and enter Sculpt Mode without recording an undo
  step. After a stroke, Undo can then close the app. Save before you try a new add-on that works this way. Blender 5.3 on a Mac crashes the same way.
  Add-on authors: see [Add-ons](ADDONS.md#for-add-on-authors).
- A hand that lands between two strokes of the Pencil and slides can still turn the view, and a two-finger tap just before the
  Pencil still undoes. A quick finger stroke in the half second before the Pencil lands is taken back, even one you meant.
  While a finger pans a node editor, a short tap of the Pencil can do nothing; tap again. A menu your hand had already opened stays open.
- **Playback > Sync to Audio:** switch it on before you press Play. If you switch it on while the animation plays, the picture stands still; press Play again to stop, and once more to start. (The way out was read in the code, not tried.)
- A double tap renames a material slot only when it is the active one. Tap the slot first, then double tap it.
- In Touch, a .blend file saved with more than one window opens its second window as a panel over the main one. Done closes the panel, but if you then save, that window is no longer in the file. To keep it, leave the panel open when you save, or save under a new name, so the original file still has it. Your objects and scenes are not affected (read in the code).
- A screen that has nothing but Preferences or Project Settings areas keeps its last one, and that
  one is still drawn by Blender.
- In Grease Pencil's Vertex Paint, drag Smear along a stroke, not across it. Smear pulls colors only near where the drag starts (about 20 pixels with the default brush). Blender 5.3 does the same.

Coming after beta 1.06:

- The Keymap section in Touch's Preferences, and changing single shortcuts in Touch.
- Renders that go on, or resume, when you leave the app; a progress bar and Cancel for more of them.
- Native operator presets.
- The tool column on the 11-inch iPad, and larger gizmo handles.
- A native Compositor asset shelf, without its doubled catalog tabs.
