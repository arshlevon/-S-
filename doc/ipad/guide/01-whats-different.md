# 1. What is different from Blender

Everything -=S=- (said "S") changes compared with stock desktop Blender 5.3, from the first straight port (2026-11-14) to today: the Metal and Apple silicon work, the native Liquid Glass interface, input, editors, files and what is not on the iPad yet. Each item says which beta brought it; **1.06** marks what is new in the current release, beta 1.06.

**How to read the release tags**

| Tag | Meaning |
|---|---|
| **beta 1** | The first public sideload release (2026-12-05) and everything before it |
| **1.01** | Beta 1.01, the first TestFlight build (2026-12-07) |
| **1.02** | Beta 1.02, TestFlight build 4 (2026-12-08): add-ons |
| **1.03** | Beta 1.03, TestFlight build 5 (2026-12-09) |
| **1.04** | Beta 1.04, build 6 (2026-12-11) |
| **1.05** | Beta 1.05, build 9 (2026-12-20) |
| **1.06** | Beta 1.06, build 10 (2026-12-26): the current public release. New items are highlighted. |
| **in progress** | Being built, not done yet |
| **inherited** | From Blender's own experimental iOS branch (2025), which -=S=- is built on |

A "?" after a tag means the tag was worked out from commit dates and is not stated in the release
notes.

## Platform and build

