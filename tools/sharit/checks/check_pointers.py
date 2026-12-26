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

# Declarations accepted as harmless: "file:place.name" -> the reason. The place is the struct, the
# class or the function() it is in, as --list prints it in brackets; none at file level. -=S=- (usd,
# 12-24) It went by file and name: any `area` kept in a file with one accepted passed.
ACCEPTED = {
    "source/blender/editors/sharit/sharit_screen_frame.cc:SeenEditor.area":
        "SeenEditor (-=S=- usd, 12-24, the master's yes): compared with the addresses in the screen's list now, never read through; taken anew at each reading",
    "source/blender/editors/sharit/sharit_screen_frame.cc:SeenEditor.space":
        "SeenEditor (-=S=- usd, 12-24, the master's yes): compared with the addresses in the screen's list now, never read through; taken anew at each reading",
    "source/blender/editors/sharit/sharit_touch_layout_private.hh:MainView.win":
        "MainView: found now by main_view(C), returned by value and used inside one pass; never stored",
    "source/blender/editors/sharit/sharit_touch_layout_private.hh:MainView.screen":
        "MainView: found now by main_view(C), returned by value and used inside one pass; never stored",
    "source/blender/editors/sharit/sharit_touch_layout_private.hh:MainView.area":
        "MainView: found now by main_view(C), returned by value and used inside one pass; never stored",
    "source/blender/editors/sharit/sharit_touch_layout_private.hh:MainView.region":
        "MainView: found now by main_view(C), returned by value and used inside one pass; never stored",
    "source/blender/editors/sharit/sharit_touch_layout_private.hh:MainView.v3d":
        "MainView: found now by main_view(C), returned by value and used inside one pass; never stored",
    "source/blender/editors/sharit/sharit_touch_layout_private.hh:MainView.scene":
        "MainView: found now by main_view(C), returned by value and used inside one pass; never stored",
    "source/blender/editors/sharit/sharit_panel_bind.hh:Roots.C":
        "Roots (-=S=- 12-06): the context's data made by roots_from_context(C) at the start of one build or refresh pass, passed down by reference and dropped at its end; never kept in a host",
    "source/blender/editors/sharit/sharit_panel_bind.hh:Roots.object":
        "Roots (-=S=- 12-06): the context's data made by roots_from_context(C) at the start of one build or refresh pass, passed down by reference and dropped at its end; never kept in a host",
    # -=S=- (editors, 12-11)
    "source/blender/editors/sharit/sharit_panel_bind.hh:Roots.active_action":
        "Roots (-=S=- 12-06): the context's data made by roots_from_context(C) at the start of one build or refresh pass, passed down by reference and dropped at its end; never kept in a host",
    # -=S=- (interface, 12-14)
    "source/blender/editors/sharit/sharit_panel_bind.hh:Roots.active_node":
        "Roots (-=S=- 12-06): the context's data made by roots_from_context(C) at the start of one build or refresh pass, passed down by reference and dropped at its end; never kept in a host",
    # -=S=- (interface, 12-14)
    "source/blender/editors/sharit/sharit_panel_bind.hh:Roots.active_fcurve":
        "Roots (-=S=- 12-06): the context's data made by roots_from_context(C) at the start of one build or refresh pass, passed down by reference and dropped at its end; never kept in a host",
    # -=S=- (interface, 12-14)
    "source/blender/editors/sharit/sharit_panel_bind.hh:Roots.active_keyframe":
        "Roots (-=S=- 12-06): the context's data made by roots_from_context(C) at the start of one build or refresh pass, passed down by reference and dropped at its end; never kept in a host",
    "source/blender/editors/sharit/sharit_panel_bind.hh:Roots.scene":
        "Roots (-=S=- 12-06): the context's data made by roots_from_context(C) at the start of one build or refresh pass, passed down by reference and dropped at its end; never kept in a host",
    "source/blender/editors/sharit/sharit_panel_bind.hh:Roots.view_layer":
        "Roots (-=S=- 12-06): the context's data made by roots_from_context(C) at the start of one build or refresh pass, passed down by reference and dropped at its end; never kept in a host",
    "source/blender/editors/sharit/sharit_panel_bind.hh:Roots.space":
        "Roots (-=S=- 12-06): the context's data made by roots_from_context(C) at the start of one build or refresh pass, passed down by reference and dropped at its end; never kept in a host",
    "source/blender/editors/sharit/sharit_panel_bind.hh:Roots.pose_bone":
        "Roots (-=S=- 12-06): the context's data made by roots_from_context(C) at the start of one build or refresh pass, passed down by reference and dropped at its end; never kept in a host",
    "source/blender/editors/sharit/sharit_panel_bind.hh:Roots.bone":
        "Roots (-=S=- 12-06): the context's data made by roots_from_context(C) at the start of one build or refresh pass, passed down by reference and dropped at its end; never kept in a host",
    "source/blender/editors/sharit/sharit_panel_bind.hh:Roots.edit_bone":
        "Roots (-=S=- 12-06): the context's data made by roots_from_context(C) at the start of one build or refresh pass, passed down by reference and dropped at its end; never kept in a host",
    "source/blender/editors/sharit/sharit_panel_bind.hh:Roots.armature":
        "Roots (-=S=- 12-06): the context's data made by roots_from_context(C) at the start of one build or refresh pass, passed down by reference and dropped at its end; never kept in a host",
    "source/blender/editors/sharit/sharit_panel_bind.hh:Roots.collection":
        "Roots (-=S=- 12-06): the context's data made by roots_from_context(C) at the start of one build or refresh pass, passed down by reference and dropped at its end; never kept in a host",
    "source/blender/editors/sharit/sharit_panel_bind.hh:Roots.texture":
        "Roots (-=S=- 12-06): the context's data made by roots_from_context(C) at the start of one build or refresh pass, passed down by reference and dropped at its end; never kept in a host",
    "source/blender/editors/sharit/sharit_panel_bind.hh:Roots.texture_slot":
        "Roots (-=S=- 12-06): the context's data made by roots_from_context(C) at the start of one build or refresh pass, passed down by reference and dropped at its end; never kept in a host",
    "source/blender/editors/sharit/sharit_panel_bind.hh:Roots.texture_user":
        "Roots (-=S=- 12-06): the context's data made by roots_from_context(C) at the start of one build or refresh pass, passed down by reference and dropped at its end; never kept in a host",
    "source/blender/editors/sharit/sharit_panel_bind.hh:Roots.node":
        "Roots (-=S=- 12-06): the context's data made by roots_from_context(C) at the start of one build or refresh pass, passed down by reference and dropped at its end; never kept in a host",
    "source/blender/editors/sharit/sharit_panel_bind.hh:Roots.tree":
        "Roots (-=S=- 12-06): the context's data made by roots_from_context(C) at the start of one build or refresh pass, passed down by reference and dropped at its end; never kept in a host",
    "source/blender/editors/sharit/sharit_panel_bind.hh:Roots.workspace":
        "Roots (-=S=- 12-06): the context's data made by roots_from_context(C) at the start of one build or refresh pass, passed down by reference and dropped at its end; never kept in a host",
    "source/blender/editors/sharit/sharit_panel_bind.hh:Roots.window":
        "Roots (-=S=- 12-06): the context's data made by roots_from_context(C) at the start of one build or refresh pass, passed down by reference and dropped at its end; never kept in a host",
    "source/blender/editors/sharit/sharit_panel_bind.hh:Roots.main_space":
        "Roots (-=S=- 12-06): the context's data made by roots_from_context(C) at the start of one build or refresh pass, passed down by reference and dropped at its end; never kept in a host",
    "source/blender/editors/sharit/sharit_panel_bind.hh:Roots.preferences":
        "Roots (-=S=- 12-06): the context's data made by roots_from_context(C) at the start of one build or refresh pass, passed down by reference and dropped at its end; never kept in a host",
    "source/blender/editors/sharit/sharit_panel_bind.hh:Roots.pose_object":
        "Roots (-=S=- 12-06): the context's data made by roots_from_context(C) at the start of one build or refresh pass, passed down by reference and dropped at its end; never kept in a host",
    "source/blender/editors/sharit/sharit_panel_bind.hh:Roots.cloth_modifier":
        "Roots (-=S=- 12-06): the context's data made by roots_from_context(C) at the start of one build or refresh pass, passed down by reference and dropped at its end; never kept in a host",
    "source/blender/editors/sharit/sharit_panel_bind.hh:Roots.soft_body_modifier":
        "Roots (-=S=- 12-06): the context's data made by roots_from_context(C) at the start of one build or refresh pass, passed down by reference and dropped at its end; never kept in a host",
    "source/blender/editors/sharit/sharit_panel_bind.hh:Roots.collision_modifier":
        "Roots (-=S=- 12-06): the context's data made by roots_from_context(C) at the start of one build or refresh pass, passed down by reference and dropped at its end; never kept in a host",
    "source/blender/editors/sharit/sharit_panel_bind.hh:Roots.fluid_modifier":
        "Roots (-=S=- 12-06): the context's data made by roots_from_context(C) at the start of one build or refresh pass, passed down by reference and dropped at its end; never kept in a host",
    "source/blender/editors/sharit/sharit_panel_bind.hh:Roots.dynamic_paint_modifier":
        "Roots (-=S=- 12-06): the context's data made by roots_from_context(C) at the start of one build or refresh pass, passed down by reference and dropped at its end; never kept in a host",
    "source/blender/editors/sharit/sharit_panel_bind.hh:Roots.nodes_modifier":
        "Roots (-=S=- 12-06): the context's data made by roots_from_context(C) at the start of one build or refresh pass, passed down by reference and dropped at its end; never kept in a host",
    "source/blender/editors/sharit/sharit_panel_bind.hh:Roots.tool_props":
        "Roots (-=S=- 12-06): the context's data made by roots_from_context(C) at the start of one build or refresh pass, passed down by reference and dropped at its end; never kept in a host",
    "source/blender/editors/sharit/sharit_panel_bind.hh:Binding.ptr":
        "Binding: kept in a row between refreshes, but each refresh first finds it again from its key (binding_rebind, F2 piece 2) and every action resolves the key in the door; an unkeyed one (no path from a data-block) is guarded by the host's signature, which builds the rows again first",
    "source/blender/editors/sharit/sharit_panel_bind.hh:RnaResolver.data_":
        "RnaResolver: made on the stack for one evaluation of a condition inside one pass, never stored",
    "source/blender/editors/sharit/sharit_panel_bind.cc:root_pointer().modifiers":
        "A table of member pointers into Roots (which Roots field holds which physics modifier), no Blender pointer: the checker reads the type name",
    "source/blender/editors/sharit/sharit_panels.mm:g_override.ptr":
        "g_override: the property an operator runs on, set right before the call inside one door action and cleared (pointer too) right after it",
    "source/blender/editors/sharit/sharit_panels.mm:VisibleSection.data":
        "VisibleSection: the refresh's list of visible sections, a local of one refresh pass; never stored in the host",
    "source/blender/editors/sharit/sharit_panels.mm:ListRowState.data_unkeyed":
        "ListRowState: only for runtime data Blender makes no path to (a key is used whenever one can be made); guarded as an unkeyed Binding: the host's signature builds the rows again before a refresh reads it",
    "source/blender/editors/sharit/sharit_asset_shelf.mm:g_source":
        "SourceScope: the shelf a view reads or edits, set by a scope for the length of one read or edit inside one pass and put back as it ends (ShelfEditScope finds the popover's shelf again when the edit runs)",
    "source/blender/editors/sharit/sharit_asset_shelf.mm:SourceScope.prev":
        "SourceScope: the shelf before the scope, put back as the scope ends (one pass)",
    "source/blender/editors/sharit/sharit_asset_shelf.mm:MainShelfView.win":
        "MainShelfView: found by main_shelf_view(C), returned by value and used inside one pass; never stored",
    "source/blender/editors/sharit/sharit_asset_shelf.mm:MainShelfView.area":
        "MainShelfView: found by main_shelf_view(C), returned by value and used inside one pass; never stored",
    "source/blender/editors/sharit/sharit_asset_shelf.mm:MainShelfView.region":
        "MainShelfView: found by main_shelf_view(C), returned by value and used inside one pass; never stored",
    "source/blender/editors/sharit/sharit_asset_shelf.mm:MainShelfView.shelf":
        "MainShelfView: found by main_shelf_view(C), returned by value and used inside one pass; never stored",
    "source/blender/editors/sharit/sharit_files.mm:Pending.op":
        "Pending: the file selector's operator as an identity only, looked up among the windows' file-select handlers before every use (op_alive) and never read before; a new selector always passes through fileselect_native, which replaces it, so a reused address is never answered",
    "source/blender/editors/sharit/sharit_files.mm:g_native_ops":
        "Identities only (op_alive before every use; prune() drops the ones no longer waiting), never read through",
    "source/blender/windowmanager/intern/wm_sharit_frame.cc:g_frame.C":
        "g_frame: the frame being drawn, set as it starts and cleared as it ends (frame_paint_cursors runs inside it)",
    "source/blender/windowmanager/intern/wm_sharit_frame.cc:g_frame.win":
        "g_frame: the frame being drawn, set as it starts and cleared as it ends",
    "source/blender/windowmanager/intern/wm_sharit_frame.cc:g_frame.area":
        "g_frame: the frame being drawn, set as it starts and cleared as it ends",
    "source/blender/windowmanager/intern/wm_sharit_frame.cc:g_frame.region":
        "g_frame: the frame being drawn, set as it starts and cleared as it ends",
    "source/blender/windowmanager/intern/wm_sharit_frame.cc:g_last_sharit_region":
        "Identity only: compared with the regions of the live window found again by its id (frame_input_begin walks wm->windows, then the screen's areas), never read through",
    "source/blender/editors/sharit/sharit_curve_bind.mm:ProfileSource.profile_ptr_":
        "ProfileSource: made by curve_source_for for one read or write inside one pass (the panels' curve rows keep no source since 12-06: each refresh and write makes one from the row's binding found again by its key), never kept",
    "source/blender/editors/sharit/sharit_curve_bind.mm:MappingSource.mapping_ptr_":
        "MappingSource: made for one read or write inside one pass, as ProfileSource, never kept",
    "source/blender/editors/sharit/sharit_view_text.mm:g_capturing":
        "The region whose text Blender draws now: set as its draw begins and cleared as it ends (main thread, inside the draw)",
    "source/blender/editors/sharit/sharit_view_text.mm:g_region":
        "Identity only: compared with the region being drawn, never read through",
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


def scope_name(head, holds):
    """-=S=- (usd, 12-24) What a brace opens: a struct's or class's name, an Objective-C class's,
    a function's or method's with "()". Empty for a namespace and `extern "C"`."""
    head = " ".join(head.split())
    if holds:
        found = re.search(r"@(?:interface|implementation)\s+(\w+)[^@]*$", head)
        if not found:
            found = re.search(
                r"\b(?:struct|class|union)\s+(?:alignas\([^)]*\)\s*)?([\w:]+)[^;]*$", head)
        return found.group(1) if found else ""
    method = re.search(r"(?:^|\s)[-+]\s*\([^)]*\)\s*(\w+)[^;]*$", head)
    if method:
        return method.group(1) + "()"
    function = re.search(r"([\w:~]+)\s*\(", head)
    return function.group(1) + "()" if function else ""


def variable_after(text, opened):
    """-=S=- (usd, 12-24) The variable a nameless struct is the type of: `struct {...} g_frame;`."""
    depth = 0
    for i in range(opened, len(text)):
        depth += (text[i] == "{") - (text[i] == "}")
        if depth == 0:
            found = re.match(r"\}\s*(\w+)", text[i:i + 200])
            return found.group(1) if found else "(nameless)"
    return "(nameless)"


def scope_at(text, offset):
    """-=S=- (usd, 12-24) The scope around `offset`: the structs' and classes' names, and the
    outermost function's; what is inside a function's body is the function's."""
    stack = []
    start = 0
    for i in range(offset):
        ch = text[i]
        if ch == "{":
            head = text[start:i]
            holds = bool(SCOPE_OPEN.search(head) or OBJC_VARS.search(head))
            code = any(not h for h, _name in stack)
            name = "" if code else scope_name(head, holds)
            if not code and not name and re.search(r"\b(?:struct|class|union)\s*$", head):
                name = variable_after(text, i)
            stack.append((holds, name))
            start = i + 1
        elif ch == "}":
            if stack:
                stack.pop()
            start = i + 1
        elif ch == ";":
            start = i + 1
    return ".".join(name for _holds, name in stack if name)


def declarations(text):
    """Yield (offset, line number, statement) for every statement that is outside any function
    body: at file level, in a namespace, in a struct or class, or in an Objective-C variable
    block. The offset is the statement's end."""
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
                yield i, stmt_line + stmt[:lead].count("\n"), " ".join(stmt.split())
            start = i + 1
            stmt_line = line
        i += 1


STATIC_LOCAL = re.compile(r"^\s*(?:static|thread_local)\b[^;()]*;", re.M)
PROPERTY = re.compile(r"^\s*@property\b[^;]*;", re.M)


def kept_pointers(rel, accepted=None):
    accepted = ACCEPTED if accepted is None else accepted
    text = sharit_scan.blanked(sharit_scan.read(rel))
    # Objective-C's `@end` closes a block without a semicolon: make it a statement's end.
    text = text.replace("@end", "   ;")
    seen = {}

    def consider(offset, line, stmt):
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
        if (line - 1, key) in seen or (line + 1, key) in seen or (line, key) in seen:
            return  # The same declaration, found by two of the patterns.
        place = ".".join(filter(None, (scope_at(text, offset), key)))
        if "%s:%s" % (rel, place) in accepted:
            return
        seen[(line, key)] = (place, stmt)

    for offset, line, stmt in declarations(text):
        consider(offset, line, stmt)
    # A static inside a function is kept across calls as well.
    for match in STATIC_LOCAL.finditer(text):
        consider(match.end() - 1, text.count("\n", 0, match.start()) + 1,
                 " ".join(match.group(0).split()))
    for match in PROPERTY.finditer(text):
        consider(match.end() - 1, text.count("\n", 0, match.start()) + 1,
                 " ".join(match.group(0).split()))
    return [(line, place, stmt) for (line, _key), (place, stmt) in sorted(seen.items())]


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
            for line, place, stmt in counted[rel]:
                print("%s:%d  [%s]  %s" % (rel, line, place, stmt[:150]))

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
