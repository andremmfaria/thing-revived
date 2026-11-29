"""Device settings boot units, ssh gate, seed file, /etc overlay and data guard checks."""

import json
import re

from .constants import (
    B_FORBIDDEN_BEFORE,
    B_FORBIDDEN_BEFORE_PREFIXES,
    DATA_GUARD_BEFORE,
    DATA_GUARD_SCRIPT,
    DATA_GUARD_UNIT,
    DEVICE_UNIT_A,
    DEVICE_UNIT_B,
    DEVICE_UNIT_F,
    ETC_DIR_MODES,
    ETC_MOUNT_SCRIPT,
    ETC_UPPER_BASE,
    EXEC_A,
    EXEC_F,
    PATHS,
    RAW_ONFAILURE_FRAGMENTS,
    SEED_ID_RE,
    SEED_VERSION,
    SSH_GATE_DROPIN,
    SSH_GATE_EXPECTED,
    SSH_SERVICE,
    SSH_SOCKET,
)
from .sshd import active_lines
from .units import (
    _exec_lines,
    enabled_links,
    fail_if_enabled,
    find_dropin,
    find_unit,
    parse_unit,
    unit_words,
)


def _script_chmod_modes(text):
    """Map each chmod target word of a shell script to the list of modes it is given."""
    modes = {}
    for line in active_lines(text):
        for command in re.split(r"[;&|]+|&&|\|\|", line):
            words = command.split()
            if len(words) >= 3 and words[0] == "chmod" and re.fullmatch(r"0?[0-7]{3,4}", words[1]):
                mode = words[1].zfill(4)
                for target in words[2:]:
                    modes.setdefault(target.strip("\"'"), []).append(mode)
    return modes


def check_etc_overlay_modes(tree, report):
    """The /etc overlay upper dir must be 0755, its parent and work dir 0700 (mode of /etc)."""
    text = tree.text(ETC_MOUNT_SCRIPT)
    if text is None:
        report.fail("etc-overlay", "%s is missing" % ETC_MOUNT_SCRIPT)
        return
    modes = _script_chmod_modes(text)
    for label, sub, want in ETC_DIR_MODES:
        names = ["$UPPER_BASE/" + sub, "${UPPER_BASE}/" + sub] if sub else ["$UPPER_BASE", "${UPPER_BASE}"]
        if not sub:
            names.append("/var/lib/thing-revived")
        else:
            names.append(ETC_UPPER_BASE + "/" + sub)
        got = [m for n in names for m in modes.get(n, [])]
        if not got:
            report.fail("etc-overlay", "%s does not chmod the %s to %s" % (ETC_MOUNT_SCRIPT, label, want))
        elif any(m != want for m in got):
            report.fail(
                "etc-overlay",
                "%s sets the %s to %s, expected %s"
                % (ETC_MOUNT_SCRIPT, label, " and ".join(sorted(set(got))), want),
            )


def check_device_apply(tree, report):
    """Units A, B and F of the boot apply (plan 7.2 rules 4 and 5).

    Unit A and B existence and enablement are in REQUIRED_UNITS; this adds the structural rules.
    The property that the early path never spawns systemctl lives in the binary (layering.rs and
    boot_apply.rs); the unit text check below does not claim to prove it.
    """
    a_path = find_unit(tree, DEVICE_UNIT_A)
    if a_path is not None:
        unit = parse_unit(tree.text(a_path) or "")
        if [v.lower() for v in unit.get("Unit", {}).get("DefaultDependencies", [])] != ["no"]:
            report.fail("device-apply", "%s lacks DefaultDependencies=no" % DEVICE_UNIT_A)
        before = unit_words(unit, "Unit", "Before")
        for needed in ("superbird-usb-role.service", "sysinit.target"):
            if needed not in before:
                report.fail("device-apply", "%s lacks Before=%s" % (DEVICE_UNIT_A, needed))
        if SSH_SOCKET in before:
            report.fail(
                "device-apply",
                "%s has Before=%s; the ordering lives in the socket drop-in" % (DEVICE_UNIT_A, SSH_SOCKET),
            )
        if unit.get("Service", {}).get("ExecStart", []) != [EXEC_A]:
            report.fail("device-apply", "%s ExecStart is not exactly '%s'" % (DEVICE_UNIT_A, EXEC_A))
        if any("systemctl" in v for v in _exec_lines(unit)):
            report.fail("device-apply", "%s runs systemctl from an Exec line" % DEVICE_UNIT_A)

    b_path = find_unit(tree, DEVICE_UNIT_B)
    if b_path is not None:
        unit = parse_unit(tree.text(b_path) or "")
        if DEVICE_UNIT_F not in unit_words(unit, "Unit", "OnFailure"):
            report.fail("device-apply", "%s lacks OnFailure=%s" % (DEVICE_UNIT_B, DEVICE_UNIT_F))
        for word in unit_words(unit, "Unit", "OnFailure"):
            if any(fragment in word for fragment in RAW_ONFAILURE_FRAGMENTS):
                report.fail("device-apply", "%s OnFailure= names the raw unit %s" % (DEVICE_UNIT_B, word))
        for word in unit_words(unit, "Unit", "Before"):
            if word in B_FORBIDDEN_BEFORE or any(word.startswith(p) for p in B_FORBIDDEN_BEFORE_PREFIXES):
                report.fail(
                    "device-apply",
                    "%s has Before=%s; it starts that unit, so the edge would deadlock" % (DEVICE_UNIT_B, word),
                )

    f_path = find_unit(tree, DEVICE_UNIT_F)
    if f_path is None:
        report.fail("device-apply", "%s is not installed" % DEVICE_UNIT_F)
    else:
        unit = parse_unit(tree.text(f_path) or "")
        if "Before" in unit.get("Unit", {}):
            report.fail("device-apply", "%s has a Before= line" % DEVICE_UNIT_F)
        if "Install" in unit:
            report.fail("device-apply", "%s has an [Install] section; only OnFailure= starts it" % DEVICE_UNIT_F)
        if unit.get("Service", {}).get("ExecStart", []) != [EXEC_F]:
            report.fail("device-apply", "%s ExecStart is not exactly '%s'" % (DEVICE_UNIT_F, EXEC_F))
        for word in unit_words(unit, "Unit", "OnFailure"):
            if any(fragment in word for fragment in RAW_ONFAILURE_FRAGMENTS):
                report.fail("device-apply", "%s OnFailure= names the raw unit %s" % (DEVICE_UNIT_F, word))


