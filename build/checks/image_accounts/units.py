"""systemd unit checks: enablement, presets, the adb and UART debug pairs, unit file rules."""

import fnmatch
import re

from .constants import (
    ADB_DROPIN_NAME,
    ADB_FLAG,
    ADB_UNIT,
    BIND_UNIT,
    ENABLE_DIRS,
    PATHS,
    PRESET_DIRS,
    PRESET_DISABLED,
    PRESET_FILE,
    REQUIRED_UNITS,
    SERIAL_GETTY_TEMPLATES,
    SYSTEMD_UNIT_DIRS,
    UART_FLAG,
    UART_TTY,
    UART_UNIT_TEMPLATE,
    USB_ROLE_DROPIN,
    USB_ROLE_UNIT,
)
from .sshd import active_lines


def read_flags(tree, report):
    text = tree.text(PATHS["build_flags"])
    if text is None:
        report.fail("flags", "%s is missing" % PATHS["build_flags"])
        return {UART_FLAG: False, ADB_FLAG: False}
    values = {}
    for line in active_lines(text):
        key, sep, value = line.partition("=")
        if sep:
            values[key.strip()] = value.strip().strip("\"'")
    return {flag: values.get(flag) == "1" for flag in (UART_FLAG, ADB_FLAG)}


def serial_getty_files(tree):
    found = []
    for directory in SYSTEMD_UNIT_DIRS:
        for name in tree.listdir(directory):
            base = name[:-2] if name.endswith(".d") else name
            if not fnmatch.fnmatchcase(base, "serial-getty@*.service"):
                continue
            path = directory + "/" + name
            if tree.kind(path) == "dir":
                found.extend(path + "/" + n for n in tree.listdir(path) if n.endswith(".conf"))
            else:
                found.append(path)
    return found


def check_side_doors(tree, report):
    # Rules 8 and 9. The legacy marker has no producer or reader left and must not ship in any
    # build; the persisted settings file is created on the device at first boot, never baked.
    if tree.lexists(PATHS["usb_debugging_gate"]):
        report.fail(
            "adb",
            "%s exists; the marker has no producer any more and must not ship in any build"
            % PATHS["usb_debugging_gate"],
        )
    if tree.lexists(PATHS["device_settings_file"]):
        report.fail(
            "device-settings",
            "%s is baked into the image; it is created at first boot" % PATHS["device_settings_file"],
        )


def find_dropin(tree, unit_name, dropin_name):
    for directory in SYSTEMD_UNIT_DIRS:
        path = "%s/%s.d/%s" % (directory, unit_name, dropin_name)
        if tree.exists(path):
            return path
    return None


def enabled_links(tree, unit_glob):
    """Paths of every enablement link (*.wants or *.requires entry) whose name matches unit_glob."""
    found = []
    for directory in ENABLE_DIRS:
        for sub in tree.listdir(directory):
            if not (sub.endswith(".wants") or sub.endswith(".requires")):
                continue
            for name in tree.listdir(directory + "/" + sub):
                if fnmatch.fnmatchcase(name, unit_glob):
                    found.append("%s/%s/%s" % (directory, sub, name))
    return found


def fail_if_enabled(tree, report, check, unit_glob, label, reason="it must ship disabled"):
    for link in enabled_links(tree, unit_glob):
        report.fail(check, "%s is enabled (%s); %s" % (label, link, reason))


