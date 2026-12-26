"""-=S=- (interface, 12-23, the user's rule 30) The drawer's name has no arrow and is never cut.

The user, with three pictures: "I want you to delete this arrow from where I pick what's in the
drawer." The down chevron after the name stood in another wrong place for each editor (on the end
of "File Browse", on "Properties", outside the button for "Outliner"), and names were cut: the
button's width was worked out before the new icon was in it, and the chevron placed at the bar's
next layout. Now there is no chevron, and the button is as wide as its icon and name.

For every editor the drawer can show, right after the switch: no picture after the name, the whole
name drawn inside the button, no room left over from the name before; and a tap on it still opens
the menu, a button to VoiceOver.
"""
import time

import test_drawer_any_editor as drawer
import test_drawer_name_picks as dnp
import workspace_steps as steps

LEFT_OUT = ("VIEW_3D", "PREFERENCES", "PROJECT")
# -=S=- (editors, 12-24) Rule 42: this editor's tab has the name of its view, not the editor's.
TAB_NAMES = {"SEQUENCE_EDITOR": "Sequencer"}
AFTER_PT = 20.0  # (The button's own margin after its text, as any of the kit's buttons.)


def _faults(b, name):
    """What is wrong with the drawer's name button while it should say `name`."""
    button = b.one(ident=dnp.NAME)
    out = []
    if button.text != name:
        return ["says %r" % button.text]
    labels = [v for v in b.find(cls="UILabel", inside=button, shown=False) if v.get("t") == name]
    if len(labels) != 1:
        return ["%d labels with the name" % len(labels)]
    x, _y, w, _h = button.frame
    lx, _ly, lw, _lh = labels[0].frame
    if labels[0].get("cut"):
        out.append("the name is cut")
    if lx < x or lx + lw > x + w + 0.5:
        out.append("the name runs outside the button")
    if x + w - (lx + lw) > AFTER_PT:
        out.append("%.0f pt left after the name" % (x + w - (lx + lw)))
    late = [v.frame for v in b.find(cls="UIImageView", inside=button)
            if v.frame[2] > 1 and v.frame[0] + v.frame[2] / 2.0 > lx + lw / 2.0]
    if late:
        out.append("a picture on or after the name: %r" % late)
    return out


def test_every_editors_name_in_the_drawer_is_whole_with_no_arrow(b):
    """Each editor in turn, long names after short ones and back (Blender's own order), by the
    drawer's area; the button read half a second after each."""
    dnp._drawer_open(b, "Layout")
    try:
        at = b.py("result = [i for i, a in enumerate(bpy.context.screen.areas)\n"
                  "          if a.ui_type == 'TIMELINE'][0]\n")
        kinds = [(i, TAB_NAMES.get(i, n)) for i, n in b.py(drawer.TYPES)
                 if i and i not in LEFT_OUT]
        assert len(kinds) >= 20, kinds
        wrong = {}
        for ident, name in kinds:
            b.py("bpy.context.screen.areas[%d].ui_type = %r\nresult = 1\n" % (at, ident))
            b.wait_until(lambda: b.one(ident=dnp.NAME).text == name, timeout=5.0,
                         what="the name %r (%r)" % (name, b.one(ident=dnp.NAME).text))
            time.sleep(0.5)
            faults = _faults(b, name)
            if faults:
                wrong[name] = faults
        assert not wrong, "the drawer's name: %r" % wrong
    finally:
        b.reset()


def test_the_users_three_picked_from_the_menu_are_whole_with_no_arrow(b):
    """File Browser, Properties and Outliner, the user's pictures, each picked from the name's own
    menu, which opens every time."""
    dnp._drawer_open(b, "Layout")
    try:
        for name in ("Properties", "Outliner", "Info", "Properties", "File Browser"):
            dnp._pick(b, b.one(ident=dnp.NAME), name)
            b.wait_until(lambda: b.one(ident=dnp.NAME).text == name, timeout=5.0,
                         what="the name %r" % name)
            time.sleep(0.5)
            faults = _faults(b, name)
            assert not faults, "%s: %r" % (name, faults)
        button = b.one(ident=dnp.NAME)
        assert button.get("ui") != 0 and button.get("v") == "editor", "no button to VoiceOver"
        assert dnp._menu(b, button), "no menu from the name"
        steps.close_list(b)
    finally:
        b.reset()
