"""Account, sudo, PAM faillock and secret checks."""

import re

from .constants import (
    FAILLOCK_ACCOUNT_LINE,
    FAILLOCK_AUTH_LINES,
    FAILLOCK_OPTS,
    KIOSK_GROUPS,
    KIOSK_HOME,
    KIOSK_UID,
    KIOSK_USER,
    PAM_MODULE_DIRS,
    PATHS,
    PRIVATE_KEY_RE,
    SECRET_SCAN_DIRS,
    SECRET_SCAN_MAX_BYTES,
    SUDO_BINARIES,
    SUDO_GROUP,
)
from .sshd import active_lines


def parse_colon_file(text):
    rows = []
    for line in (text or "").splitlines():
        if line.strip() and not line.startswith("#"):
            rows.append(line.split(":"))
    return rows


def check_accounts(tree, report):
    shadow_text = tree.text(PATHS["shadow"])
    passwd_text = tree.text(PATHS["passwd"])
    group_text = tree.text(PATHS["group"])
    if shadow_text is None:
        report.fail("shadow", "%s is missing" % PATHS["shadow"])
        return
    if passwd_text is None:
        report.fail("passwd", "%s is missing" % PATHS["passwd"])
        return
    shadow = {}
    for row in parse_colon_file(shadow_text):
        if len(row) < 2:
            report.fail("shadow", "malformed line in %s" % PATHS["shadow"])
            continue
        shadow[row[0]] = row[1]
        if row[1] == "":
            report.fail("shadow", "account '%s' has an empty password hash" % row[0])
        elif row[1][:1] not in ("*", "!") and row[0] not in ("root", KIOSK_USER):
            report.fail("shadow", "account '%s' ships a password hash" % row[0])
    if "root" not in shadow:
        report.fail("shadow", "root has no entry in %s" % PATHS["shadow"])
    elif shadow["root"][:1] not in ("*", "!"):
        report.fail("shadow", "root is not locked (hash must start with '*' or '!')")

    passwd = {row[0]: row for row in parse_colon_file(passwd_text) if len(row) >= 7}
    for name, row in passwd.items():
        if row[2] == "0" and name != "root":
            report.fail("passwd", "account '%s' has uid 0" % name)

    kiosk = passwd.get(KIOSK_USER)
    if kiosk is None:
        report.fail("kiosk", "account '%s' is missing from %s" % (KIOSK_USER, PATHS["passwd"]))
        return
    if kiosk[2] != str(KIOSK_UID):
        report.fail("kiosk", "%s has uid %s, expected %d" % (KIOSK_USER, kiosk[2], KIOSK_UID))
    if kiosk[5] != KIOSK_HOME:
        report.fail("kiosk", "%s home is '%s', expected '%s'" % (KIOSK_USER, kiosk[5], KIOSK_HOME))
    shells = [l for l in active_lines(tree.text(PATHS["shells"]) or "")]
    if kiosk[6] not in shells:
        report.fail("kiosk", "%s shell '%s' is not in %s" % (KIOSK_USER, kiosk[6], PATHS["shells"]))
    hash_ = shadow.get(KIOSK_USER)
    if hash_ is None:
        report.fail("kiosk", "%s has no entry in %s" % (KIOSK_USER, PATHS["shadow"]))
    elif hash_[:1] not in ("*", "!", ""):
        report.fail("kiosk", "%s ships a password hash, expected '!'" % KIOSK_USER)
    elif hash_ != "!":
        report.fail("kiosk", "%s hash is '%s', expected '!'" % (KIOSK_USER, hash_))
    members = {}
    for row in parse_colon_file(group_text):
        if len(row) >= 4:
            members[row[0]] = set(filter(None, row[3].split(",")))
    for group in KIOSK_GROUPS:
        if KIOSK_USER not in members.get(group, set()):
            report.fail("kiosk", "%s is not in group '%s'" % (KIOSK_USER, group))


def check_no_baked_keys(tree, report):
    share = PATHS["share_dir"]
    kiosk_key = share + "/accounts/kiosk.authorized_keys"
    if tree.lexists(kiosk_key):
        report.fail("key", "baked key file %s must not exist" % kiosk_key)
    for file_path in tree.walk_files(share):
        if file_path.endswith(".authorized_keys") and file_path != kiosk_key:
            report.fail("key", "baked key file %s must not exist" % file_path)


