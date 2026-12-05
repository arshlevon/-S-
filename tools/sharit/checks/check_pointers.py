#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 SHARiT Authors
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""
F2, names not pointers (`SHARiT_PLAN_REVIEW_2026-11-30.md`, section 4; `PHASE_B.md`).

A native view keeps what names its data (`sharit_keys.*`) and resolves it each time it is used.
A pointer into Blender lives only inside one door action or one refresh pass. This check lists
the pointers that are kept longer: a Blender type held

  - in a static or file-level variable,
  - in a member of a struct or class,
  - in an Objective-C instance variable or property,
  - or inside a container kept in one of those.

It reads declarations with patterns, not a compiler, so it can miss some and it lists a few that
are harmless; say so to the master and the name goes into `ACCEPTED` below with its reason.

  check_pointers.py            compare with the baseline; a count above it fails (exit 1)
  check_pointers.py --list     also print every place found
  check_pointers.py --update   write the baseline from the tree as it is (only to lower it)
  check_pointers.py --gate     phase B's gate: none left

The baseline (`pointers_baseline.json`) may only go down.
"""

import argparse
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import sharit_scan  # noqa: E402

BASELINE = pathlib.Path(__file__).resolve().parent / "pointers_baseline.json"

# The door and the keys are where a pointer may be resolved and handed on.
ALLOWED = re.compile(r"/(sharit_door\.(hh|mm|cc)|sharit_keys\.(hh|cc|mm))$")

# Declarations accepted as harmless: "file:name" -> the reason.
ACCEPTED = {
    "source/blender/editors/sharit/sharit_touch_layout_private.hh:win":
        "MainView: found now by main_view(C), returned by value and used inside one pass; never stored",
    "source/blender/editors/sharit/sharit_touch_layout_private.hh:screen":
        "MainView: found now by main_view(C), returned by value and used inside one pass; never stored",
    "source/blender/editors/sharit/sharit_touch_layout_private.hh:area":
        "MainView: found now by main_view(C), returned by value and used inside one pass; never stored",
    "source/blender/editors/sharit/sharit_touch_layout_private.hh:region":
        "MainView: found now by main_view(C), returned by value and used inside one pass; never stored",
    "source/blender/editors/sharit/sharit_touch_layout_private.hh:v3d":
        "MainView: found now by main_view(C), returned by value and used inside one pass; never stored",
    "source/blender/editors/sharit/sharit_touch_layout_private.hh:scene":
        "MainView: found now by main_view(C), returned by value and used inside one pass; never stored",
}

# Blender's data, windows and interface objects: all of them can be freed while a native view
# lives (a file load, undo, a delete, a window closing, the next redraw's layout).
TYPES = r"""
    ID | Main | Object | Scene | ViewLayer | Collection | Depsgraph | WorkSpace
  | Mesh | Curve | Curves | Lattice | MetaBall | bArmature | Bone | bPoseChannel | EditBone
  | GreasePencil | bGPdata | PointCloud | Volume | Material | Tex | Image | ImBuf | MovieClip
  | Brush | Paint | Palette | bAction | FCurve | NlaTrack | NlaStrip | AnimData | Key | KeyBlock
  | ModifierData | \w+ModifierData | bConstraint | ShaderFxData | ParticleSystem
  | bNodeTree | bNode | bNodeSocket | bNodeLink | bNodeTreeInterfaceSocket
  | Strip | Sequence | Editing | SeqTimelineChannel
  | bContext | wmWindowManager | wmWindow | bScreen | ScrArea | ARegion | SpaceLink | Space[A-Z]\w+
  | View3D | RegionView3D | View2D | Panel | uiList | AssetShelf | bToolRef
  | wmOperator | wmGizmo | wmGizmoGroup | wmGizmoMap | wmTimer | wmJob | ReportList | Report
  | uiBut | uiBlock | uiLayout | ui::Button | ui::Block | ui::Layout | Button | Block
  | TreeElement | TreeStoreElem | FileList | FileDirEntry | bDopeSheet | bAnimListElem