def check_adb_pair(tree, report):
    """android-tools-adbd.service / thing-revived-usb-bind.service (plan 7.2 rules 1 and 3).

    Both units must always ship and NEITHER may be enabled anywhere; the adbd drop-in and the
    bind unit must each carry the other's name in Conflicts= and neither may gate on
    /etc/usb-debugging-enabled (a Condition there would make a runtime `systemctl start` a silent
    no-op, and the marker is gone).
    """
    adb_path = find_unit(tree, ADB_UNIT)
    bind_path = find_unit(tree, BIND_UNIT)
    if adb_path is None:
        report.fail("adb-pair", "%s is not installed" % ADB_UNIT)
    if bind_path is None:
        report.fail("adb-pair", "%s is not installed" % BIND_UNIT)
    if adb_path is None or bind_path is None:
        return

    bind_unit = parse_unit(tree.text(bind_path) or "")
    if "superbird-usb-gadget.service" not in unit_words(bind_unit, "Unit", "Requires"):
        report.fail("adb-pair", "%s lacks Requires=superbird-usb-gadget.service" % BIND_UNIT)
    for ordering in ("superbird-usb-gadget.service", "superbird-usb-role.service"):
        if ordering not in unit_words(bind_unit, "Unit", "After"):
            report.fail("adb-pair", "%s lacks After=%s" % (BIND_UNIT, ordering))
    if ADB_UNIT not in unit_words(bind_unit, "Unit", "Conflicts"):
        report.fail("adb-pair", "%s has no Conflicts=%s" % (BIND_UNIT, ADB_UNIT))
    if any(PATHS["usb_debugging_gate"] in c for c in bind_unit.get("Unit", {}).get("ConditionPathExists", [])):
        report.fail(
            "adb-pair", "%s has a ConditionPathExists on %s" % (BIND_UNIT, PATHS["usb_debugging_gate"])
        )

    dropin_label = "%s.d/%s" % (ADB_UNIT, ADB_DROPIN_NAME)
    dropin_path = find_dropin(tree, ADB_UNIT, ADB_DROPIN_NAME)
    if dropin_path is None:
        report.fail("adb-pair", "%s is not installed" % dropin_label)
    else:
        dropin = parse_unit(tree.text(dropin_path) or "")
        if BIND_UNIT not in unit_words(dropin, "Unit", "Conflicts"):
            report.fail("adb-pair", "%s has no Conflicts=%s" % (dropin_label, BIND_UNIT))
        if any(PATHS["usb_debugging_gate"] in c for c in dropin.get("Unit", {}).get("ConditionPathExists", [])):
            report.fail(
                "adb-pair", "%s has a ConditionPathExists on %s" % (dropin_label, PATHS["usb_debugging_gate"])
            )
        if "" not in dropin.get("Unit", {}).get("ConditionPathExists", []):
            report.fail("adb-pair", "%s does not reset ConditionPathExists=" % dropin_label)
        # BusyBox `ln -sf` on an existing symlink to a directory creates the link INSIDE the
        # configfs function dir and fails with EPERM, so adbd never starts at boot.
        for line in _exec_lines(dropin, ("ExecStartPre",)):
            if re.search(r"\bln\s+-[a-zA-Z]*f", line) and "ffs.adb" in line:
                report.fail(
                    "adb-pair",
                    "%s relinks ffs.adb with ln -f; BusyBox follows the existing link and fails (use a guarded ln -s)" % dropin_label,
                )

    fail_if_enabled(tree, report, "adb-pair", ADB_UNIT, ADB_UNIT)
    fail_if_enabled(tree, report, "adb-pair", BIND_UNIT, BIND_UNIT)


def check_preset(tree, report):
    """The image must ship an early-sorting systemd preset disabling adbd, usb-bind and uart-root.

    `systemctl preset-all` runs in the rootfs post-process AFTER the image recipe's own steps and
    enables whatever the package presets (98-<pkg>.preset, from SYSTEMD_AUTO_ENABLE) say; adbd's
    [Install] WantedBy=basic.target then lands in basic.target.wants. The first matching preset
    line wins and files are read in name order, so 00-thing-revived.preset keeps all three off.
    """
    path = next((d + "/" + PRESET_FILE for d in PRESET_DIRS if tree.exists(d + "/" + PRESET_FILE)), None)
    if path is None:
        report.fail("preset", "%s is not installed under %s" % (PRESET_FILE, " or ".join(PRESET_DIRS)))
        return
    lines = [ln.split() for ln in active_lines(tree.text(path) or "")]
    for unit in PRESET_DISABLED:
        if ["disable", unit] not in lines:
            report.fail("preset", "%s lacks 'disable %s'" % (path, unit))
        if ["enable", unit] in lines:
            report.fail("preset", "%s enables %s" % (path, unit))


def check_uart_pair(tree, report):
    """serial-getty@.service / thing-revived-uart-root@.service (plan 7.2 rule 2).

    The shared serial-getty@ template (and any per-instance override) must never carry an
    autologin, in every build; the templated root console unit must always ship, fully
    resolved (no leftover @@..@@ placeholder) and Conflicts=serial-getty@%i.service; no
    thing-revived-uart-root instance may be enabled; the stock getty for ttyAML0 may be enabled
    or not (upstream ships its link, the getty generator starts it anyway, spike P0.9, and it is
    never masked); and /etc/securetty must
    list ttyAML0 on every build, since the UART setting needs root login permitted there.
    """
    for path in serial_getty_files(tree):
        for line in active_lines(tree.text(path) or ""):
            if line.startswith("ExecStart") and re.search(r"(--autologin|\s-a)\s*\S", line):
                report.fail(
                    "uart-pair",
                    "autologin in %s; the shared serial-getty template must stay untouched in every build" % path,
                )
    if not any(tree.exists(d + "/" + t) for d in SYSTEMD_UNIT_DIRS for t in SERIAL_GETTY_TEMPLATES):
        report.warn("uart-pair", "no serial-getty@.service template found")

    template_path = find_unit(tree, UART_UNIT_TEMPLATE)
    if template_path is None:
        report.fail("uart-pair", "%s is not installed" % UART_UNIT_TEMPLATE)
    else:
        uart_unit = parse_unit(tree.text(template_path) or "")
        exec_starts = uart_unit.get("Service", {}).get("ExecStart", [])
        if any("@@" in v for v in exec_starts):
            report.fail(
                "uart-pair", "%s still has an unresolved @@..@@ placeholder in ExecStart" % UART_UNIT_TEMPLATE
            )
        if not any(re.search(r"--autologin\s+root\b", v) for v in exec_starts):
            report.fail("uart-pair", "%s ExecStart lacks --autologin root" % UART_UNIT_TEMPLATE)
        if "serial-getty@%i.service" not in unit_words(uart_unit, "Unit", "Conflicts"):
            report.fail("uart-pair", "%s has no Conflicts=serial-getty@%%i.service" % UART_UNIT_TEMPLATE)

    fail_if_enabled(tree, report, "uart-pair", "thing-revived-uart-root@*.service", "a thing-revived-uart-root instance")

    securetty = tree.text(PATHS["securetty"])
    if securetty is None:
        report.fail("securetty", "%s is missing, expected to list %s" % (PATHS["securetty"], UART_TTY))
    elif UART_TTY not in list(active_lines(securetty)):
        report.fail("securetty", "%s does not list %s" % (PATHS["securetty"], UART_TTY))