def check_no_private_keys(tree, report):
    for base in SECRET_SCAN_DIRS:
        for file_path in tree.walk_files(base):
            data = tree.read(file_path)
            if data is not None and len(data) <= SECRET_SCAN_MAX_BYTES and PRIVATE_KEY_RE.search(data):
                report.fail("secrets", "private key marker in %s" % file_path)


def check_sudo(tree, report):
    if not any(tree.exists(p) for p in SUDO_BINARIES):
        report.fail("sudo", "no sudo binary (%s)" % " or ".join(SUDO_BINARIES))
    files = [PATHS["sudoers"]]
    for name in tree.listdir(PATHS["sudoers_d"]):
        if "." not in name and not name.endswith("~"):  # sudo skips these names too
            files.append(PATHS["sudoers_d"] + "/" + name)
    rule = re.compile(r"^%" + SUDO_GROUP + r"\s+ALL\s*=\s*\(ALL(:ALL)?\)\s+ALL$")
    found_rule = False
    for path in files:
        text = tree.text(path)
        if text is None:
            if path == PATHS["sudoers"]:
                report.fail("sudoers", "%s is missing" % path)
            continue
        for line in active_lines(text):
            if line.startswith("@includedir") or line.startswith("#include"):
                continue
            if "NOPASSWD" in line:
                report.fail("sudoers", "%s: NOPASSWD in '%s'" % (path, line))
            if re.search(r"!\s*authenticate", line):
                report.fail("sudoers", "%s: !authenticate in '%s'" % (path, line))
            if re.search(r"\b(targetpw|rootpw|runaspw)\b", line) and "!" not in line:
                report.fail("sudoers", "%s: asks for another user's password in '%s'" % (path, line))
            if rule.match(line):
                found_rule = True
    if not found_rule:
        report.fail("sudoers", "no '%%%s ALL=(ALL:ALL) ALL' rule" % SUDO_GROUP)


def _faillock_lines(text):
    """Yield (type, control, module, args) for each tab separated faillock line."""
    for line in active_lines(text or ""):
        fields = re.split(r"\t+", line, maxsplit=2)
        if len(fields) != 3:
            continue
        module = fields[2].split()
        if module and module[0] == "pam_faillock.so":
            yield fields[0], fields[1], module[0], module[1:]


def check_faillock(tree, report):
    auth_path = PATHS["pam_common_auth"]
    auth = list(_faillock_lines(tree.text(auth_path)))
    for typ, control, module, keyword in FAILLOCK_AUTH_LINES:
        want = [keyword] + FAILLOCK_OPTS
        if not any((t, c, m) == (typ, control, module) and a == want for t, c, m, a in auth):
            report.fail(
                "pam",
                "%s lacks tab separated '%s %s %s %s'"
                % (auth_path, typ, control, module, " ".join(want)),
            )
    account_path = PATHS["pam_common_account"]
    typ, control, module, _ = FAILLOCK_ACCOUNT_LINE
    if not any((t, c, m, a) == (typ, control, module, []) for t, c, m, a in
               _faillock_lines(tree.text(account_path))):
        report.fail("pam", "%s lacks tab separated '%s %s %s'" % (account_path, typ, control, module))
    if not any(tree.exists(d + "/pam_faillock.so") for d in PAM_MODULE_DIRS):
        report.fail("pam", "pam_faillock.so is not installed (looked in %s)" % ", ".join(PAM_MODULE_DIRS))


def check_pam(tree, report):
    names = tree.listdir(PATHS["pam_dir"])
    if not names:
        report.fail("pam", "%s is missing or empty" % PATHS["pam_dir"])
    for name in names:
        path = PATHS["pam_dir"] + "/" + name
        text = tree.text(path)
        for line in active_lines(text or ""):
            if re.search(r"\bnullok(_secure)?\b", line):
                report.fail("pam", "nullok in %s: '%s'" % (path, line))
    check_faillock(tree, report)
