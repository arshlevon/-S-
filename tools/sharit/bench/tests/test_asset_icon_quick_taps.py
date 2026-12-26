"""-=S=- (interface, 12-23, A5) Quick taps on the Drawer's icon. (The Asset Browser's is gone:
rule 41, 12-24.)

Editors, proving rule 23: several quick taps on the Assets icon ended with the icon and the pane
disagreeing. It is the race LAND31 showed on the N Panel's icon (rule 22 r2): a tap's edit carried
the icon's own value, and a refresh between a tap and its edit put the icon back to the state
before the tap. Now each tap's edit flips the pane's state as it is when the edit runs, and the
refresh leaves an icon with taps waiting alone. The Drawer's icon was made the same way.

Three taps 0.15 s apart, from closed and from open, three times over: the icon and what it shows
end as the last tap says.
"""
import time

import test_panes_open_at_once as pao

ROUNDS = 3
DRAWER = ("Drawer", "drawer.bar")


def _shown(b, ident):
    return any(v["vis"][2] > 0 for v in b.find(ident=ident))


def _quick_taps(b, name, ident):
    how = ("text", name)
    b.reset()
    pao._close_all(b)
    if pao._lit(b, how):
        b.tap(pao._toggle(b, how), settle=1.0)
    try:
        wrong = []
        for i in range(ROUNDS):
            for want in (True, False):
                for _ in range(3):
                    b.tap(pao._toggle(b, how), settle=0.15)
                time.sleep(1.2)
                got = (pao._lit(b, how), _shown(b, ident))
                if got != (want, want):
                    wrong.append("round %d, %s wanted: icon %s, %s" % (
                        i + 1, "open" if want else "closed", "on" if got[0] else "off",
                        "shown" if got[1] else "gone"))
                    if got[0] != want:
                        b.tap(pao._toggle(b, how), settle=1.0)  # (Set right for the next.)
        assert not wrong, "%s after three quick taps: %s" % (name, "; ".join(wrong))
    finally:
        b.reset()


def test_quick_taps_on_the_drawers_icon_end_in_the_last_taps_state(b):
    _quick_taps(b, *DRAWER)
