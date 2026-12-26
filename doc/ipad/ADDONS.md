# Add-ons and extensions in -=S=- (beta)

-=S=- runs Blender's add-ons and extensions on the iPad. Its Python is Blender 5.3's, with numpy
included, so most add-ons written in Python work as they are.

## Install one from the internet

1. Open **Preferences** (the gear at the top right) and choose **Get Extensions**.
2. Tap **Allow Online Access** if it asks. The list from
   [extensions.blender.org](https://extensions.blender.org) loads.
3. Search or scroll, tap an extension, then tap **Install**.

Extensions made only for Windows, macOS or Linux are left out of the list: they hold compiled
code that iPadOS will not load.

## Install one from a file

Use this for an add-on you downloaded as a `.zip`, or for one you wrote yourself.

1. Get the file onto the iPad: download it in Safari (it lands in **Files > Downloads**), or put
   it in iCloud Drive. Leave a `.zip` as it is; don't unzip it.
2. Open **Preferences > Add-ons** and tap **Install from Disk...**.
3. Pick the `.zip` (or a single `.py` file). One tap on the file picks it; install several one at a
   time. If the file can't be read (for example, it is in iCloud Drive and can't be downloaded),
   -=S=- says why.
4. Find the add-on in the list (the search field helps) and switch it on.

Both kinds of add-on install this way: extensions (a `.zip` with a `blender_manifest.toml`) and
older add-ons (a `.py`, or a `.zip` of a folder with `bl_info` in its `__init__.py`).

You can also open a `.zip` or `.py` with -=S=- from the Files app, or drag it onto -=S=-. It
asks first, then installs the add-on and switches it on.

To remove one, open it in **Preferences > Add-ons** and tap **Uninstall**.

## Where an add-on's controls appear

In the Touch style -=S=- draws its own panels. It reads what an add-on's panel holds and shows
the panel as native controls when it can read all of it. An add-on's panels are reached like this:

- **The Add-ons list** (new in beta 1.06). Tap **+** in the toolbar on the right. The list has one
  row for each add-on with panels in the main editor's sidebar; tap a row to open its panels right
  there. An add-on with several sidebar tabs has one row that holds them all. A row says "Nothing to
  show in this mode" when its panels belong to another mode. If no add-on has panels here, the list
  has a button to the add-ons in Preferences.
- **In the drawer.** The editor in the drawer has its own list: tap the drawer bar's **Sidebar**
  button and choose **Add-ons**.
- **A panel -=S=- can't read whole** shows its title and "Not shown here yet". In the 3D view, tap
  **Show in Blender's Sidebar** to see it as Blender draws it. In the other editors, use the Desktop
  style, which shows every add-on panel where Blender does.
- **Properties.** A tab that has add-on panels shows the ones -=S=- can read as native sections.
  Any it can't read are named in an **Add-ons** section at the end of the tab: tap **Show in
  Blender's Layout** to see that tab as Blender draws it, every add-on panel included. **Back to
  Touch's Layout** at the top returns.
- **Popovers and popups.** The popovers an add-on's panels open, and the popups its operators
  open, show as native popovers where they can be read.
- **Menus.** Entries an add-on adds to menus (Add, File > Import and Export, the 3D view's menus,
  context menus) appear in those menus.
- **Its own settings.** Open the add-on in **Preferences > Add-ons**.

**Touch and Desktop share your add-ons.** The add-ons
you switched on, their settings and your extension repositories are one list for both styles. The
first time you switch styles after the update, the two old lists are joined, so an add-on you kept
off in one style may come on there once; switch it off again and it stays off in both.

## What works and what doesn't

- **Works:** add-ons written in Python, including ones that use numpy. The bundled FBX and glTF
  importers and exporters (with Draco and meshopt compression), Rigify, Node Wrangler and the
  other add-ons that ship with Blender.
- **Does not work:** add-ons that bring their own compiled libraries (Python wheels built for
  Windows, macOS or Linux), and add-ons that start another program (a compiler, `pip`, a command
  line tool). iPadOS only runs code that is part of the app.
- **Not yet:** online asset libraries.

## A tested example

[Fast64](https://github.com/Fast-64/fast64/releases) 2.6.1 installs from its release `.zip` with
**Install from Disk...**, switches on without errors, and shows its SM64 and Fast64 panels in the 3D
view's Add-ons list and its other panels in Properties. Its sidebar panels and most of its Properties
panels show as native controls. We last ran it before its tabs moved to the Add-ons list in beta 1.06.

## For add-on authors

If your operator adds an object and enters Sculpt Mode, put `'UNDO'` in its `bl_options`, for example `{'REGISTER', 'UNDO'}`. Without it, Undo after a sculpt stroke can close the app. Blender 5.3 on a Mac crashes the same way.

## If something goes wrong

Please [open an issue](https://github.com/arshlevon/-S-/issues/new) with the add-on's name and
version, where you got it, your iPad model and iPadOS version, and the message -=S=- showed.
A screenshot of the message is the most useful thing you can send.
