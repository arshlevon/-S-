#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""
-=S=- (sculpt, 12-24, the user's rule 35) No scroll view of Touch's shows iPadOS's scroll indicator.

UIKit shows it on every scroll view that does not say otherwise, so each one made in the code turns
both off: `[SKScrollCue attachTo:view]` (which also gives it the light at its edges, rule 35c), or
by name where the view has its own cue (`view.showsVerticalScrollIndicator = NO;` and the
horizontal one). The kit's `SKScrollView` attaches its own. This check reads the code and names every scroll view, table,
collection or text view that does not, and every line that turns one on.

It reads declarations with patterns, not a compiler: a scroll view made in an unusual way can
escape it. The bench's walk (`test_no_scroll_indicators`) looks at the views themselves.

  check_scroll_indicators.py    exit 1 when a scroll view shows an indicator
"""

import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import sharit_scan  # noqa: E402

BASES = {"UIScrollView", "UITableView", "UICollectionView", "UITextView"}
CONTROLLERS = {"UITableViewController", "UICollectionViewController"}
QUIET = {"SKScrollView"}  # Turns both off for itself.
BOTH = ("showsVerticalScrollIndicator", "showsHorizontalScrollIndicator")

INTERFACE = re.compile(r"@interface\s+(\w+)\s*:\s*(\w+)")
MADE = re.compile(r"(?:(\w+(?:\.\w+)*)\s*=\s*)?\[\[(\w+)\s+alloc\]")
SHOWN = re.compile(r"shows(?:Vertical|Horizontal)ScrollIndicator\s*=\s*(?:YES|true)|"
                   r"setShows(?:Vertical|Horizontal)ScrollIndicator:\s*(?:YES|true)|"
                   r"\bflashScrollIndicators\b")


def findings(texts):
    """`texts`: path -> the file's text. Every place that shows an indicator, as strings."""
    views, controllers = set(BASES), set(CONTROLLERS)
    quiet = set(QUIET)
    grew = True
    while grew:
        grew = False
        for text in texts.values():
            for name, base in INTERFACE.findall(text):
                for group in (views, controllers, quiet):
                    if base in group and name not in group and name not in quiet:
                        group.add(name)
                        grew = True
    out = []
    for path, text in sorted(texts.items()):
        def line(at):
            return "%s:%d" % (path, text.count("\n", 0, at) + 1)
        for m in SHOWN.finditer("" if sharit_scan.is_bench_only(path) else text):
            out.append("%s turns an indicator on" % line(m.start()))
        for m in MADE.finditer(text):
            name, cls = m.groups()
            if cls not in views or cls in quiet:
                continue
            # Until the next one of the same name is made.
            rest = text[m.end():]
            again = re.search(r"\b%s\s*=\s*\[\[" % re.escape(name), rest) if name else None
            rest = rest[:again.start()] if again else rest
            if name and re.search(r"\[SKScrollCue attachTo:%s\]" % re.escape(name), rest):
                continue
            missing = [p for p in BOTH if not name or
                       not re.search(r"\b%s\.%s\s*=\s*NO\b" % (re.escape(name), p), rest)]
            if missing:
                out.append("%s %s (%s) does not turn off %s" % (
                    line(m.start()), name or "a view without a name", cls, " and ".join(missing)))
        for m in re.finditer(r"@implementation\s+(\w+)\b(?!\s*\()(.*?)\n@end", text, re.S):
            if m.group(1) in controllers:
                view = "self.tableView"
                if "[SKScrollCue attachTo:self.tableView]" in m.group(2):
                    continue
                if any(not re.search(r"%s\.%s\s*=\s*NO\b" % (re.escape(view), p), m.group(2))
                       for p in BOTH) and "self.collectionView.shows" not in m.group(2):
                    out.append("%s %s does not turn them off for its list" % (
                        line(m.start()), m.group(1)))
    return out


def tree():
    return {path: (sharit_scan.ROOT / path).read_text(encoding="utf-8", errors="replace")
            for path in sharit_scan.native_files()}


def main():
    found = findings(tree())
    for each in found:
        print(each)
    print("%d scroll view(s) that can show an indicator" % len(found) if found else
          "ok: no scroll view of ours shows an indicator")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
