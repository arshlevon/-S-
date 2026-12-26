# The -=S=- guide

<p align="center"><img src="../../../release/ios/branding/s_mark.svg" width="120" alt="S"></p>

Blender 5.3 on the iPad, in one place: what -=S=- changes compared with Blender, every icon, every gesture, the Apple Pencil with a game controller, and the keyboard and mouse. It is kept up to date with each beta.

| Chapter | What is in it |
|---|---|
| [1. What is different from Blender](01-whats-different.md) | Every change from stock Blender 5.3: Metal and Apple silicon, the Liquid Glass interface, input, editors, files, add-ons, audio, accessibility, and what is not on the iPad yet |
| [2. Icon map](02-icon-map.md) | Every icon on the tool column, pies, top row, mode row and the toolbar on the right, mode by mode, with what it does |
| [3. Touch gestures](03-touch-gestures.md) | Every finger gesture, in every mode and editor |
| [4. Apple Pencil and game controller](04-pencil-and-controller.md) | The Pencil, the controller and the on-screen puck, and how they work together |
| [5. Keyboard, mouse and trackpad](05-keyboard-and-mouse.md) | Shortcuts that work with a hardware keyboard, and what a mouse's buttons and wheel do |
| [6. Show Input](06-show-input.md) | <mark>Your touches, clicks and keys on the screen, for tutorial videos (1.06)</mark> |

**The whole guide as one file:** [S-Guide.pdf](S-Guide.pdf) (to read offline or print) and [S-Guide.html](S-Guide.html) (one page, works offline; download it and open it in a browser).

**In the app:** Help > -=S=- Guide (since beta 1.05; it opens this page).

**What is new:** in every chapter, what is new in beta 1.06 (the current release) is <mark>highlighted like this</mark>. Chapter 1 lists every change with the beta that brought it.

> Something wrong or missing? [Report it](https://github.com/arshlevon/-S-/issues/new) with the chapter's name.

## Updating the guide

The chapters are plain Markdown in this folder; edit them directly. The icon map (chapter 2) and the one-file versions are made by `tools/sharit/guide/build_guide.sh`, which draws the icons from the app's own icon files, reads the pies straight from the app's source, and rebuilds `02-icon-map.md`, `S-Guide.html` and `S-Guide.pdf`. It needs a Mac with Python 3, Xcode's `swift` and Google Chrome (for the PDF). Wrap an item that is new in the current release in `<mark>` and `</mark>`, with its release tag after it, so it shows highlighted on GitHub, in the HTML and in the PDF.
