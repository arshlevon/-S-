# What's new in -=S=- beta 1.06

Beta 1.06 (build 10, 2026-12-26), compared with beta 1.05.

**In short:** a mouse works as Blender's mouse, in the Touch and Desktop styles. A trackpad works too, though we have not tried a real one yet. Three fingers turn the 3D view. The Outliner, Properties, the N Panel and your add-ons open as panes in one column on the right, as wide as you like. The drawer always opens, holds up to three editors as tabs, and its File Browser is the iPad's own. With a keyboard and mouse, shortcuts work as in desktop Blender. Show Input puts your touches, clicks and keys on the screen for videos. Plus the Apple Pencil's battery at the top of the screen, denoising and volumes in Cycles, and fixes for testers' reports.

**On this page:** [New](#new-since-beta-105) · [Bug fixes](#bug-fixes) · [Known issues](#known-issues)

To install it, see [How to install](INSTALL.md). To try each change yourself, see [What to test](WHAT_TO_TEST.md). How everything works is in [the guide](guide/README.md).

**Words used here**

- **Touch style** (or just Touch): the interface made for fingers and the Apple Pencil. **Desktop style:** Blender's own interface, as on a computer.
- **Touch mode and Pencil mode:** two ways to work in Touch. In Touch mode one finger selects and draws; in Pencil mode the Pencil does that and one finger turns the view. The hand or pencil button at the top of the screen shows which one is on.
- **The toolbar on the right:** the column of icons at the right edge. **Panes** open beside it. **The drawer** is the panel that comes up from the bottom, with other editors in it.
- **The puck:** a small floating control with Shift, Ctrl, Alt and the Quick Menu. **A pie:** a round menu that opens where you work, for example when you squeeze the Apple Pencil Pro.

## New since beta 1.05

### New logo

- -=S=- has a new logo: a hand-drawn S in a red seal. The app icon shows it in red on white, and the splash and the app menu have it too. In small places the S stands without its frame.

### Mouse

- The left button selects and runs the active tool: a box select, a gizmo's arrow, a sculpt or paint stroke. A left drag no longer turns the view.
- In the 3D view the middle button orbits, with Shift pans and with Ctrl zooms. Emulate 3 Button Mouse does the same with Alt and a left drag.
- The right button opens the context menu, native in Touch, and cancels a running tool. On a slider or a checkbox it opens that control's menu.
- The wheel zooms the 3D view at the pointer and zooms node editors, changes Bevel's segments, and scrolls native panels, lists and the tool column.
- The wheel zooms the Timeline, Dope Sheet and Graph Editor. With Shift it scrolls up and down, with Ctrl sideways, as in Blender on a Mac.
- In the UV, Image, node, Timeline, Dope Sheet, Graph, NLA and Sequencer editors, the middle button pans, with Ctrl zooms, and the right button opens the editor's menu or cancels a move.
- A right click while you drag with the left button cancels the drag, in the 3D view and the 2D editors.
- The Outliner's row under the pointer is highlighted.
- Rest the pointer on an icon or a setting for half a second and its tooltip shows. Blender's User Tooltips setting turns this off.
- Buttons, tabs and fields answer the pointer as iPadOS's own do: a highlight in the control's shape, a small lift or a soft tint.
- Fingers and the Apple Pencil keep their gestures, beside the mouse.

### Trackpad

Not tried with a real one yet: please tell us how it feels.

- In the 3D view a two-finger scroll orbits, with Shift pans and with Ctrl zooms. A pinch zooms, and turning two fingers orbits sideways, as in Blender on a Mac.
- In the 2D editors a two-finger scroll pans, with Ctrl zooms, and a pinch zooms. Panels and lists scroll.
- If you turned Natural Scrolling off in iPadOS, set Preferences > Input > Touchpad > Scroll Direction to Traditional, so that the orbit follows your fingers.

### The toolbar on the right and its panes

- The toolbar has five icons, each big enough for a finger: Outliner, Properties, N Panel (N), Add-ons (+) and Drawer.
- The panes stack in one column in the toolbar's order; when there is no room for one more, the one you opened longest ago closes. They stay open when you switch workspace.
- Drag the column's edge to set its width; a double tap brings back the default.
- The N Panel, from the icon or the N key, shows the main editor's own sidebar. X, Y and Z are grouped fields.
- Drag between two panes to give one more height and the other less. A double tap brings back the default heights.
- You can start either drag a little to the side of the edge. The handles draw nothing until you use them; a soft light shows while you hold one or point at it.
- No scroll bars in Touch. A soft blue light at an edge shows that there is more beyond it.
- Properties reopens at once, in the column and in the drawer. It opens faster the first time too.
- Popovers, menus and the puck open faster.

### The drawer and the File Browser

- The Drawer icon always opens a drawer: with the editor you last had in one, or the Timeline.
- Drag the drawer up and it covers the panes on the right smoothly. Properties' column of tabs scrolls when its pane is short.
- Tap the name of the editor that shows for a menu of Blender's editors, and of that editor's modes. It takes the place of the Editors list.
- The + beside it adds a tab with another editor, three at most. Tap a tab to show it; Close Tab is in the menu of the tab that shows. The tabs are saved with the file.
- Nothing shows twice: an editor's mode is in its tab, not in the bar as well, and no workspace starts with the same editor and mode in two tabs.
- A bar that doesn't fit the drawer scrolls sideways. A swipe that starts on a number there (the frame, Start or End) scrolls too; to change the number, rest your finger on it for a moment, then drag. A tap still types.
- With a keyboard, Shift and a function key changes the drawer's editor and leaves the other tabs.
- The drawer's File Browser is iPadOS's own, with iCloud Drive, On My iPad and your other places. A `.blend` opens after asking about unsaved changes, a model shows its import options, and a picture, movie or sound goes to the main editor.
- A model opened from the Files app or dropped on -=S=- shows its import options first.

### The Asset Browser

- It is one of the drawer's editors. Its list of catalogs always shows, with the asset library on top: pick a library, then a catalog, and only its assets show.
- The Catalogs button in the drawer's bar hides the list and brings it back. In a narrow drawer the button opens the list over the assets, and a pick closes it.
- A catalog you open stays where it is. Near the foot of the list, the list moves up just enough to show what is inside.
- The Display Settings follow the display mode at once.
- Every catalog has its own color, also the ones inside another: one gradient down the list, from warm to cool. A dot shows it in the list, and each asset's tile has the color of its catalog. A selected asset has a white outline. Catalog Colors in the View menu turns this off; it is on at first.
- One finger's drag scrolls the assets from anywhere, also between two columns. Hold an asset, then drag, to drop it in the 3D view.
- No asset stays lit after a finger scrolled the list. An asset darkens while a finger or the Pencil presses it. A Pencil that lands without hovering first, and rests, darkens nothing until it moves or lifts.

### Add-ons

- The + in the toolbar lists your add-ons, one row each, and opens their panels right there as native controls.
- Touch and Desktop share one list of add-ons, with their settings and extension repositories. The first time you switch between Touch and Desktop after the update, the two old lists are joined, so an add-on you kept off in one style may come on there once.

### Touch, Apple Pencil and the puck

- In Touch mode, drag three fingers over the 3D view to turn it. Three-Finger Orbit in Preferences > Input > Touch turns this off. In a camera's view three fingers do nothing, unless Lock Camera to View is on; then they turn the camera.
- Two fingers pinch to zoom also while another finger already rests on the screen.
- When you hold an Outliner row and drag it, its menu closes, so you can see where it goes.
- The mode button shows the Apple Pencil's battery: green, yellow, red, then only an outline. A tip warns at 10% and at 5%. The gauge shows when the Pencil reports a level.
- Swipe a pie's center to the right for the next palette, to the left for the one before. One swipe is one step, and the old palette's icons move out as the new ones come in.
- A finger reaches a pie's second row: a small chevron marks an entry with others behind it. Tap it, then tap the one you want, or slide to it in one touch. The Pencil and a mouse pick at once, as before.
- In Touch mode, the Apple Pencil's first touch in the view switches to Pencil mode, so your resting hand draws nothing. What your hand began in the half second before is taken back, and until the Pencil lifts your hand does nothing. The mode button brings you back to Touch mode; Switch to Pencil Mode When Apple Pencil Draws, beside Work With in Preferences > Input > Touch, turns this off. For bug reports, `hand_touches.txt` in Files > On My iPad > -=S=- lists the touches that counted for nothing: times, contact sizes and reasons, no names and nothing of your work. It stays on your iPad unless you send it.
- Puck Style, in the Gizmos popover: Controller, the whole puck, or Slim, only Shift, Ctrl, Alt and the Quick Menu.

### Dialogs and settings

- More of Blender's dialogs are native in Touch: the question about unsaved changes, Batch Rename, Replace Action, Remap Users, New Project, Set Stereo 3D, Insert Unicode, and an add-on's box of text.
- Project Settings is left out of Touch for now. File > Project > New still makes and opens the project; to change its settings, switch to the Desktop style. Set Stereo 3D's Time Sequential mode also works only there for now.
- When you leave a file with changes, or save one with painted images, the buttons say what they save: "Save File and Images", "Save File Only". If both images and asset catalogs are unsaved, a sheet has a switch for each.
- Small settings popups that closed when the pointer left them (Select Pattern, Set Attribute, Set Curve Radius and others) are settings sheets. They run once, on OK; Adjust Last Operation gives you the live result after.
- In a settings sheet the rows follow your settings: Edit Property shows the fields of the Type you pick, and New Image drops Color when the type is a grid.
- F9 and Edit > Adjust Last Operation open Touch's own settings, or a message says why there is nothing to adjust.
- The two round zoom and pan buttons at the top right of the UV Editor, the Image Editor and the Movie Clip Editor are gone in Touch. Fingers, the wheel, the trackpad and the keys navigate. Their Navigate switch is gone too: in the UV and Image Editors the Gizmos button is now a plain switch, and the Movie Clip Editor has none.
- Assign Shortcut, Change Shortcut and Remove Shortcut no longer show when you rest a finger on a menu row in Touch. To change a single shortcut, switch to the Desktop style and open Preferences > Keymap.

### Rendering

- OpenImageDenoise runs on the iPad's GPU: for Cycles' final render and viewport, and for the compositor's Denoise node. At a low sample count a few specks can stay in clear glass in the viewport.
- Volumes scatter light in Cycles; before, they rendered black.
- After an install or update Cycles compiles its GPU kernels in the background, and a render started in that time waits for them. On an iPad Pro with M5 the first render was ready within about 40 seconds of the first launch; older iPads will probably take longer, we have not measured them. Leaving the app open first helps.

### Keyboard and mouse shortcuts

- G, R, S and every other tool you start with a key begin at once and follow the pointer with no button held. A click confirms; a right click or Esc cancels. No bar comes up. A tool you start with a finger keeps its bar.
- What a shortcut or a right click opens (Shift A, X, F3, Quick Favorites) stands at the pointer, with a row lit. The arrows and Return pick, Right and Left go into a submenu and back, and a letter runs its row; opened by a key, a menu underlines those letters. X on an object asks at the pointer, with Delete under it.
- A key goes to the editor under the pointer, over the Outliner and Properties too.

### Show Input, for tutorial videos

- Preferences > Input > Show Input shows every touch, swipe, Apple Pencil stroke, mouse click, turn of the wheel and shortcut on the screen, so people who watch your video can follow. Input Sounds adds a soft, quiet sound to taps and clicks. Both are off at first.
- What you type in a text field never shows. Touches in windows that iPadOS draws itself (the file browser, the share sheet, the on-screen keyboard) can't be shown.

### Sculpt Mode's background

- Sculpt Mode has a background of its own, a dark gradient that is lighter in the middle. You can change its colors, or turn it off, in Preferences > Viewport > Sculpt Mode Background. The other modes keep Blender's.

## Bug fixes

- Cycles on the GPU no longer crashes when a scene with volumes inside one another gets fewer of them between two renders with Persistent Data on.
- Three of Blender's own later fixes for Cycles: the GPU could crash after you hid or deleted a volume with the camera inside it, with Persistent Data on; materials could turn black with Persistent Data on; an object lost its surface when one shader was linked to both Surface and Volume.
- With Lock Camera to View on, a two-finger pan and a pinch move the camera. Before, they left the camera's view.
- The small buttons at the end of a list's rows (a material slot, a shape key) and the Outliner's search field answer a full finger's touch.
- Rename with nothing to rename says so in a message; before, a Blender popup opened.
- A finger's swipe over a search field no longer puts the cursor in it, which sent your keyboard's keys to the search. In an editor's bar the swipe scrolls the bar; a tap types.
- Esc on a keyboard closes the Overlays and Shading popovers opened from their icons.
- Photos and Files open again when Blender asks for an image or a movie.
- Keyboard shortcuts work again as soon as you tap or click elsewhere after typing a name, a search or a number: the view, a tool, an Outliner row, a tab. What you typed is kept. Before, the keys could go on into the field, or do nothing.
- The Navigate gizmo's setting is kept in new files and at launch ([issue 46](https://github.com/arshlevon/-S-/issues/46)).
- Preferences opens much faster: it is there at once, without sliding up.
- Undo, tapped while a tool runs, cancels the tool; before, the app could close. Other commands that change your work, such as Redo, Delete in the Outliner, Adjust Last Operation, Repeat Last, Menu Search, another shape key or another workspace, do nothing until you confirm or cancel the tool. So does a tap on an Outliner row.
- Edit > Preferences opens Touch's Preferences after you last used a section that Touch doesn't have, such as Keymap or Developer Tools. Before, nothing opened.
- The puck stays where you put it when you change workspaces. Before, it could stand somewhere else after a visit to UV Editing.
- An asset without a preview shows its type's icon; before, its place was empty.
- A file saved with its Outliner in Scenes, Video Sequencer, Data API, Library Overrides or Unused Data shows the View Layer list in Touch; before, Blender's own Outliner showed. If you save in Touch, the file keeps View Layer.
- A Comment node's text can be edited in Touch: a double tap on the node, or F2, opens a box of several lines in the node's own settings. Before, typing replaced the text with the first letter, and the other letters ran as shortcuts.
- The 3D view's sidebar no longer opens and shuts by itself with some add-ons.
- A keyframe's Key Frame and Value fields keep their names in the Graph Editor's sidebar.
- Annotate Line draws in Curves Sculpt; before, the drag combed the hair.
- A control that goes away under a mouse's pointer no longer closes the app.
- Saving a screenshot of one editor (Menus > Window > Save Screenshot (Editor)) can no longer close the app in Touch.
- Capturing an asset's preview over a 3D view can no longer close the app in the Desktop style with Region Overlap off.
- A tap on a list's row (a material slot, a vertex group, a layer) only picks it. It no longer opens the row's menu with Rename and Delete; hold the row or right-click it for that. A finger's double tap, which renames the row, works again.
- The sideloaded app asks iPadOS for the larger memory limit, which should let large files open that closed beta 1.05 ([issue 50](https://github.com/arshlevon/-S-/issues/50)). We have not checked it on an iPad yet.
- A render that fails is no longer announced as finished.
- Install from Disk opens a picker for one file, so a tap picks it, and every file picker says why when a file can't be read ([issue 47](https://github.com/arshlevon/-S-/issues/47)). We could not reproduce the Open button that did nothing; if yours still does, please tell us.

## Known issues

- TestFlight is down for now: [sideload the app](INSTALL.md#sideloading).
- Signing in to AltServer and similar tools fails since 25 December, because of a change at Apple: [what to do](INSTALL.md#signing-in-fails-with-error--20970). Beta 1.06 has not been tested with any sideloading tool yet.
- Not confirmed on a real iPad yet: the trackpad, the wheel over the 2D editors, tooltips, tools and menus started with a real keyboard and mouse, three fingers, the warning at a low Pencil battery, the Slim puck, the larger memory limit, and a pick from Photos or Files. They pass our tests on a Mac. Please try them first: they are listed at the top of [What to test](WHAT_TO_TEST.md#please-try-these-first).
- With a trackpad, a scroll stops when your fingers lift (no momentum), and a two-finger double tap does nothing.
- Cycles: a new file renders on the CPU, several times slower. Choose Render Properties > Device > GPU Compute, once per file.
- Cycles: a file already set to GPU Compute can still render on the CPU, without a message, until the Render settings have been shown once. This can happen again each time you open the app, so open Properties > Scene > Render once before you render. (Found in our tests on a Mac; not checked on an iPad yet.)
- Cycles: the first GPU render after an install or update waits while Cycles compiles. Leave the app open for a minute or so first, longer on an older iPad. On an iPad Pro with M5 the first render was ready within about 40 seconds of the first launch; older iPads will probably take longer, we have not measured them.
- Leaving the app, or letting the screen lock, stops a render. Keep the app in front, and set Auto-Lock to Never for long renders. (We know this from the code and have not measured it on an iPad.)
- The app can close on a heavy scene or a very large picture, most likely on iPads with little memory. Use a smaller resolution or smaller textures. (We know this from the code and from one report; we have not checked it.)
- A large file could close the sideloaded beta 1.05 where the TestFlight app opened it. The likely cause is repaired; not checked on an iPad yet.
- OSL shaders do not work in Cycles. Use the built-in nodes.
- A single shortcut can't be changed in Touch. To change a single shortcut, switch to the Desktop style and open Preferences > Keymap.
- At the edge of the screen a move stops, because iPadOS holds the pointer there. Desktop Blender brings the pointer in again on the other side.
- In Touch mode, a finger that has slid over the 3D view and still rests there holds a tool back: G begins when you lift it.
- In Touch mode, if a finger is resting on the 3D view when you press G, R or S, the object can jump when you next move the mouse. Lift the finger, or move the mouse a little before you press the key.
- In Touch mode, a finger held still on the 3D view opens the context menu, and while that menu is open, G and the other shortcuts don't start their tools. Lift the finger and press Esc to close the menu, then press the key again.
- While a tool runs, a command that would change your work does nothing, and no message says why. Confirm or cancel the tool first.
- Don't change a setting in Properties while a tool runs. It adds an undo step that holds the half-finished change, and Cancel leaves that step. Confirm or cancel the tool first.
- An eyedropper picks an object in the 3D view, not from an Outliner row: a tap on a row selects it.
- In Touch, a text that has several lines shows dimmed in one-line fields and can't be edited there, for example a text strip's or a String node's. In a text of one line, a finger can't add a second. With a hardware keyboard you can edit a text strip: select it in the Sequencer's Preview, press Tab, type, press Return for a new line and Esc to finish.
- A hand that lands between two strokes of the Pencil and slides can still turn the view. A quick finger stroke in the half second before the Pencil lands is taken back, even one you meant.
- Playback > Sync to Audio: switch it on before you press Play. If you switch it on while the animation plays, the picture stands still; press Play again to stop, and once more to start. (We know the way out from the code and have not tried it.)
- A double tap renames a material slot only when it is the active one. Tap the slot first, then double tap it.
- In Touch, a .blend file saved with more than one window opens its second window as a panel over the main one. Done closes the panel, but if you then save, that window is no longer in the file. To keep it, leave the panel open when you save, or save under a new name, so the original file still has it. By the code, your objects and scenes are not affected.
- A screen made only of Preferences or Project Settings areas keeps its last one, still drawn by Blender.
- An add-on's button that adds an object and enters Sculpt Mode without an undo step can make Undo close the app after a stroke. Save before you try a new add-on that works this way. Blender 5.3 on a Mac crashes the same way.
- Some things are left out of Touch until their native form is built, and stay in the Desktop style: see "Left out of Touch" in [What to test](WHAT_TO_TEST.md#left-out-of-touch-in-106).