def check_ssh_gate(tree, report):
    """sshd.socket stays enabled and carries the ssh gate drop-in (plan 7.2 rule 6)."""
    if find_unit(tree, SSH_SOCKET) is None:
        report.fail("ssh-gate", "%s is not installed" % SSH_SOCKET)
    elif not enabled_links(tree, SSH_SOCKET):
        report.fail("ssh-gate", "%s is not enabled" % SSH_SOCKET)
    dropin_label = "%s.d/%s" % (SSH_SOCKET, SSH_GATE_DROPIN)
    dropin_path = find_dropin(tree, SSH_SOCKET, SSH_GATE_DROPIN)
    if dropin_path is None:
        report.fail("ssh-gate", "%s is not installed" % dropin_label)
    elif parse_unit(tree.text(dropin_path) or "") != SSH_GATE_EXPECTED:
        report.fail(
            "ssh-gate",
            "%s must contain exactly After=%s and ConditionPathExists=%s"
            % (
                dropin_label,
                SSH_GATE_EXPECTED["Unit"]["After"][0],
                SSH_GATE_EXPECTED["Unit"]["ConditionPathExists"][0],
            ),
        )
    if find_unit(tree, SSH_SERVICE) is not None:
        fail_if_enabled(tree, report, "ssh-gate", SSH_SERVICE, SSH_SERVICE, "a second listener would bypass ssh off")


def check_device_seed(tree, report, adb_default, uart_default):
    """/usr/share/thing-revived/device-seed.json (plan 7.2 rule 7); same schema as parse_seed."""
    path = PATHS["device_seed"]
    text = tree.text(path)
    if text is None:
        report.fail("seed", "%s is missing" % path)
        return
    try:
        seed = json.loads(text)
    except ValueError:
        report.fail("seed", "%s is not valid JSON" % path)
        return
    if not isinstance(seed, dict):
        report.fail("seed", "%s is not a JSON object" % path)
        return
    version = seed.get("version")
    if isinstance(version, bool) or version != SEED_VERSION:
        report.fail("seed", "%s version is %r, expected %d" % (path, version, SEED_VERSION))
    image_id = seed.get("image_id")
    if not isinstance(image_id, str) or not SEED_ID_RE.match(image_id):
        report.fail(
            "seed",
            "%s image_id %r is not <yyyymmddThhmmssZ>-<8 hex or nogit>" % (path, image_id),
        )
    for key, want, option in (("adb", adb_default, "--adb-default"), ("uart", uart_default, "--uart-default")):
        got = seed.get(key)
        if not isinstance(got, bool):
            report.fail("seed", "%s %s is %r, expected a boolean" % (path, key, got))
        elif got != want:
            report.fail(
                "seed",
                "%s %s is %s, expected %s from %s %d"
                % (path, key, str(got).lower(), str(want).lower(), option, int(want)),
            )


def check_data_guard(tree, report):
    """thing-revived-data-guard: wipes a stale bandaid filesystem before var.mount."""
    path = find_unit(tree, DATA_GUARD_UNIT)
    if path is None:
        report.fail("data-guard", "%s is not installed" % DATA_GUARD_UNIT)
    else:
        unit = parse_unit(tree.text(path) or "")
        if [v.lower() for v in unit.get("Unit", {}).get("DefaultDependencies", [])] != ["no"]:
            report.fail("data-guard", "%s lacks DefaultDependencies=no" % DATA_GUARD_UNIT)
        if DATA_GUARD_BEFORE not in unit_words(unit, "Unit", "Before"):
            report.fail("data-guard", "%s lacks Before=%s" % (DATA_GUARD_UNIT, DATA_GUARD_BEFORE))
        if not enabled_links(tree, DATA_GUARD_UNIT):
            report.fail("data-guard", "%s is not enabled (no .wants symlink)" % DATA_GUARD_UNIT)
    if tree.kind(DATA_GUARD_SCRIPT) != "file":
        report.fail("data-guard", "%s is not installed" % DATA_GUARD_SCRIPT)
    elif not ((tree.mode(DATA_GUARD_SCRIPT) or 0) & 0o111):
        report.fail("data-guard", "%s is not executable" % DATA_GUARD_SCRIPT)