1. **Blender 5.3 running natively on the iPad.** Blender's code, data and features run as an iPadOS app. It is built on Blender's own experimental iOS branch (made with Apple), moved from Blender 5.1.2 to 5.3.0. *(beta 1)*
2. **Same `.blend` files both ways.** The file format and data are Blender's own, so a file saved on the iPad opens in Blender on a computer and the other way round. -=S=-'s interface leaves the file's own layout alone. *(beta 1)*
3. **Ways to install.** A sideloadable `.ipa` for AltStore, SideStore or Sideloadly (iPads with M1 or newer, and A14, A15 and A16 iPads, on iPadOS 17 or later), building from source, or TestFlight (M1 or newer, or the iPad mini with A17 Pro). **TestFlight is down for now:** sideload or build from source until it is back. Since 1.04 the `.ipa` installs with AltStore and SideStore again. *(sideload: beta 1; TestFlight: 1.01; AltStore and SideStore fix: 1.04)*
4. **Distributed outside the App Store on purpose.** Sideloading and TestFlight let add-ons stay whole, which App Store rules would limit. *(beta 1)*
5. **Source and build guide in public.** The source, an install guide, a build guide and the prebuilt iOS libraries (`lib-ios_arm64.tar.xz`) come with each release. *(beta 1)*
6. **Its own name and mark.** Blender's name and logo, which are Blender Foundation trademarks, are replaced by the S mark in the app menu, About, the window title and the splash. About carries the GPL notices and says -=S=- is not affiliated with the Blender Foundation. "Donate to Blender" is removed. *(beta 1)*
7. **The name is the S mark; as text it is `-=S=-`.** The Home Screen shows -=S=- and VoiceOver says "S". *(1.01)*
8. <mark>**A new logo.** The app icon is a hand-drawn S in a red seal (#EA3323 in Display P3, #FF0000 in sRGB), on white. The splash and the app menu show it too; in small places the S stands without its frame. The interface keeps its yellow.</mark> *(1.06; from 1.03 to 1.05 the mark was a rounded S in yellow)*
9. **The app menu (the S menu).** Holds only -=S=-'s own items: About and Splash Screen (each opens what it names), and "-=S=- Website". *(1.01)*
10. **Bug reports go to -=S=-'s GitHub issues,** not Blender's tracker. Help, About and the splash link to -=S=-'s pages. *(beta 1)*
11. **The -=S=- Discord in Help.** The Help menu links to the -=S=- Discord, where new builds are announced and testers talk. *(1.05)*
12. **Recovery when iPadOS closes the app.** Leaving the app with unsaved changes writes a recovery copy; the next launch asks "Recover Unsaved Work?" (Recover, Not Now, Delete Copy), and File > Recover opens it again. *(beta 1)*
13. **Preferences saved when you leave the app.** iPadOS never quits an app the desktop way, so preferences are saved as the app goes to the background. *(beta 1)*
14. **Hang and crash logs you can send.** `hang_backtrace.log` and `hang_threads.log` appear in Files > On My iPad > -=S=- when the app hangs, for bug reports. *(1.03)* <mark>`hand_touches.txt`, in the same place, lists the touches that counted for nothing beside the Pencil: times, contact sizes and reasons, no names and nothing of your work. It stays on your iPad unless you send it.</mark> *(1.06)*
15. **Buy Me Coffee.** A last section in Preferences links to the maker's support page; an Apple Pay tip sheet is built in but switched off in the shipped app. *(1.01)*
16. **No development back doors in the shipped app.** Test-bench code, development switches and the "run any dropped script" folder are compiled out of the iPad app. *(1.01)*
17. **Inherited iPad basics.** ProMotion (120 Hz), HDR/EDR display output, an auto-hiding Home indicator, iPadOS edge-swipe gestures and iPad Simulator builds come from Blender's iOS branch. *(inherited)*

## Metal, GPU and Apple silicon performance

18. **Metal only.** Drawing, the viewport, sculpting and Cycles all run on the iPad's GPU through Metal; Blender's OpenGL and Vulkan backends are not in the app. *(beta 1)*
19. **Cycles on the iPad GPU.** Cycles renders with its Metal kernels. *(beta 1)*
20. **Cycles kernels warm up in the background.** The first Cycles render after an install used to wait about 3 minutes for kernel compiling; -=S=- now compiles them quietly a few seconds after launch. *(beta 1)*
21. <mark>**Denoising in Cycles and in the compositor.** OpenImageDenoise runs on the iPad's GPU: Cycles' final render and viewport, and the compositor's Denoise node. A render on the CPU is denoised on the GPU too.</mark> *(1.06)*
22. <mark>**Volumes scatter light in Cycles.** A volume rendered as a black shape in Cycles, on the CPU and the GPU; now it looks as on a computer.</mark> *(1.06)*
23. <mark>**The first GPU render after an update may wait.** Cycles compiles its GPU kernels once more after an update, in the background, and a render started in that time waits for them. On an iPad Pro with M5 the first render was ready within about 40 seconds of the first launch; older iPads will probably take longer, we have not measured them. Leaving the app open first helps.</mark> *(1.06)*
24. <mark>**No crash with volumes inside one another.** Cycles on the GPU could close the app when a scene had fewer of them than at the last render, with Persistent Data on.</mark> *(1.06)*
25. <mark>**No crash after hiding a volume around the camera.** With Persistent Data on, Cycles on the GPU could crash when a volume with the camera inside it was hidden or deleted between two renders. (Blender's own later fix.)</mark> *(1.06)*
26. <mark>**Materials don't turn black with Persistent Data.** They could, by chance. (Blender's own later fix.)</mark> *(1.06)*
27. <mark>**One shader on both Surface and Volume keeps its surface.** Linked to both sockets of the Material Output, it made the object lose its surface in Cycles. (Blender's own later fix.)</mark> *(1.06)*
28. **GPU sculpting kernels compiled ahead.** After an install or update, the first symmetry switch, hover or dab no longer freezes for seconds: the sculpting kernels compile in the background a second after the first frame, and Blender's CPU path does the work until they are ready. *(1.04)*
29. **No pause at the first subdivide.** OpenSubdiv's Metal evaluator, the brush cursor's and the sculpt frame's shaders compile in the background after the first frame. *(1.05)*
30. **Sculpt brushes run on the GPU.** Brushes and filters on dense meshes and on multiresolution run as Metal compute kernels, with Blender's CPU results kept as the reference and the CPU path as the fallback. *(beta 1)*
31. **Dense-mesh tools on the GPU.** Pose, Sharpen, Enhance Details, Draw Face Sets, Vector Displacement, Smooth Mask, the mesh filters, Expand and the voxel remesher. *(1.01)*
32. **More multires brushes on the GPU:** Erase Multires Displacement and Elastic Snake Hook. *(1.05)*
33. **One copy of the data.** The arrays being sculpted are shared between CPU and GPU in place (Apple silicon's unified memory), so the viewport draws them with no upload. *(beta 1)*
34. **Multiresolution works on 8x8 tiles.** Brushes, raycasts, normals, bounds and GPU uploads touch only the tiles a dab reaches; on level-10 models raycast cost fell from 42% to 1% of stroke time and Clay's 2 s freezes went away. *(beta 1)*
35. **Multires level changes on all cores and the GPU.** Entering Sculpt Mode and changing level on a level-10 model went from 638 ms to 91 ms; saving from 612 to 80 ms. *(beta 1)*
36. **120 fps orbit on level-10 multires.** The view counts touch gestures as navigating (no anti-aliasing restart per frame), draws dense multires one level coarser while moving and where quads are smaller than a pixel, and uses shared-vertex flat shading. *(beta 1)*
37. **Coarser sooner while moving.** While the view moves, a dense sculpt draws its coarser level (about a seventh of the triangles) from 1.8 px, and settles back to full detail. *(1.05)*
38. **Faster dense-mesh drawing.** Dense sculpt meshes draw in merged runs with exact back-face culling. *(beta 1)*
39. **Wasted full-screen passes skipped.** The wireframe depth copy and the selection-outline passes are skipped when they have nothing to draw. *(beta 1)*
40. **No torn frames on dense meshes** while Grab, Move and other brushes rewrite many parts of the mesh at once. *(1.01)*
41. **Built for Apple's chips.** Compiled with link-time and profile-guided optimization for Apple silicon; native ARM square root; Blender's worker threads run at interactive priority so iPadOS keeps them on the performance cores. *(beta 1)*
42. **Fast launch.** Python's built-in scripts ship precompiled; launch to first frame is about 0.4 s. *(beta 1)*
43. **Battery-friendly idle.** The app drops to 30 Hz after a second of quiet, and since 1.01 stops drawing altogether when nothing is happening; any input wakes it at once. *(beta 1; full stop at idle: 1.01)*
44. **Thermal response.** When the iPad gets hot the frame rate drops from 120 to 60 fps, and to 30 fps when critical; drawing quality is unchanged. *(beta 1)*
45. **Memory warnings handled.** On an iPadOS memory warning spare GPU buffers and image textures are freed; a second warning within 30 s trims undo to the last 10 steps. *(beta 1)*
46. **More Pencil samples.** About 220 Pencil samples a second (coalesced touches), up from about 90; about 22 ms from Pencil to screen in steady strokes. *(beta 1)*
47. **Grease Pencil drawing keeps up.** A stroke no longer rebuilds the whole object, so drawing does not fall behind as a canvas fills (3,000 strokes: 217 ms down to 52 ms Pencil-to-screen). *(1.03)*
48. **Grease Pencil in Material Preview and Rendered** draws about 4 times faster while a file shows only strokes on a plain world (3,000 strokes). *(1.04)*
49. **Grease Pencil on heavy files.** The overlay draws in fewer passes, and a growing stroke updates its bounds without measuring every point again. *(1.05)*
50. **A Pencil stroke in Grease Pencil starts exactly where the tip touched down.** *(1.05)*
51. **Faster Grease Pencil ink, still switched off.** Live ink, a predicted tip up to the Pencil, a kept canvas and sooner presenting are in the source, all **off by default**; they are not features yet. *(1.05)*

### Rendering with Cycles on the iPad

First, choose **Render Properties > Device > GPU Compute**, once per file. A new file renders on the CPU, several times slower.

| What you may meet | What helps | How we know |
|---|---|---|
| **A new file renders on the CPU.** On an M5 iPad Pro the GPU was 6.5 to 9 times faster in three scenes. | Render Properties > Device > GPU Compute, once per file | Speeds measured on the M5, before 1.06; the CPU as the default read in the code |
| **A file already set to GPU Compute can still render on the CPU,** without a message, until the Render settings have been shown once. This can happen again each time you open the app. | Open Properties > Scene > Render once before you render | Tested on a Mac; not checked on an iPad yet |
| **The first GPU render after an install or update waits** while Cycles compiles for the GPU. It starts by itself about 5 seconds after launch and goes on in the background. | Leave the app open for a minute or so first, longer on an older iPad | Measured once, on an iPad Pro with M5: the first render was ready within about 40 seconds of the first launch. Older iPads not measured |
| **Leaving the app, or letting the screen lock, stops a render.** If iPadOS then ends the app, a still is lost; frames of an animation already saved stay. | Keep the app in front; set Auto-Lock to Never for long renders | Read in the code; never measured on an iPad |
| **The app can close on a heavy scene or a very large picture,** most likely on iPads with little memory. | A smaller resolution or smaller textures; fewer objects | Read in the code; one report from a contributor, not checked by us |
| **A large file can close the sideloaded app** where the TestFlight app opens it. Not only with Cycles. | The TestFlight build, once TestFlight is back | A tester's report on 1.05. The likely cause is repaired in 1.06's file; not checked on an iPad yet |
| **OSL shaders do not work.** | The built-in nodes | Switched off in the iPad build (read in the code) |

## The interface styles

52. **Three interface styles.** Touch (default), Desktop, and a sculpting style in beta, switched in Preferences > Interface; each keeps its own preferences file. *(beta 1)*
53. **Touch is the default, and every launch starts in Touch.** *(Touch default: beta 1; every launch: 1.01)*
54. **Startup Interface.** Preferences > Interface > Startup Interface starts -=S=- in Touch or in Desktop, kept across launches and updates; the very first launch is Touch. A likely fix for a crash when switching to Desktop right after launch. *(1.04)*
55. **No Blender splash after a style switch.** When Touch comes on after a switch from another style, Blender's splash closes and Touch's welcome sheet takes its place. *(1.05)*
56. **Desktop style.** Blender's own interface as on a computer, kept as a fallback, with touch fixes: larger hit areas, finger-friendly editor edges, no tooltips under a finger, and icons that lift under a hovering Pencil. *(beta 1)*
57. **Desktop's ≡ Menus button** for File, Edit, Render, Window and Help. *(1.01)*
58. **The sculpting style (beta).** A pared-down interface just for sculpting: every file opens in the Sculpting workspace and Sculpt Mode, with three glass toggles at the right for the Objects, Divide and Brush panels, and a Preferences gear at the top bar's far right. *(beta 1; Sculpting-only and gear: 1.01)*
59. **Layouts stay intact.** Touch shows a workspace its own way, but a file's own layout is kept for Desktop and for Blender on a computer. *(beta 1)*

## Native interface and Liquid Glass (Touch)

### The frame
60. **One main editor, a drawer and a dock.** The main editor fills the screen; a second editor sits in a drawer (up to two thirds of the screen, with Fill Screen); the Outliner and Properties open in a glass dock at the right. *(beta 1)*
61. <mark>**The toolbar on the right.** The icons at the right edge are, from the top, Outliner, Properties, N Panel (N), Add-ons (+) and Drawer; in Sculpt Mode, Symmetry and Subdivision come first. Each icon takes a full-size touch.</mark> *(1.06)*
62. <mark>**Panes stack in one column.** The Outliner, Properties, the N Panel and Add-ons each open as a pane beside the toolbar, in the toolbar's order, and all look alike. When there is no room for one more, the pane you opened longest ago closes. They stay open when you switch workspace.</mark> *(1.06)*
63. <mark>**The column's width is yours.** Drag the column's edge toward the view or away from it, with a finger, the Pencil or a mouse. It goes from narrow to as wide as leaves the view its room; a double tap on the edge brings back the default width. The drag can start a little to either side of the edge.</mark> *(1.06)*
64. <mark>**Panes of the height you want.** Drag between two open panes, up or down, to give one more height and the other less; a double tap brings back the default heights. This drag too can start a little above or below the gap. The heights stay until you quit the app.</mark> *(1.06)*
65. <mark>**Handles out of sight.** The column's edge, the gap between two panes and the drawer's edge draw nothing at rest; a soft light shows while you hold one or point at it.</mark> *(1.06)*
66. <mark>**No scroll bars.** Panes, lists and menus of -=S=-'s own show none. A soft blue light at an edge shows that there is more beyond it, stronger the more there is.</mark> *(1.06)*
67. <mark>**Panes open at once.** The N Panel and Add-ons show as fast as the Outliner, with no fade, and quick taps end as the last tap left them. The N Panel closes at once too, from its icon and the N key.</mark> *(1.06)*
68. <mark>**Properties reopens at once** after you closed it, in the column and in the drawer. It opens faster the first time too.</mark> *(1.06)*
69. <mark>**Popovers, menus, the puck and Preferences** open much faster. The Preferences sheet is there at once, without sliding up.</mark> *(1.06)*
70. **Workspaces arranged as Blender arranges them.** UV Editing and Texture Paint show their second editor beside the 3D view, Animation's below, and so on. *(beta 1)*
71. **Any editor in the drawer.** A control in the drawer's header switches between the workspace's editors, and Show in the Drawer puts any other Blender editor there. (Since 1.06 the drawer's name does this.) *(1.01)*
72. <mark>**The Drawer icon always opens a drawer,** also in a workspace that has nothing for it (Modeling, Sculpting): it shows the editor you last had in a drawer, or the Timeline. Quick taps on the icon end as the last tap left them.</mark> *(1.06)*
73. <mark>**The drawer's name picks its editor.** Tap the name of the editor that shows for a menu of Blender's editors in its own groups (General, Animation, Scripting, Data), the current one checked. The modes of the Dope Sheet, Image Editor, Movie Clip Editor and Video Sequencer are at the top of the same menu, no longer in the bar as well.</mark> *(1.06)*
74. <mark>**Tabs in the drawer.** The + beside the name adds a tab with another editor, three at most. Tap a tab to show it; a tap on the tab that shows opens its menu, with Close Tab at the end. Each tab keeps its editor as you left it, and the tabs are saved with the workspace, in the file.</mark> *(1.06)*
75. <mark>**Nothing twice in the drawer.** No workspace starts with the same editor and mode in two tabs. A Dope Sheet's or a Video Sequencer's tab has its mode's name (Action Editor, Grease Pencil, Mask; Sequencer, Preview).</mark> *(1.06)*
76. <mark>**A bar that doesn't fit the drawer scrolls** sideways, with the blue light at the edge that has more. There a swipe that starts on a number (the frame, Start or End) scrolls the bar; rest your finger on the number for a moment, then drag, to change it. A tap types. The Pencil and a mouse drag at once.</mark> *(1.06)*
77. <mark>**A narrow drawer keeps its buttons whole.** Where the tab's name doesn't fit beside them, the tab shows its icon only.</mark> *(1.06)*
78. <mark>**The drawer covers the panes.** Drag it up and it goes over the panes on the right smoothly. Properties' column of tabs scrolls when its pane is short.</mark> *(1.06)*
79. <mark>**The Editors list is gone.** To see an editor full screen, show it in the drawer and tap Fill Screen. Workspaces change the main editor.</mark> *(1.06)*
80. **No free splitting.** Touch does not split areas; a file saved with splits opens with its largest area as the main editor. *(beta 1)*
81. **No status bar.** What Blender's status bar says appears in capsules only while there is something to say. *(beta 1)*
82. **The top row.** The S menu; New, Open, Save, Import, Export; File, Edit, Render, Window and Help; the workspace button and file name; Scene, Render, Help and Preferences. *(beta 1)*
83. **Workspace button centered.** The workspace button is centered in the top row and the file name has its own room beside it. *(1.04)*
84. **Floating glass header groups.** The 3D view's header (mode, menus, orientation, pivot, snapping, proportional editing, visibility, gizmos, overlays, X-ray, shading) floats as glass groups over the view. *(beta 1)*
85. **One corner shape for all glass groups.** Every bar group takes the tool column's rounded-section corner instead of a capsule. *(1.04)*
86. **The view's text drawn natively.** The view's name, grid unit, mini axis and render border are drawn in -=S=-'s own frame. *(1.01)*
87. **The 3D view's side regions always overlap** the view in Touch, so an add-on's sidebar never opens under the dock. *(1.02)*
88. **Nothing Blender-drawn in Touch.** Blender's own windows, tooltips and sidebars no longer show in the Touch style. What Touch can't show natively yet is left out (listed at the end of this chapter) and stays in the Desktop style. The one exception is an add-on panel -=S=- can't read whole, which still shows as Blender draws it when you ask for it. *(1.05)*
89. **No Blender windows in Touch.** Preferences open as Touch's own sheet whatever asks for them (Edit > Preferences, a panel's Open Preferences, a shortcut), Blender's Info log opens as the Reports list, and the Drivers editor opens in the drawer. *(1.05)* <mark>Edit > Preferences opens the sheet even when the section you used last is one Touch doesn't have, such as Keymap or Developer Tools.</mark> *(1.06)*
90. **Renders in the main editor.** A render shows in the main editor with a native Image header and Back, never in a Blender window. The strips beside an editor shown this way take its own background, not the old layout's. *(1.05)*
91. **Headers fold, then scroll.** When a header's buttons don't fit, its groups fold to their icons first, then the header scrolls; the Sequencer's and the Timeline's never overlap at any iPad width. The Scene and the other data-block pickers fold first, so the Sequencer's view type keeps its name. *(1.05)*
92. **The top row works with any main editor.** Save, Undo, Redo and the menus work when the main editor is not a 3D view (UV Editing full screen, a render's view). *(1.05)*
93. **Full screen, only native sidebars.** With an editor full screen, its sidebar is the native one, or there is none. Blender's own Sidebar, Toolbar and Asset Shelf are not offered in Touch; their tools are in the native controls. *(1.05; the sidebar opens from the N Panel since 1.06)*

### Controls
94. **Native panels.** Properties, the Outliner, modifiers, menus, popovers, search, the color picker and the number pad are native iPadOS controls; Blender keeps the logic, undo and Adjust Last Operation. *(beta 1)*
95. **Apple's Settings rows.** A switch's name sits on the left with the switch on the right; long labels wrap or move above their control instead of being cut off. *(beta 1; wrapping: 1.02)*
96. **Full-size touch targets.** List footers and the brushes shelf use 44 pt touch areas; a header's text field is as tall as its neighbors and answers a full touch. *(1.02; header field: 1.04)*
97. <mark>**A list row's small buttons and the Outliner's search field** answer over a full 44 pt too.</mark> *(1.06)*
98. **Native menus in Liquid Glass.** The hovered row is lit, submenus open beside it, and a submenu's arrow points the way it opens. *(beta 1; arrow: 1.03)*
99. **Pull-down menus open and keep your pick,** for example Grease Pencil's Stroke Placement and the Math node's operation (they showed nothing before). *(1.04)*
100. **Native Image Editor tools.** The Image Editor's tools (UV, Mask and Paint, with Brushes) are in the native tool column, in the main view and in the drawer, and its tool settings open natively; Blender's toolbar, tool header and brush shelf no longer show there. *(1.05)*
101. **Paint's Brush Settings and Brush Asset panels are native,** falloff curve included. *(1.05)*
102. **The sidebar's Active Tool panel is native in every editor.** *(1.05)*
103. **Fields show frames as plain numbers,** with a unit only where Blender shows one. *(1.05)*
104. **The data-block picker shows the Eyedropper only where Blender's eyedropper works.** *(1.05)*
105. **The number pad sits above the running tool's bar** again. *(1.05)*
106. **No crash on panels with parts that open and close** (some add-ons' panels) when -=S=- reads them natively. *(1.05)*
107. **Rename is a native sheet.** Rename Active Item (F2), a marker's name and a node's label open the iPad's rename sheet with the name, Cancel and Rename. Each rename is one undo step. *(1.05)*
108. **More popovers are native:** Grease Pencil's Layers, Materials and Color Attribute, Vertex Groups, the mesh's Color Attributes, the primitives' thickness curve and the Cavity Mask. *(1.05)*
109. **Header popovers that opened empty show their rows:** the node tools' Types, Modes and Options, and the Sequencer's snapping. *(1.05)*
110. **Popovers with closed parts** show every part as a native section, with the rows in Blender's order; a column heading no longer renames the first control. *(1.05)*
111. **A popover keeps its full height** after a sheet with a text field was closed without its own button. *(1.05)*
112. **An Action Slot is a native picker** in sidebars, with slots shown by their display names. *(1.05)*
113. **More panels read whole as native controls:** sidebar settings that have no path from their data-block, pickers with no path, and the Keying Sets list. *(1.05)*
114. **The Tool tab shows the fallback tool's own settings** as soon as it is picked. *(1.05)*
115. **A point on a native curve can be dragged.** *(1.05)*
116. **A pick in a native context menu closes Blender's menus behind it,** so they no longer stay on screen in Touch. *(1.05)*
117. <mark>**Grouped X, Y and Z.** Location, Rotation, Scale and other vectors in the N Panel and in add-ons' panels are one row of grouped fields, as in Properties. Fields a panel names itself (a keyframe's Key Frame and Value) keep their names.</mark> *(1.06)*
118. **No Blender tooltips in Touch.** A hovering Pencil no longer brings them up over Blender's drawing, also not after a header popover. *(1.05)*
119. **Native pie menus.** *(beta 1)*
120. **Pies remember** the page last used in each pie. *(1.01)*
121. <mark>**Swipe a pie's center to change palettes.** Drag the center to the right for the next palette, to the left for the one before; one swipe is one step. The pie stays open, and VoiceOver steps the palettes too.</mark> *(1.06)*
122. <mark>**The pie turns.** The icons follow your finger a little; at the step the old ones move out as the new ones come in. With Reduce Motion they cross-fade.</mark> *(1.06)*
123. <mark>**A pie's second row, with a finger.** A small chevron marks an entry with others behind it. Tap it to open them, then tap the one you want; or go down on it, slide to the one you want and lift. The Pencil and a mouse pick at once, as before.</mark> *(1.06)*
124. **Native search.** Operator, menu, enum and data-block searches are native lists; picture pickers are native grids. *(beta 1)*
125. **Native settings sheets** for an operator's dialog, with Cancel and the operator's own confirm name. *(beta 1)*
126. <mark>**Questions before you lose work say what they do.** "Save changes before closing?" and the question about painted images are alerts with Save File and Images, Save File Only, Don't Save and Cancel. When both images and asset catalogs are unsaved, a sheet has a switch for each.</mark> *(1.06)*
127. <mark>**More of Blender's dialogs are native sheets:** Batch Rename (each action a section with its own settings, Remove and Add), Replace Action, the Outliner's Remap Users, File > Project > New, Set Stereo 3D and Insert Unicode. An add-on's box of text is an alert. After File > Project > New the project is made and open; its settings open only in the Desktop style for now. Set Stereo 3D's Time Sequential mode also works only there.</mark> *(1.06)*
128. <mark>**Popups that closed when the pointer left them are settings sheets:** Select Pattern, Set Attribute, Set Curve Radius, Set Goal Weight, Group Channels and others. They run once, on OK, not at each change; Adjust Last Operation gives you the live result after.</mark> *(1.06)*
129. <mark>**A settings sheet's rows follow your settings.** Edit Property shows the fields of the Type you pick, and New Image drops Color when the type is a grid.</mark> *(1.06)*
130. **Native confirmations and info sheets** (About as a text sheet with links). *(beta 1)*
131. **A native welcome sheet** in place of Blender's splash. *(beta 1)*
132. **A bar for every running tool.** While Move, Bevel, Loop Cut and others run, a bar shows the tool's options with Confirm and Cancel; a tap in the view never ends a tool by accident, and exact values can be typed on the number pad. *(beta 1)*
133. **Modifier cards.** Every mesh modifier can be added, set, applied and removed by touch; Delete sits at the end of a card's Options menu. *(beta 1)*
134. **The tool column folds into one Tools button** (a toolbox icon) and unfolds on a tap; it starts folded; the tool in use is lit. *(1.01)*
135. **The tool column glows where you scroll** instead of showing a scroll bar. *(1.03)*
136. **The tool column runs to the screen's bottom** when Undo and Redo are hidden. *(1.04)*
137. **Undo and Redo buttons** under the tool column, which move smoothly above a rising drawer. *(1.01)*
138. **Undo and Redo can be hidden** (Gizmos popover, under Puck); two- and three-finger taps still undo and redo. *(1.03)*
139. <mark>**Undo while a tool runs cancels the tool,** from the button and from Edit > Undo, as a two-finger tap does. Other commands that change your work do nothing until you confirm or cancel the tool: Redo, Delete in the Outliner, Menu Search, another workspace, a new or another file. The view, the panes and the tool's bar work as always. Before, the app could close.</mark> *(1.06)* <mark>The same goes for Adjust Last Operation, Repeat Last, Repeat History, picking another shape key, tapping an Outliner row, and putting an editor full screen or changing its type. While an eyedropper waits for its pick, you can still change the workspace and tap Outliner rows.</mark> *(1.06)*
140. **Undo and Redo hidden by default** on a first start, turned on in the Gizmos popover. *(1.04)*
141. **The puck shows by default as its small dot** at the lower left (in 1.04 it started hidden); the Gizmos popover's Puck switch shows and hides it. *(1.05)*
142. **Header buttons: tap to toggle, hold for options.** Snap, Proportional Editing, Gizmos and Overlays. *(1.01)*
143. **Lists, not panels, in the header.** Transform Orientation and Pivot Point show a list with Blender's names and icons; Proportional Editing shows its falloff curves as a list. *(1.01)*
144. **Selectability & Visibility popover** with one row per object type: icon, name, a pointer for selectable and an eye for visible. *(1.03)*
145. **One look for what is lit.** The Tools button, the tool in use, a chosen tab, segment or list row, and the Radius and Strength bars use one quiet blue glass with yellow icon or text. *(1.03)*
146. **Dark glass over a light canvas.** The 2D Animation workspace keeps the dark glass over its light canvas, with its tools lit as in modeling. *(1.03)*
147. **Apple's More glyph** (the ellipsis) on every menu behind a button: Menus, editor menus, Mode Options, modifier and constraint menus, file tools. *(1.04)*
148. **Save's icon is a floppy disk** again, drawn in the style of the system symbols. *(1.04)*
149. **SF Symbols icons** in native controls, from a table that maps Blender's icons to Apple's symbols. *(beta 1)*
150. **Messages never block you.** Reports and errors show in a capsule that fades by itself and never takes a touch meant for your work. *(1.01)*
151. **A long report wraps** and is never cut off. *(1.04)*
152. **Adjust Last Operation capsule** stands beside Undo and Redo above an open drawer, not over them. *(1.02)*
153. <mark>**F9 opens Touch's Adjust Last Operation,** and so does Edit > Adjust Last Operation. When there is nothing to adjust, or it is off in the View menu, a message says so.</mark> *(1.06)*
154. **The 3D view's sidebar as a native glass panel** with Blender's tabs (Item, Tool, View); Transform's Dimensions and Median are set with Blender's own limits and one undo step. *(1.04)*
155. <mark>**The sidebar is the N Panel,** a pane in the column on the right. The N in the toolbar and the N key open and close it. With another main editor it shows that editor's sidebar, and the icon is dimmed when there is none.</mark> *(1.06)*
156. <mark>**The sidebar no longer opens and shuts by itself** with an add-on whose panel depends on the sidebar being closed.</mark> *(1.06)*
157. **A clean start.** New files open without the navigation gizmo, the view's text, the 3D cursor or object origins; each can be turned on. *(1.01)*
158. **An empty Quick Menu** says "No Quick Favorites Yet" in a glass menu. *(1.01)*
159. **Menu Search** lives in the Edit menu (the Search button left the right column). *(1.01)*
160. **Native Preferences.** Preferences open as a native sheet; every section is native (File Paths, Themes, Lights, Navigation and the rest in 1.01; Asset Libraries, Add-ons and Get Extensions in 1.02). Preferences can open straight at a section. *(1.01 / 1.02 / 1.03)*
161. **Keymap section hidden in Touch.** Blender's own Preferences in the Desktop style still have it. *(beta 1 onward)* <mark>Assign Shortcut, Change Shortcut and Remove Shortcut don't show on a menu's rows in Touch either. To change a single shortcut, switch to the Desktop style and open Preferences > Keymap.</mark> *(1.06)*
162. **Extra windows as panels.** Windows Blender opens show as a centered panel with Done inside the one iPad window. *(beta 1)*
163. **Pinch to scale** text and icons per editor type in native panels. *(beta 1)*

### The puck
164. **The puck.** A small floating control holding Shift, Ctrl and Alt for touch, plus the Quick Menu key (tap for Quick Favorites, hold for the mode pie). *(beta 1)*
165. **Laid out like a D-pad:** Shift top, Ctrl right, Alt bottom, Quick Menu left. *(1.01)*
166. **On-screen stick and L1/L2** above the expanded puck, working like a controller's; they light up as a real controller is pressed, which helps tutorials. *(1.01)*
167. <mark>**Two puck styles.** Puck Style, under the Puck switch in the Gizmos popover, offers Controller (the puck with the stick, L1 and L2; the default) and Slim (only Shift, Ctrl, Alt and the Quick Menu). During a move, rotate or scale, Slim shows the axis buttons over it and hides them after.</mark> *(1.06)*
168. **A tap on the puck's stick** is a stick click: it opens the mode's pie or confirms a running tool. *(1.04)*
169. **Starts as a small dot, can be dragged anywhere, can be hidden** with a Puck switch in the Gizmos popover. *(1.01)*
170. **A hardware keyboard no longer hides the puck.** *(1.05)*
171. **The puck's dot keeps clear** of the tool column and every native control, and goes back to its own spot when that is free (UV Editing's Annotate can be tapped again). *(1.05)* <mark>It stays where you put it when you change workspaces; before, it could stand somewhere else after a visit to UV Editing.</mark> *(1.06)*
172. **The axis puck.** While a move, rotate or scale runs, the on-screen stick becomes an axis puck: up is Z, right is Y, down is X, as Blender's X, Y and Z keys. Its left button frames the selection without moving it, and a tap on its center confirms. *(1.04)*

## Input

### Touch and the Pencil
173. **Fingers navigate, the Pencil works.** One finger orbits, two fingers pan and pinch; the Pencil selects, draws, sculpts and runs tools. Since 1.04 this is **Pencil mode**; before 1.04 it was the only way. *(beta 1)*
174. **Touch mode and Pencil mode.** The "Work With" preference (Preferences > Input > Touch): in Touch mode (Fingers) one finger does Blender's left-button work (select, box select, drag handles, run tools, sculpt, paint, draw) and two fingers navigate; in Pencil mode the Pencil does that and fingers only navigate. *(1.04)*
175. **Touch mode is the default**, and fingers work in Object and Edit Mode (box and lasso select, the Move tool, gizmo handles from 22 pt away). *(1.04)*
176. **The mode button in the top row:** a pointing hand in Touch mode, the Apple Pencil in Pencil mode. A tap with the Pencil switches to Pencil mode (a finger's tap says how); any tap switches back. *(1.04)*
177. <mark>**The Pencil switches to Pencil mode.** In Touch mode, the Apple Pencil's first touch in the 3D view or on another editor's canvas switches to Pencil mode, and that stroke is already Pencil mode's. What your hand began in the half second before is taken back, and until the Pencil lifts a resting hand draws, turns, opens and undoes nothing. The Pencil on a button, a panel or a menu switches nothing. The mode button brings Touch mode back; Switch to Pencil Mode When Apple Pencil Draws, beside Work With and on at first, turns this off.</mark> *(1.06)*
178. <mark>**The Apple Pencil's battery on the mode button.** In Pencil mode the pencil icon is filled by the charge: green, yellow from 50%, red below 25%, only an outline at 10% and under. In Touch mode a small pencil beside the hand shows it. A tip warns once at 10% and once at 5%, never during a stroke, and VoiceOver reads the level. The gauge shows when the Pencil reports a level.</mark> *(1.06)*
179. **Navigation stays under your fingers.** A two-finger pan and pinch follow the fingers exactly, and a finger presses the navigation gizmo's buttons. *(1.04)*
180. <mark>**Three fingers turn the view** in Touch mode. Drag them over the 3D view: it turns as with one finger in Pencil mode, with your Orbit Method. They never zoom, and over the 2D editors they do nothing. Three-Finger Orbit in Preferences > Input > Touch turns this off. With VoiceOver or Zoom on, iPadOS keeps three-finger drags for itself.</mark> *(1.06)*
181. <mark>**A camera's view stays put.** There three fingers do nothing, unless Lock Camera to View is on: then they turn the camera, and so does one finger in Pencil mode, each drag one undo step.</mark> *(1.06)*
182. <mark>**Two fingers move a locked camera.** With Lock Camera to View on, a two-finger pan moves the camera sideways and a pinch moves it along its line of sight, in Touch mode and Pencil mode. In an orthographic camera a pinch zooms its frame. Each gesture is one undo step. Before, both left the camera's view.</mark> *(1.06)*
183. <mark>**No round zoom and pan buttons in the 2D editors.** The two at the top right of the UV Editor, the Image Editor and the Movie Clip Editor don't show in Touch. Fingers, the wheel, the trackpad and the keys navigate.</mark> <mark>In the UV and Image Editors the Gizmos button is a plain switch; the Movie Clip Editor has none.</mark> *(1.06)*
184. <mark>**Pinch beside a resting finger.** Two fingers zoom also while another finger already rests on the screen, in the 3D view and the 2D editors.</mark> *(1.06)*
185. **Trackball orbit by finger.** A finger's orbit follows Preferences > Navigation > Orbit Method: with Trackball it is Blender's own trackball, which turns the view in any direction. *(1.05)*
186. **A drag starts under the tip.** A transform begun by a drag (a gizmo's handle, a tool's drag) starts where the finger or the Pencil came down, so the handle stays under the tip. Before, it trailed by 14 to 20 points. *(1.05)*
187. **Taps for common actions.** A finger tap selects; two-finger tap is Undo, three-finger tap Redo; a double tap on empty canvas frames everything; a long press opens the context menu. *(beta 1; multi-finger taps inherited)*
188. **Two fingers navigate during a transform;** Fly and Walk ignore them. *(beta 1)*
189. **Pencil squeeze and double tap.** With a selection tool, a squeeze opens the pie and a double tap brings back the previous tool. Both follow your Apple Pencil setting in iPadOS. *(beta 1)*
190. **Squeeze to commit.** While a modeling or transform tool runs (Knife, Loop Cut, Bevel, a move...), a squeeze confirms it and returns to your last selection tool; in the Knife the first squeeze ends the line, the next makes the cut. *(1.01)*
191. **Shift or Ctrl with a squeeze is Blender's middle or right button.** On the Apple Pencil Pro, hold Shift (on the puck, a controller or a keyboard) and squeeze: the middle button is held while the Pencil hovers, so moving the tip is a middle drag (it orbits, pans a 2D editor or picks a transform's axis), and a quick squeeze is a middle click. Ctrl and a squeeze is the right button: context menus, a tool's cancel and Blender's other right-click actions. It works in every interface style. *(1.05)*
192. **Pressure, tilt and hover.** The Pencil's pressure and tilt reach Blender, and hover moves the cursor and brush ring. *(beta 1)*
193. **Context menus on menu rows.** Hover the Pencil over a row and squeeze, or rest a finger 0.6 s, for options such as Add to Quick Favorites. *(1.01)*
194. **Palm rejection for drawing.** The Pencil has its own touch handling; a resting palm no longer blocks, joins or marks a stroke. Once a Pencil is used, fingers navigate. *(1.03)*
195. **Extrude by dragging.** With an Extrude tool and Tweak, a drag on a face selects and extrudes it in one move. *(1.01)*
196. **The color wheel follows your finger.** A drag that starts on a color wheel or value bar changes the color and no longer scrolls the panel. *(1.03)*
197. **Haptics on the Pencil Pro and trackpad** (the iPad itself has no haptic motor). *(beta 1)*

### Keyboard, mouse and trackpad
198. **Hardware keyboard shortcuts.** Keys reach Blender in both styles: every editor's shortcuts, the number pad, key repeat, Command as on a Mac. In Touch a shortcut opens the native control a tap would (Shift-A the native Add menu, Z the shading pie, F3 search). Text fields, menus and sheets keep the keys while open. *(1.03)*
199. <mark>**A mouse is Blender's mouse,** in the Touch and Desktop styles. Fingers and the Pencil keep their gestures. (Since 1.03 a click was a tap and a drag a one-finger drag.)</mark> *(1.06)*
200. <mark>**Left button:** a click selects and presses; a drag runs the active tool (a box select, a gizmo's arrow, a sculpt or paint stroke) and no longer turns the view.</mark> *(1.06)*
201. <mark>**Middle button:** in the 3D view a drag orbits, with Shift pans and with Ctrl zooms. Emulate 3 Button Mouse gives a mouse without one the same with Alt and a left drag.</mark> *(1.06)*
202. <mark>**Right button:** the context menu, native in Touch; on a native control, that control's menu; while a tool runs (a move, Bevel), it cancels the tool, and what you are dragging with the left button.</mark> *(1.06)*
203. <mark>**Wheel:** zooms the 3D view at the pointer and zooms a node editor, changes a running tool's value (Bevel's segments), and scrolls the native panel or list under the pointer.</mark> *(1.06)*
204. <mark>**The wheel in the animation editors.** Over the Timeline, Dope Sheet and Graph Editor the wheel zooms; with Shift it scrolls up and down, with Ctrl sideways, as in Blender on a Mac.</mark> *(1.06)*
205. <mark>**The middle and right buttons in the 2D editors.** In the UV, Image, node, Timeline, Dope Sheet, Graph, NLA and Sequencer editors the middle button pans, with Ctrl zooms, and the right button opens the editor's menu or cancels a move.</mark> *(1.06)*
206. <mark>**The Outliner's row under the pointer is highlighted.**</mark> *(1.06)*
207. <mark>**The Outliner's menu gets out of the way.** Hold a row and drag it: its menu closes as you begin to move, so you can see where the row goes. A hold without a move leaves the menu open.</mark> *(1.06)*
208. <mark>**Tooltips under the pointer.** Rest a mouse's pointer on an icon or a setting for half a second and a small label shows its name, and Blender's description of a setting. Preferences > Interface > User Tooltips turns them off. A finger or the Pencil shows none.</mark> *(1.06)*
209. <mark>**No crash when a control goes away under the pointer.**</mark> *(1.06)*
210. <mark>**A trackpad works as in Blender on a Mac,** in the Touch and Desktop styles. In the 3D view a two-finger scroll orbits, with Shift pans and with Ctrl zooms; a pinch zooms; turning two fingers orbits sideways. In the 2D editors a scroll pans, with Ctrl zooms, and a pinch zooms.</mark> *(1.06)*
211. <mark>**Scroll Direction.** iPadOS doesn't tell an app whether Natural Scrolling is on. If yours is off, choose Traditional in Preferences > Input > Touchpad, so that the orbit follows your fingers.</mark> *(1.06)*
212. <mark>**Controls answer the pointer.** Buttons and tabs highlight in their own shape, a button standing alone lifts a little, fields and headers get a soft tint, and a text field shows the text cursor.</mark> *(1.06)*
213. <mark>**Esc closes the Overlays and Shading popovers** opened from their icons, the topmost thing first. If a tool is running beside one, Esc cancels the tool first.</mark> *(1.06)*
214. <mark>**Shift and a function key changes the drawer's editor** and leaves the other tabs. So does Ctrl Tab, which goes between the Dope Sheet and the Graph Editor, or changes the Sequencer's view.</mark> *(1.06)*
215. <mark>**A swipe over a search field is not a tap.** It leaves the cursor alone, and in an editor's bar it scrolls the bar; only a tap starts typing. Before, the field could take the cursor, and your keyboard's keys with it.</mark> *(1.06)*
216. <mark>**The keyboard comes back to Blender** when you tap or click elsewhere after typing a name, a search or a number: the view, a tool, an Outliner row, a tab. What you typed is kept.</mark> *(1.06)*
217. <mark>**A shortcut starts its tool as in desktop Blender.** G, R, S, E, Ctrl B, F and the others begin at once from where the pointer stands and follow it with no button held. A click or Return confirms, a right click or Esc cancels; axis keys, typed numbers, Shift and Ctrl work as in Blender. No bar shows. With a key and the Apple Pencil, the hovering tip moves and its tap confirms. A tool started with a finger has the bar as before, and in Touch mode so has one during which a finger lands.</mark> *(1.06)*
218. <mark>**What a shortcut or a right click opens stands at the pointer.** Menus (Shift A, Ctrl A, Quick Favorites) have the row you used last under the pointer, lit. The arrows, Return and Esc work at once, Right and Left go into a submenu and back, a letter runs its row, and typing in Shift A searches. Opened by a key, a menu underlines the letters. X on an object asks at the pointer, with Delete under it, and F3 opens there.</mark> *(1.06)*
219. <mark>**A key goes to the editor under the pointer,** over the Outliner and Properties too. Over the N Panel and the Add-ons pane only a sidebar's own keys work, such as N, which closes it.</mark> *(1.06)*

### Game controllers
220. **Built-in controller navigation.** The left stick orbits around the selection like a game camera; settings (speeds, dead zone, invert) in Preferences > Navigation > Gamepad. *(beta 1)*
221. **Switch 2 Joy-Con through -=S=-'s own Bluetooth driver** (iPadOS does not see them as controllers). *(beta 1)*
222. **Any controller iPadOS supports:** Xbox, PlayStation (DualShock 4, DualSense), Switch Pro and MFi. Not yet tested on every model. *(1.01)*
223. **The D-pad as modifier keys:** Shift (up), Ctrl (right), Alt (down), Quick Menu (left: tap for Quick Favorites, hold for the pie). *(1.01)*
224. **Shoulder buttons by mode.** L1/L2 pick vertex, edge or face in Edit Mode and set brush Size, Falloff and Strength in Sculpt Mode. L3 commits a modeling tool; the controller can drive pies. *(1.01)*
225. **Either hand.** The right side mirrors the left. *(1.01)*
226. **Battery at a glance.** A controller icon in the top bar names the controller and shows its battery; also in Preferences > Navigation > Gamepad. *(1.01)*
227. **Trackball with the sticks.** With Orbit Method at Trackball, a controller's stick or the on-screen stick turns the view freely, like Blender's Trackball; with Turntable the horizon stays level. *(1.05)*
228. **A controller that connects to an idle app wakes it.** *(1.05)*

### Show Input
229. <mark>**Show Input, for tutorial videos.** Preferences > Input > Show Input draws your touches, the Apple Pencil, the mouse with its buttons and wheel, and the shortcuts you press on the screen; Input Sounds adds a soft, quiet sound to taps and clicks. Both are off at first. What you type in a text field never shows. See [chapter 6](06-show-input.md).</mark> *(1.06)*

## Editors

230. **The native Outliner.** Blender builds the tree; -=S=- draws a native list with touch selection, drag and drop and search. *(beta 1)*
231. **Editors by touch on a native canvas.** The Image and UV editors, Timeline, Dope Sheet, Graph Editor, Drivers, NLA, node editors, Sequencer and Movie Clip editor take touch input; their content is Blender's own drawing in the native frame. *(beta 1)*
232. **Native channel lists** in the animation editors, with VoiceOver on canvas content. *(beta 1)*
233. **Channel search** with Invert in the Dope Sheet, Graph Editor and NLA. *(1.03)*
234. **Long press on a channel or Grease Pencil layer** selects it and opens its menu; the rename field is full touch size. *(1.03)*
235. **Markers by touch** in the frame strip. *(beta 1)*
236. **Node editors by touch.** A tap on a node is Blender's click; a finger drag on empty space pans, on a node moves it; the node tool strip chooses tools. *(beta 1)*
237. **A tap on a control inside a node opens just that control:** a pull-down its menu, a number the number pad, a checkbox flips, each one undo step. A tap on a label still opens the node's settings. *(1.05)*
238. <mark>**A Comment node's text is edited in the node's own settings,** in a box of several lines: double tap the node, or press F2. On a hardware keyboard Return finishes, Shift Return makes a new line and Esc brings the old text back. A tap elsewhere keeps what you typed.</mark> *(1.06)*
239. **Geometry Nodes.** An Add sheet, a node tool strip, values set on a node by touch, and link-drag search placed by the finger. *(beta 1)*
240. **The Sequencer's timeline, preview and channels** by touch. *(beta 1)*
241. **The Sequencer's tools are native columns** (the timeline's and the preview's), and Blender's Sequencer toolbar is closed. *(1.05)*
242. **The Sequencer's timecodes stand apart** at every zoom. *(1.05)*
243. **A strip from the app's folder shows its path from there** ("Photos/IMG_0042.mov"), not the container's long path. *(1.05)*
244. **Native headers in the drawer.** Dope Sheet modes, Graph, Drivers, NLA, Text Editor, Python Console and Info (1.02); File Browser, Asset Browser and Spreadsheet (1.03). *(1.02 / 1.03)*
245. **Native bars** for the Dope Sheet, Spreadsheet, File Browser and Text Editor. *(1.04)*
246. **The Dope Sheet's sidebar opens natively** from the drawer bar (Action, Slot, Custom Properties, Grease Pencil layers, Shape Key), and the drawer's Sidebar popover fits its panels. *(1.05)*
247. **The Graph Editor's, Drivers' and NLA's sidebars open natively** from the drawer bar, and full screen (from the N Panel since 1.06). *(1.05)*
248. **The node editors' sidebar is native in the drawer.** *(1.05)*
249. **Long channel names end in an ellipsis;** VoiceOver and Rename use the whole name. Show Sliders puts Blender's sliders on the Dope Sheet's and Graph Editor's channel rows. *(1.05)*
250. **Movie Clip Editor in the drawer** keeps its tools and sidebar out of sight, with a Sidebar button; Sequencer and node editors hide the regions their native canvas replaces; the Text Editor's footer becomes a line after the file name. *(1.03)*
251. **The Spreadsheet's data sets are a native list,** shown and hidden by a Data Sets toggle in its bar. *(1.05)*
252. **The Asset Browser's catalogs are a native list,** and a list on a canvas keeps its touches. *(1.05)*
253. <mark>**Assets by catalog.** The Asset Browser is one of the drawer's editors. Its list of catalogs always shows, with the asset library on top (All Libraries, Current File, Essentials and your own). A pick shows only that catalog's assets and those of the catalogs inside it; Unassigned shows those in no catalog. A catalog opens in place: its row stays where it is, or moves up just enough to show what is inside.</mark> *(1.06)*
254. <mark>**Hide the catalogs.** The Catalogs button in the drawer's bar hides the list and brings it back. In a drawer too narrow for both, it opens the list over the assets, and a pick closes it.</mark> *(1.06)*
255. <mark>**Display Settings follow the display mode at once.** Switching between Thumbnails and Horizontal List shows that mode's sizes without closing the settings.</mark> *(1.06)*
256. <mark>**Catalog colors.** Every catalog has its own color, also the ones inside another: one gradient down the list, from warm to cool. A dot shows it in the list, and each asset's tile has the color of its catalog. A selected asset has a white outline. Catalog Colors in the View menu turns this off; it is on at first.</mark> *(1.06)*
257. <mark>**No empty places among the assets.** An asset without a preview shows its type's icon; many of the Essentials library's node groups have none.</mark> *(1.06)*
258. <mark>**One finger scrolls the assets** from anywhere, also between two columns. Hold an asset, then drag, to drop it in the 3D view.</mark> *(1.06)*
259. <mark>**Only the asset you touch is lit.** Nothing stays lit after a finger scrolled the list. A mouse's pointer or a hovering Pencil darkens the asset under it, and so does a finger or the Pencil while it presses. A Pencil that lands without hovering first, and rests, darkens nothing until it moves or lifts.</mark> *(1.06)*
260. **The Outliner scrolls sideways.** *(1.05)*
261. <mark>**A file's Outliner in another display mode** (Scenes, Video Sequencer, Data API, Library Overrides, Unused Data) opens as View Layer in Touch; before, Blender's own Outliner showed. If you save the file in Touch, it keeps View Layer on a computer too.</mark> *(1.06)*
262. **A Grease Pencil layer's name keeps at least 60 points** in its row; the row's switches give way first. *(1.05)*
263. **Native asset shelf** for brush picks in Sculpt and the paint modes. *(beta 1)*
264. **Camera background image panel** opens expanded. *(beta 1)*
265. **2D views lock rotation.** In 2D Animation and Storyboarding, one finger and the Pencil pan and zoom only; the navigation gizmo rotates; its camera button returns to the camera's view. *(1.04)*

## Sculpting and painting

266. **The fast sculpt view (the -=S=- sculpt renderer).** In Sculpt Mode the viewport draws with a one-pass clay matcap built for speed, with the mask and face sets in the same pass; your lighting comes back when you leave the mode. *(beta 1)*
267. **Wireframes on dense meshes** (triangles and n-gons too) are drawn by the fast view. *(1.01)*
268. <mark>**A background for Sculpt Mode.** Sculpt Mode shows a background of its own, a dark gradient that is lighter in the middle. Preferences > Viewport > Sculpt Mode Background has its switch (Own Background, on at first), its type (Single Color, Linear, Radial) and its colors. The other modes keep Blender's background, and so does a view whose Background is set to World or Viewport.</mark> *(1.06)*
269. **Sculpt controls in the header.** Radius, Strength and Hardness are native fields. *(beta 1)*
270. **Symmetry and Subdivision buttons** head the right column in Sculpt Mode: Symmetry (lit while a mirror is on) opens the full symmetry options; Subdivision opens Multiresolution (level, Subdivide, Rebuild, Delete Higher/Lower). *(1.01)*
271. **Tap Symmetry to switch the mirror,** hold for its options. *(1.04)*
272. **The Divide panel (sculpting style).** Multiresolution levels as a picture-only card. *(beta 1)*
273. **The Objects panel (sculpting style).** Each object's own render as a thumbnail, folders, drag to reorder, and file or join objects. *(beta 1)*
274. **The Brush panel (sculpting style)** is Blender's Tool tab in glass. *(beta 1)*
275. **The sculpt pie** with every built-in brush in palettes (Sculpt, Move, Select, Edit, Cloth, Paint), and size and strength meters. *(beta 1)*
276. **Grease Pencil Draw Mode pie.** Opened by squeeze, a stick click or the on-screen stick; palettes Draw, Fill, Shapes and Edit; double tap switches pen and eraser. *(1.04)*
277. **Grease Pencil's pie in every paint mode:** Sculpt Mode, Weight Paint, Vertex Paint and Edit Mode have their own pies. *(1.05)*
278. **A Stroke Actions palette in Grease Pencil's Edit Mode pie:** Subdivide, Simplify, Join, Close, Set Caps and Outline, each Blender's own Stroke menu operator. *(1.05)*
279. **Sculpt Mode's fields stand still** from the moment they appear. *(1.05)*
280. **No crash entering Grease Pencil's Sculpt Mode** in the sculpting style. *(1.05)*
281. **Native brush picker** with catalogs and search. *(beta 1)*
282. **The first Subdivide undoes in one step,** and the level slider reads Blender's level. *(beta 1)*
283. **Grease Pencil color section fixed.** The brush's Color section no longer overlaps itself and palette swatches are whole. *(1.03)*
284. **Undo crash fixed** when an undone object's mode does not use a carried-over sculpt session. *(1.01)*

## Files and sharing

285. **The iPad's Files app.** Open, Save and the welcome screen use native iPadOS sheets and reach any place Files can, with access to outside folders remembered. *(beta 1; outside folders from the welcome sheet: 1.01)*
286. **The Save sheet.** Name, place (Choose Folder) and the operator's own options; replacing asks first; a typed extension is kept. *(beta 1; extension kept: 1.01)*
287. **Link and Append** with a native list of the file's contents by kind, with search and checkmarks. *(beta 1)*
288. **Recent files survive an app update.** *(1.01)*
289. **Open in place.** A `.blend` opened from another app is edited and saved back where it is. *(1.01)*
290. **Import options in a native sheet;** an option set there reaches the importer again next time. *(1.01; kept options: 1.02)*
291. **Import opens the picker straight away** and picks the importer from the file's ending; a Type row lists every importer, add-ons' included. *(1.04)*
292. **Any file can be picked.** Pickers no longer grey out files from third-party providers (Google Drive and the like); the ending is checked after, with Choose Another. *(1.04)*
293. **A picker closes when a file loads under it** (from Files or an add-on). *(1.04)*
294. **The file picker in every interface style.** Opening and saving use the iPad's file picker in the Desktop style too, so files outside the app's own folder can be reached there. Before, the Desktop style showed Blender's own File Browser, which could only see the app's folder. *(1.05)*
295. <mark>**The iPad's own File Browser in the drawer.** The drawer's File Browser is iPadOS's browser, with Recents, iCloud Drive, On My iPad and your other places, in place of Blender's, which could not see those places. It stays open after you choose a file.</mark> *(1.06)*
296. <mark>**What a file chosen there does.** A `.blend` opens, after asking about unsaved changes; a model shows its import options, then comes in; a picture, movie, sound or text goes to the main editor that takes it, as a drop would (a picture becomes an image in the 3D view, a sound a strip in the Sequencer); an add-on asks, then installs. Anything else is named as a file -=S=- can't open.</mark> *(1.06)*
297. <mark>**Import options for every way in.** A file opened with -=S=- from the Files app, or dropped on it, shows the importer's options first, as File > Import does.</mark> *(1.06)*
298. <mark>**A file that can't be read says why,** in every file picker.</mark> *(1.06)*
299. <mark>**Photos and Files open again** when Blender asks for an image or a movie; in 1.05 the two choices could do nothing.</mark> *(1.06)*
300. <mark>**The Navigate gizmo's setting is kept** in new files and at launch, once you have changed it.</mark> *(1.06)*
301. **Pictures from Photos.** Where Blender asks for an image, it can come from Photos. HEIC arrives readable, a photo with a rotation tag comes in upright, and the same photo picked twice makes one file. *(1.05)*
302. **Videos from Photos.** Where Blender asks for a movie (Add > Movie in the Sequencer, a Movie Clip's Open), you choose Photos or Files, and a video still being prepared shows a wait that can be cancelled. *(1.05)*
303. **Wait cards instead of a frozen app.** A file that is still downloading shows a wait with Cancel. Opening a large file, a long import or export, and an EEVEE or Workbench render show a wait card until they end. *(1.05)*
304. <mark>**A render that fails is told as failed.** The wait card could close as if the render had finished.</mark> *(1.06)*
305. **Renders saved where they can be.** A render goes to the app's Renders folder (Files > On My iPad > -=S=- > Renders) when its Output folder can't be written; Render > Save to Photos saves the last render to Photos; a new file's movies are MP4. *(1.05)*
306. **USD import and export on Pixar's OpenUSD,** checked kind by kind: meshes, materials, cameras, lights, curves, armatures and animation, instances. *(1.01)*
307. **USD from other apps.** Open a `.usd` or `.usdz` from Files, or drag one in, and it is imported. *(1.01)*
308. **Share as USDZ** in the Export menu, for AR Quick Look and other apps. *(1.01)*
309. **OpenUSD built for the iPad by the project,** and an Instances option on USD import (Objects, Points or Automatic). *(1.02)*
310. **Large USD files import quickly** (2 million triangles, 1,000 materials or 10,000 instances, each in well under a second on an iPad). *(1.05)*
311. **Large sets of identical copies import as points by default,** much lighter; Make USD Instances Real turns them back into objects. *(1.05)*
312. **USD keeps an occlusion texture** on import and export, and an import sets the frame range only from a file that has one. *(1.05)*
313. **USD fixed in the TestFlight build** (it closed the app in 1.01's packaged build). *(1.02)*
314. **glTF with Draco and meshopt compression** imports and exports. *(1.02)*

## Add-ons and extensions

315. **numpy is included** and works (math, linear algebra, random, FFT, `foreach_get/set`). *(beta 1; fixed in TestFlight: 1.02)*
316. **Python's compiled modules load in the TestFlight build,** fixing "Error importing numpy" and the FBX and glTF importers. *(1.02)*
317. **Extensions install inside the app.** iPadOS allows no subprocesses, so Install from Disk, enable, update and remove run in-process; a failed command no longer locks a repository. *(1.02)*
318. **Get Extensions** from extensions.blender.org, listing only what can run on an iPad; a full listing no longer runs the app out of memory; it keeps its scroll place. *(1.02; scroll place: 1.03)*
319. **Add-on panels reachable in Touch.** A Properties tab with add-on panels ends with an Add-ons section. *(1.02)*
320. **Add-on sidebar categories live in their editor's sidebar.** The Properties dock's tab rail shows only Properties' own tabs. (From 1.02 to 1.04 they were buttons in the dock; since 1.06 they are in the Add-ons list.) *(1.05)*
321. <mark>**The Add-ons list.** The + in the toolbar opens a list with one row for each add-on that has panels in the main editor's sidebar; a tap opens its panels right there, as native controls. An add-on with several tabs has one row. In the 3D view, a panel -=S=- can't read whole has a button, Show in Blender's Sidebar.</mark> *(1.06)*
322. <mark>**Add-ons in the drawer's editor.** The drawer bar's Sidebar button offers that editor's sidebar and its add-ons.</mark> *(1.06)*
323. <mark>**One list of add-ons for Touch and Desktop.** The add-ons you turned on, their settings and your extension repositories are the same in both. At the first switch after the update the two old lists are joined, so an add-on you kept off in one style may come on there once.</mark> *(1.06)*
324. **Add-on panels as native controls** where -=S=- can read them whole: Properties panels, sidebar tabs, popovers, operator popups and settings dialogs. *(1.03)*
325. **Add-on sidebar panels follow their mode** (a panel made for Edit Mode shows only there). *(1.04)*
326. **Install from Files or by drop.** A `.zip` or `.py` opened with -=S=- from Files, or dropped on it, installs after a question. *(1.03)*
327. **An add-on installed on a fresh install turns on at once** (before, it needed a restart). *(1.05)*
328. <mark>**Install from Disk takes one file with one tap.** A tester's Open button did nothing there; if yours still does, tell us (issue 47).</mark> *(1.06)*
329. **The Add-ons page shows an add-on as on only when it has loaded,** so a failed enable no longer looks on. *(1.05)*
330. **A failing add-on button says why in one plain sentence** in Touch (for example, that it tried to start another program, which iPadOS doesn't allow); the Info editor keeps the whole report. *(1.05)*
331. **Tested example:** Fast64 2.6.1. *(1.02)*

## Audio

332. **Sound on the iPad** through Core Audio. *(1.01)*
333. **Playback with the timeline,** scrubbing, and a strip's volume, pan and mute. *(1.01)*
334. **Render Audio, speakers and waveforms** work. *(1.01)*
335. **Plays well with the system.** Opening -=S=- does not stop your music; playback pauses for a call or Siri and when headphones disconnect, and stops when you leave the app. *(1.01)*
336. **Sound preferences for the iPad.** Preferences > System > Sound offers CoreAudio and None and shows the iPad's output (device, sample rate, buffer, channels); a saved OpenAL setting switches to CoreAudio by itself. *(1.05)*

## Accessibility

337. **VoiceOver names on native controls,** and VoiceOver on the animation editors' canvas content. *(beta 1)*
338. **Controls say their own names** to VoiceOver, not a label made from their icon. *(1.05)*
339. **VoiceOver custom actions** for a menu row's right-click options, Symmetry's options and the puck stick's "Open Pie". *(1.01; Symmetry and stick: 1.04)*
340. **Reduce Motion and Reduce Transparency** are respected. *(beta 1)*
341. **"Work With" in Preferences > Input > Touch** switches Touch mode and Pencil mode for VoiceOver, Switch Control and a keyboard, which can't press the mode button with a Pencil. *(1.04)*

## Not available, or works differently, on the iPad

342. **OSL shaders in Cycles** (iPadOS does not allow the code generation they need). Cycles works without them.
343. **Hydra render delegates.**
344. **VR (OpenXR).**
345. **3D mice (NDOF):** no iPadOS driver exists.
346. **Complex text shaping** (for example right-to-left text).
347. **A trackpad's momentum and two-finger double tap:** a scroll stops when your fingers lift, and the double tap does nothing.
348. <mark>**The pointer at the edge of the screen:** a move stops there, because iPadOS holds the pointer. On a computer Blender brings it in again on the other side.</mark> *(1.06)*
349. **Online asset libraries.**
350. **Add-ons with compiled code** for Windows, macOS or Linux, or that start another program.
351. **Portrait orientation:** Touch is laid out for landscape. (Blender's iOS branch had portrait.)
352. **Multiple iPadOS windows:** Blender's extra windows are not separate iPadOS windows yet.
353. **The Keymap section of Preferences** in Touch.
354. <mark>**Text of several lines in a one-line field** (a text strip's, a String node's) shows dimmed in Touch and can't be edited there, and a finger can't add a second line to a text of one. With a hardware keyboard you can edit a text strip: select it in the Sequencer's Preview, press Tab, type, press Return for a new line and Esc to finish.</mark> *(1.06)*
355. **Add-on panels -=S=- can't read whole** still show as Blender draws them, when you ask for them: Show in Blender's Layout in Properties, Show in Blender's Sidebar in the 3D view's Add-ons list. In the other editors they are left out of Touch.
356. **Sidebar panels Touch can't show natively yet** are left out of Touch: the Dope Sheet's Sidebar row, the Movie Clip editor's Objects and 2D Stabilization panels, the Image Editor's Scopes (Sample Line, Histogram, Vectorscope, Waveform), Node > Node, and the Sequencer's Custom Properties. The Desktop style has them. *(1.05)*
357. **The Asset Browser's sidebar, full screen,** is left out of Touch. *(1.05)*
358. **The Texture Node Editor's tools, full screen, and the Compositor's asset shelf in the drawer** are left out of Touch. *(1.05)*
359. **The Asset Browser's Filter button, Asset Details and online banner** are left out of Touch (Preferences has the online switch). *(1.05)*
360. **Preferences and Project Settings as editors** are left out of Touch: a file's area showing them is skipped and the next editor takes its place, and the file is unchanged. Preferences open as Touch's sheet. *(1.05)*
361. **Close Area, Horizontal and Vertical Split, Duplicate Area into New Window, New Window, New Main Window and Manage Unused Data** are left out of Touch, which lays out its own areas; a shortcut or script that runs them is told "Not available in Touch". The Desktop style keeps them. *(1.05)*
362. <mark>**The row of presets in Convert to Mesh Plane** is left out of Touch.</mark> *(1.06)*
363. **Meshes first:** curves, armatures and other object types have not had their touch pass yet; Grease Pencil had a first pass in 1.03.
364. **EEVEE** runs, but is not yet tuned for the iPad GPU.

## Roadmap (not done)

Native versions of what is left out of Touch and of the add-on panels it can't read yet; a native playback and keying bar for
the animation editors (the Dope Sheet footer); a native Keymap
section; multiple windows; portrait; 3D mouse; more controllers tested; renders that are not lost when you leave the app; faster
dense meshes and more multires brushes on the GPU; -=S=-'s own multiresolution, where every level
follows what you sculpt on the others; EEVEE tuned for the iPad GPU; Hydra; complex text shaping;
video encoding through Apple's encoders.
