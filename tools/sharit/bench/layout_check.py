# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""F5, the layout check (`SHARiT_PLAN_REVIEW_2026-11-30.md` section 4, `PHASE_B.md`): after every
test the bench looks at the screen the test left, as the native views list it
(`sharit_dev_bench.mm`'s views dump, `Bench.views()`), and lists what a person would meet:

- **overlap**: two controls that can be touched (`ctl`, enabled, a touch at the middle of what
  shows reaches them, `hit`) in the same window, neither inside the other, whose visible parts
  cross by more than 1 pt each way. A glass background, a label or a stack is no control, so a
  control on its glass is not an overlap.
- **small**: such a control whose touch area is under 44 x 44 pt (Apple's minimum touch target,
  HIG "Layout"). The touch area is what the control's own `pointInside` answers (the dump's "hs",
  measured for controls under 44 pt: the kit widens them to `SKTheme.minimumHitSize`), else its
  frame. The system's own controls with their own touch areas (UISwitch, UISlider, UIStepper,
  UIPageControl) are left out, and so are UIKit's private ones (a class starting with "_UI",
  editors 12-09: the navigation bar's title control, 28 x 28, the text field's clear button,
  42 x 42), which SHARiT neither makes nor sizes. (Not seen: a superview that clips touches
  outside its bounds.)