def parse_unit(text):
    """Return {section: {key: [values]}}."""
    unit = {}
    section = None
    for line in active_lines(text):
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1]
            unit.setdefault(section, {})
        elif section is not None and "=" in line:
            key, _, value = line.partition("=")
            unit[section].setdefault(key.strip(), []).append(value.strip())
    return unit


def unit_words(unit, section, key):
    return [w for v in unit.get(section, {}).get(key, []) for w in v.split()]


def find_unit(tree, name):
    for directory in SYSTEMD_UNIT_DIRS:
        path = directory + "/" + name
        if tree.exists(path):
            return path
    return None


def check_units(tree, report):
    for name, want in REQUIRED_UNITS.items():
        path = find_unit(tree, name)
        if path is None:
            report.fail("units", "%s is not installed" % name)
            continue
        unit = parse_unit(tree.text(path) or "")
        target = want.get("wanted_by")
        if target:
            if target not in unit_words(unit, "Install", "WantedBy"):
                report.fail("units", "%s has no [Install] WantedBy=%s" % (name, target))
            if not any(tree.lexists("%s/%s.wants/%s" % (d, target, name)) for d in ENABLE_DIRS):
                report.fail("units", "%s is not enabled (no %s.wants symlink)" % (name, target))
        for requirement in want.get("requires", []):
            if requirement not in unit_words(unit, "Unit", "Requires"):
                report.fail("units", "%s lacks Requires=%s" % (name, requirement))
        for ordering in want.get("after", []):
            if ordering not in unit_words(unit, "Unit", "After"):
                report.fail("units", "%s lacks After=%s" % (name, ordering))
        for condition in want.get("condition", []):
            if condition not in unit.get("Unit", {}).get("ConditionPathExists", []):
                report.fail("units", "%s lacks ConditionPathExists=%s" % (name, condition))
        if "user" in want and unit.get("Service", {}).get("User", [None])[0] != want["user"]:
            report.fail("units", "%s does not run with User=%s" % (name, want["user"]))
    for directory in SYSTEMD_UNIT_DIRS:
        for name in tree.listdir(directory):
            if name.startswith("thing-revived-") and name.endswith(".service"):
                unit = parse_unit(tree.text(directory + "/" + name) or "")
                if "Requisite" in unit.get("Unit", {}):
                    report.fail("units", "%s uses Requisite= (use Requires=)" % name)


def check_usb_role_default(tree, report):
    """The USB port boots device unless boot-role says host, and nothing else decides it.

    boot-role is a mirror of the persisted Mode written by unit A (plan 4.5); the legacy
    /etc/usb-debugging-enabled branch is gone.
    """
    for directory in SYSTEMD_UNIT_DIRS:
        path = "%s/%s/%s" % (directory, USB_ROLE_UNIT + ".d", USB_ROLE_DROPIN)
        if tree.exists(path):
            break
    else:
        report.fail("usb-role", "%s drop-in is not installed" % USB_ROLE_DROPIN)
        return
    unit = parse_unit(tree.text(path) or "")
    # An empty ExecStart= resets the stock one; the last non-empty value is the effective command.
    commands = [v for v in unit.get("Service", {}).get("ExecStart", []) if v]
    command = commands[-1] if commands else ""
    if "to-device" not in command or "to-host --no-revert" not in command:
        report.fail("usb-role", "%s ExecStart lacks to-device and to-host --no-revert" % USB_ROLE_DROPIN)
    elif "|| echo device" not in command or '= "host"' not in command or "boot-role" not in command:
        report.fail("usb-role", "%s does not default to device unless boot-role is host" % USB_ROLE_DROPIN)
    if "usb-debugging-enabled" in command:
        report.fail(
            "usb-role",
            "%s ExecStart still reads /etc/usb-debugging-enabled; it must read only boot-role" % USB_ROLE_DROPIN,
        )
    if "ConditionPathExists" not in unit.get("Unit", {}) or any(
        unit["Unit"]["ConditionPathExists"]
    ):
        report.fail("usb-role", "%s does not reset ConditionPathExists=" % USB_ROLE_DROPIN)


def _exec_lines(unit, keys=("ExecStart", "ExecStartPre", "ExecStartPost", "ExecStopPost")):
    return [v for k in keys for v in unit.get("Service", {}).get(k, [])]
