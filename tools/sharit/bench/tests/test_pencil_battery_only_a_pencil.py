# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- reads the Apple Pencil's battery and connects to nothing else (sculpt 12-21, after the
iPad's log: the spike's check had connected to earphones).

On the iPad (`GHOST_PencilBatteryIOS.mm`) a peripheral is connected to only when the system has
connected it already, it offers the Battery Service, and its name is an Apple Pencil's. The Mac
has no Pencil and no such peripherals, so the bench asks the name rule directly
(`bench.pencil_battery_accepts`). That the iPad lists nothing else and that the earphones are no
longer connected to, only the iPad's own run can show.

The Bluetooth question (Info.plist) says what it is for in the user's terms."""

import os
import plistlib

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))


def test_pencil_battery_connects_only_to_an_apple_pencil(b):
    """Apple Pencil names are taken; earphones, keyboards, other styluses and look-alikes not."""
    b.reset("TOUCH")
    names = {
        "Apple Pencil": True,
        "Apple Pencil Pro": True,
        "Apple Pencil (USB-C)": True,
        "apple pencil pro": True,
        "  Apple Pencil Pro ": True,
        "Wireless Earbuds": False,
        "Magic Keyboard": False,
        "Pencil": False,
        "Logitech Crayon Pencil": False,
        "Apple Pencils Case": False,
        "My Apple Pencil": False,
        "": False,
    }
    got = b.pencil_battery_accepts(list(names))
    wrong = [(n, want, g) for (n, want), g in zip(names.items(), got) if g is not want]
    assert not wrong, wrong


def test_pencil_battery_bluetooth_question_names_the_pencil(b):
    """The Bluetooth question the iPad app ships says it reads the Apple Pencil's battery level
    (and still names the Switch 2 controllers, the other use). Read from the source plist: the
    iPad build configures it each time (`ipad_build_sign.sh`), the bench's build only when a
    CMakeLists changes, so the bench's packaged copy can be older."""
    with open(os.path.join(REPO, "release", "ios", "Blender.app", "Info.plist"), "rb") as f:
        text = plistlib.load(f)["NSBluetoothAlwaysUsageDescription"]
    assert "Apple Pencil" in text and "battery level" in text, text
    assert "Switch 2" in text, text