"""
TYPE = r"(?:(?:blender::)?(?:%s))" % re.sub(r"\s+", "", TYPES)

POINTER = re.compile(r"\b(?:const\s+)?(?:struct\s+)?%s\s*(?:const\s*)?[*&]" % TYPE)
BY_VALUE = re.compile(r"\b(?:PointerRNA|PropertyPointerRNA)\b(?!\s*[*&]?\s*\w+\s*\()")
NAME = re.compile(r"[*&\s](\w+)\s*(?:\[[^\]]*\]\s*)?(?:=[^;]*|\{[^;]*\})?;\s*$")

SCOPE_OPEN = re.compile(r"\b(?:struct|class|union|namespace)\b[^()=;]*$|\bextern\s+\"C\"\s*$")
OBJC_VARS = re.compile(r"@(?:interface|implementation)\b[^{};]*$")


def declarations(text):
    """Yield (line number, statement) for every statement that is outside any function body: at
    file level, in a namespace, in a struct or class, or in an Objective-C variable block."""
    stack = []  # True for a scope that holds declarations, False for code.
    start = 0
    line = 1
    stmt_line = 1
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == "\n":
            line += 1
        elif ch == "{":
            head = text[start:i]
            holds = bool(SCOPE_OPEN.search(head) or OBJC_VARS.search(head))
            # An initializer `= {` or a declaration `Type name{...};` at a declaring scope stays
            # part of its statement.
            if not holds and all(stack) and re.search(r"(=\s*|\w\s*)$", head) and "(" not in head:
                depth = 1
                j = i + 1
                while j < n and depth:
                    if text[j] == "{":
                        depth += 1
                    elif text[j] == "}":
                        depth -= 1
                    elif text[j] == "\n":
                        line += 1
                    j += 1
                i = j
                continue
            stack.append(holds)
            start = i + 1
            stmt_line = line
        elif ch == "}":
            if stack:
                stack.pop()
            start = i + 1
            stmt_line = line
        elif ch == ";":
            if all(stack):
                stmt = text[start:i + 1]
                lead = len(stmt) - len(stmt.lstrip())
                yield stmt_line + stmt[:lead].count("\n"), " ".join(stmt.split())
            start = i + 1
            stmt_line = line
        i += 1


STATIC_LOCAL = re.compile(r"^\s*(?:static|thread_local)\b[^;()]*;", re.M)
PROPERTY = re.compile(r"^\s*@property\b[^;]*;", re.M)


def kept_pointers(rel):
    text = sharit_scan.blanked(sharit_scan.read(rel))
    # Objective-C's `@end` closes a block without a semicolon: make it a statement's end.
    text = text.replace("@end", "   ;")
    seen = {}

    def consider(line, stmt):
        if "(" in stmt.split("=")[0] and not stmt.lstrip().startswith("@property"):
            return  # A function's declaration, not a variable.
        if stmt.startswith(("typedef", "using", "friend", "return", "extern")):
            return
        if re.match(r"^(?:struct|class|union|enum)\s+[\w:]+\s*;$", stmt):
            return  # A forward declaration.
        if not (POINTER.search(stmt) or BY_VALUE.search(stmt)):
            return
        name = NAME.search(stmt)
        key = name.group(1) if name else stmt
        if "%s:%s" % (rel, key) in ACCEPTED:
            return
        if (line - 1, key) in seen or (line + 1, key) in seen:
            return  # The same declaration, found by two of the patterns.
        seen.setdefault((line, key), stmt)

    for line, stmt in declarations(text):
        consider(line, stmt)
    # A static inside a function is kept across calls as well.
    for match in STATIC_LOCAL.finditer(text):
        consider(text.count("\n", 0, match.start()) + 1, " ".join(match.group(0).split()))
    for match in PROPERTY.finditer(text):
        consider(text.count("\n", 0, match.start()) + 1, " ".join(match.group(0).split()))
    return [(line, key, stmt) for (line, key), stmt in sorted(seen.items())]


def scan():
    counted, bench_only = {}, {}
    for rel in sharit_scan.native_files():
        if ALLOWED.search("/" + rel):
            continue
        found = kept_pointers(rel)
        if found:
            (bench_only if sharit_scan.is_bench_only(rel) else counted)[rel] = found
    return counted, bench_only


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--update", action="store_true")
    parser.add_argument("--gate", action="store_true")
    args = parser.parse_args()

    counted, bench_only = scan()
    now = {rel: len(found) for rel, found in counted.items()}
    total = sum(now.values())

    if args.list:
        for rel in sorted(counted):
            for line, _key, stmt in counted[rel]:
                print("%s:%d  %s" % (rel, line, stmt[:150]))

    print("Blender pointers kept by native code: %d in %d files" % (total, len(counted)))
    if bench_only:
        print("(test-only files, not counted: %d)" % sum(len(f) for f in bench_only.values()))

    if args.update:
        BASELINE.write_text(json.dumps(now, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        print("baseline written: %s" % BASELINE.name)
        return 0

    if args.gate:
        if total:
            print("GATE NOT PASSED: none may be left")
            return 1
        print("gate passed")
        return 0

    if not BASELINE.is_file():
        print("no baseline yet (check_pointers.py --update)")
        return 1
    base = json.loads(BASELINE.read_text(encoding="utf-8"))
    worse = []
    for rel, count in sorted(now.items()):
        before = base.get(rel, 0)
        if count > before:
            worse.append("%s: %d, was %d" % (rel, count, before))
    if worse:
        print("MORE THAN THE BASELINE (keep a key from sharit_keys, not a pointer):")
        for line in worse:
            print("  " + line)
        print("(--list shows each place)")
        return 1
    if total < sum(base.values()):
        print("below the baseline (%d): lower it with --update" % sum(base.values()))
    print("ok: nothing above the baseline")
    return 0


if __name__ == "__main__":
    sys.exit(main())