- **cut**: text that doesn't fit: a one-line label narrower than its text, or a label whose line
  limit ends before its text does (the dump's `cut`). Not an editable text field (the master,
  12-07: a field scrolls its text while it is edited, and a resting field truncating its text is
  the system's own way).
  -=S=- (the master, 12-11) Nor a one-line label that ends in an ellipsis (iOS's tail truncation,
  the dump's `tail`) inside a list row that says the whole text to VoiceOver: an element above it
  whose accessibility label holds that text (a channel row's name, `SHAnimChannelRowView`). A row
  whose name is lost for real (clipped, or not said whole) still counts.
- **broken word**: a label laid out on several lines with a line break inside a word (a line that
  ends in a letter or digit before a line that starts with one).
- **blender-drawn** (decision 40, 12-06: "touch mode should not have any blender looking windows
  or menus"; the visuals, not Blender's functions): in Touch, a region whose own drawing shows
  on screen (not hidden by Blender or the frame, not drawn by a native host, and Blender's window
  in front at one of nine points over it or at one of its buttons), or a popup or menu of
  Blender's open. Named "EDITOR/REGION (ui|region)" or "popup:<block>". The 3D view's main region
  is the scene and is left out (`Bench.blender_drawn`, `sharit_dev_bench.mm`).
- **content** (the master, 12-07; 12-10): Blender's drawing that is the editor's content, as the
  3D view's scene is: the Node Editor's canvas (its nodes' buttons), the Spreadsheet's table, the
  Python Console, the Text Editor's text and the File Browser's list, listed apart and not counted
  in decision 40's number.

A finding is named by its rule and the views' names (id, label or text, and class), not by
frames, so the same fault in two runs is the same finding. The check reports and never fails a
test. `tools/sharit/checks/check_layout.py` compares a run's findings with the baseline, which may
only go down.
"""

import json
import os

RULES = ("overlap", "small", "cut", "broken word", "blender-drawn", "content")
# Ledger entries that are the editor's content (see "content" above).
# The editor's own document, as the 3D view's scene is (the master, 12-07 and 12-10): the Node
# Editor's canvas, the Spreadsheet's table, the Python Console, the Text Editor's text and the File
# Browser's list, the Info log (12-10). Listed apart, not counted in decision 40's number.
CONTENT = ("NODE_EDITOR/WINDOW ", "SPREADSHEET/WINDOW ", "CONSOLE/WINDOW ", "TEXT_EDITOR/WINDOW ",
           "FILE_BROWSER/WINDOW ", "INFO/WINDOW ")
SYSTEM_SIZED = {"UISwitch", "UISlider", "UIStepper", "UIPageControl"}
# UIKit's private controls (editors, 12-09): out of "small" only.
SYSTEM_PRIVATE = "_UI"
MIN_TARGET = 44.0
OVERLAP_SLACK = 1.0


def _name(v):
    text = v.get("id") or v.get("l") or v.get("t") or ""
    return "%s %r" % (v.get("c", "?"), str(text)[:40]) if text else v.get("c", "?")


def _where(v, by_id):
    """-=S=- (interface, 12-25, A82) What a small control is, for a person to find it: its tooltip
    where it has no name, its identifier and text, the named view it is in, and its panel."""
    said = []
    for key in ("id", "t", "l", "tip"):
        if v.get(key):
            said.append("%s %r" % (key, str(v[key])[:60]))
    inside = panel = None
    seen = set()
    i = v.get("p", -1)
    while i in by_id and i not in seen and i >= 0:
        seen.add(i)
        u = by_id[i]
        if u.get("c") == "SKSection":
            panel = panel or u.get("id") or u.get("l")
        elif inside is None and (u.get("l") or u.get("id")):
            inside = "%s %r" % (u.get("c", "?"), str(u.get("l") or u.get("id"))[:60])
        i = by_id[i].get("p", -1)
    if inside:
        said.append("in %s" % inside)
    if panel:
        said.append("panel %s" % panel)
    return ", ".join(said) or "no name"


def _area(r):
    return r[2] > 0 and r[3] > 0


def _touchable(v):
    return v.get("ctl") and v.get("en", 1) and v.get("ui", 1) and v.get("hit") and \
        _area(v.get("vis", [0, 0, 0, 0]))


def _ancestors(views):
    parent = {v["i"]: v.get("p", -1) for v in views}

    def chain(i):
        seen = set()
        while i in parent and i not in seen and i >= 0:
            seen.add(i)
            i = parent[i]
        return seen
    return chain


def _text_field(v):
    """An editable text field (UIKit's or the kit's), by its class."""
    # (-=S=- 12-10: and the headers' `SHHeaderSearchField`, a `UISearchTextField`.)
    return v.get("c", "").endswith(("TextField", "SearchField")) or \
        v.get("c") in ("UITextView", "SKKitTextView")


def _said_whole(v, views):
    """(-=S=- 12-11) A tail-truncated label whose text an element above it says in full."""
    text = str(v.get("t") or "").strip()
    if not v.get("tail") or not text:
        return False
    by_id = {u["i"]: u for u in views}
    seen = set()
    i = v.get("p", -1)
    while i in by_id and i not in seen and i >= 0:
        seen.add(i)
        # (A label's own wrapper, `SKLabel` around its UILabel, is the same text: not the row.)
        label = "" if by_id[i].get("c", "").endswith("Label") else str(by_id[i].get("l") or "")
        if label:
            return text in label
        i = by_id[i].get("p", -1)
    return False


def findings(views):
    """The findings on one screen: a sorted list of (rule, what)."""
    views = [v if isinstance(v, dict) else dict(v) for v in views]
    out = set()
    chain = _ancestors(views)
    controls = [v for v in views if _touchable(v)]
    for i, a in enumerate(controls):
        for b in controls[i + 1:]:
            if a.get("w") != b.get("w"):
                continue
            if a["i"] in chain(b["i"]) or b["i"] in chain(a["i"]):
                continue
            ax, ay, aw, ah = a["vis"]
            bx, by, bw, bh = b["vis"]
            w = min(ax + aw, bx + bw) - max(ax, bx)
            h = min(ay + ah, by + bh) - max(ay, by)
            if w > OVERLAP_SLACK and h > OVERLAP_SLACK:
                out.add(("overlap", " / ".join(sorted((_name(a), _name(b))))))
    by_id = {v["i"]: v for v in views}
    small = {}
    for v in controls:
        if v.get("c") in SYSTEM_SIZED or v.get("c", "").startswith(SYSTEM_PRIVATE):
            continue
        # The area a touch reaches it by (the dump's "hs", from the control's own pointInside:
        # the kit widens small controls to 44 pt), else its frame.
        fw, fh = v.get("hs") or v["f"][2:4]
        if fw < MIN_TARGET - 0.5 or fh < MIN_TARGET - 0.5:
            # (One finding for all that read alike, as before: the baseline counts them.)
            what = "%s (touch area %.0f x %.0f)" % (_name(v), fw, fh)
            small.setdefault(what, set()).add(_where(v, by_id))
    for what, places in small.items():
        shown = sorted(places)
        more = " and %d more" % (len(shown) - 4) if len(shown) > 4 else ""
        out.add(("small", "%s: %s%s" % (what, "; ".join(shown[:4]), more)))
    for v in views:
        if v.get("cut") and _area(v.get("vis", [0, 0, 0, 0])) and not _text_field(v) and \
                not _said_whole(v, views):
            out.add(("cut", _name(v)))
        lines = v.get("lines") or []
        for first, second in zip(lines, lines[1:]):
            if first and second and first[-1].isalnum() and second[0].isalnum():
                out.add(("broken word", "%s at %r|%r" % (_name(v), first[-12:], second[:12])))
                break
    return sorted(out)


def ledger_name(region):
    """A ledger entry's name: "EDITOR/REGION (kind)", or "popup:<block names>" for a popup or
    menu. Kind: "ui" when Blender's buttons show in it, "region" when only its own drawing does."""
    if region.get("popup"):
        return "popup:" + ",".join(sorted(set(region.get("blocks") or []))) or "popup:?"
    kind = "ui" if region.get("buttons") else "region"
    name = "%s/%s (%s)" % (region.get("area") or "?", region.get("region") or "?", kind)
    if region.get("window"):
        # (12-15) A region of another Blender window (a temporary window: on the iPad a floating
        # panel): all of it is Blender's own, its editor's document included.
        return "window %s: %s" % (region["window"], name)
    return name


def after_test(b, name, results_dir):
    """Checks the screen `name` left; writes `<results>/layout/<name>.json` and returns the
    findings (an empty list when the app can't be asked)."""
    try:
        found = findings(b.views())
        # Decision 40's ledger: Blender's own drawing showing in Touch (empty in other styles).
        ledger = {ledger_name(r) for r in b.blender_drawn()}
        found = sorted(set(found) | {("content" if x.startswith(CONTENT) else "blender-drawn", x)
                                     for x in ledger})
    except Exception as e:  # (A screen the bench can't read: no findings, said once.)
        print("layout %-52s not checked: %s" % (name, e), flush=True)
        return []
    out_dir = os.path.join(results_dir, "layout")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, name + ".json"), "w") as f:
        json.dump([list(x) for x in found], f, indent=1)
    if found:
        counts = {r: sum(1 for x in found if x[0] == r) for r in RULES}
        print("layout %-52s %s" % (name, ", ".join("%s %d" % (r, n) for r, n in counts.items() if n)),
              flush=True)
    return found
