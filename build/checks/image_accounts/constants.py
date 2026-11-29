"""Expected paths and values the checks pin. Everything that depends on the image recipes is in this table so it is easy to adjust."""

import re


# ---------------------------------------------------------------------------------------------
# Expected paths and values. Everything that depends on the image recipes (T-P1.1, T-P1.2) is
# in this table so it is easy to adjust when those recipes land.
# ---------------------------------------------------------------------------------------------
SYSTEMD_UNIT_DIRS = ["/etc/systemd/system", "/usr/lib/systemd/system", "/lib/systemd/system"]
PATHS = {
    "passwd": "/etc/passwd",
    "shadow": "/etc/shadow",
    "group": "/etc/group",
    "shells": "/etc/shells",
    "securetty": "/etc/securetty",
    "sudoers": "/etc/sudoers",
    "sudoers_d": "/etc/sudoers.d",
    "pam_dir": "/etc/pam.d",
    "usb_debugging_gate": "/etc/usb-debugging-enabled",
    "device_seed": "/usr/share/thing-revived/device-seed.json",
    "device_settings_file": "/var/lib/thing-revived/device-settings.json",
    "build_flags": "/usr/share/thing-revived/accounts/build-flags",
    "share_dir": "/usr/share/thing-revived",
    "pam_common_auth": "/etc/pam.d/common-auth",
    "pam_common_account": "/etc/pam.d/common-account",
}
# sshd reads these; every one that exists must satisfy the effective settings below.
SSHD_CONFIGS = ["/etc/ssh/sshd_config", "/etc/ssh/sshd_config_readonly"]
SSHD_REQUIRED_CONFIG = "/etc/ssh/sshd_config"
SSHD_BASE_DIR = "/etc/ssh"
# Effective values (lower-case compare), first value wins. Section 4 drop-in.
SSHD_EXPECTED = {
    "permitrootlogin": ["no"],
    "permitemptypasswords": ["no"],
    "passwordauthentication": ["no"],
    "kbdinteractiveauthentication": ["no"],
    "pubkeyauthentication": ["yes"],
    "authenticationmethods": ["publickey"],
    "usepam": ["yes"],
    "authorizedkeysfile": ["/var/lib/thing-revived-ssh/authorized_keys/%u"],
    "authorizedkeyscommand": ["none"],
}
SSHD_MAX_AUTH_TRIES = 3
# The one Match block accepted: `Match User kiosk` with exactly these settings (delta plan 7.1).
KIOSK_MATCH_SETTINGS = {
    "passwordauthentication": ["yes"],
    "authenticationmethods": ["password", "publickey"],
}
# pam_faillock lines (delta plan 7.2). Fields are tab separated, options are one field.
FAILLOCK_OPTS = ["deny=5", "unlock_time=600", "fail_interval=900"]
FAILLOCK_AUTH_LINES = [
    ("auth", "required", "pam_faillock.so", "preauth"),
    ("auth", "[default=die]", "pam_faillock.so", "authfail"),
    ("auth", "sufficient", "pam_faillock.so", "authsucc"),
]
FAILLOCK_ACCOUNT_LINE = ("account", "required", "pam_faillock.so", None)
PAM_MODULE_DIRS = [
    "/lib/security", "/usr/lib/security", "/lib64/security", "/usr/lib64/security",
    "/lib/aarch64-linux-gnu/security", "/usr/lib/aarch64-linux-gnu/security",
]
SSHD_NAMES = {
    "permitrootlogin": "PermitRootLogin",
    "permitemptypasswords": "PermitEmptyPasswords",
    "passwordauthentication": "PasswordAuthentication",
    "kbdinteractiveauthentication": "KbdInteractiveAuthentication",
    "pubkeyauthentication": "PubkeyAuthentication",
    "authenticationmethods": "AuthenticationMethods",
    "usepam": "UsePAM",
    "authorizedkeysfile": "AuthorizedKeysFile",
    "authorizedkeyscommand": "AuthorizedKeysCommand",
}
KIOSK_USER = "kiosk"
KIOSK_UID = 1000
KIOSK_HOME = "/var/home/kiosk"
KIOSK_GROUPS = ["sudo", "adm"]
SUDO_GROUP = "sudo"
SUDO_BINARIES = ["/usr/bin/sudo", "/usr/bin/sudo.sudo"]
UART_FLAG = "THING_REVIVED_ENABLE_UART"
ADB_FLAG = "THING_REVIVED_ENABLE_ADB"
SERIAL_GETTY_TEMPLATES = ["serial-getty@.service"]
# adb/usb-bind and UART unit pairs (device-settings-plan.md section 7.2, rules 1 to 3). Both units
# of each pair ship on every build and BOTH ship disabled: thing-revived-device-apply.service starts
# the right one at boot from the persisted settings. The build flags are only the seed file content
# (rule 7), checked against --adb-default/--uart-default.
ADB_UNIT = "android-tools-adbd.service"
ADB_DROPIN_NAME = "zz-thing-revived-toggle.conf"
BIND_UNIT = "thing-revived-usb-bind.service"
UART_UNIT_TEMPLATE = "thing-revived-uart-root@.service"
UART_TTY = "ttyAML0"
# Boot apply units (plan 4.4, rules 4 and 5) and the ssh gate (rule 6).
DEVICE_UNIT_A = "thing-revived-device-settings.service"
DEVICE_UNIT_B = "thing-revived-device-apply.service"
DEVICE_UNIT_F = "thing-revived-device-failsafe.service"
EXEC_A = "/usr/bin/controller-agent apply-device-settings early"
EXEC_F = "/usr/bin/controller-agent apply-device-settings failsafe late"
# Before= values that unit B must never carry (it starts these units: a Before= edge deadlocks).
B_FORBIDDEN_BEFORE = [
    ADB_UNIT, BIND_UNIT, "sshd.socket", "getty.target", "multi-user.target", "sysinit.target",
]
B_FORBIDDEN_BEFORE_PREFIXES = ["thing-revived-uart-root@", "serial-getty@"]
# OnFailure= may only name unit F; these raw units would override persisted settings (plan 4.4).
RAW_ONFAILURE_FRAGMENTS = ["usb-bind", "serial-getty"]
SSH_SOCKET = "sshd.socket"
SSH_SERVICE = "sshd.service"
SSH_GATE_DROPIN = "20-thing-revived-ssh-gate.conf"
SSH_GATE_EXPECTED = {
    "Unit": {
        "After": ["thing-revived-device-settings.service"],
        "ConditionPathExists": ["!/run/thing-revived/ssh-off"],
    }
}
SEED_VERSION = 1
SEED_ID_RE = re.compile(r"^[0-9]{8}T[0-9]{6}Z-([0-9a-f]{8}|nogit)$")
# unit name -> required settings. wanted_by: [Install] WantedBy must list it, and an enable
# symlink <target>.wants/<unit> must exist in one of ENABLE_DIRS. requires/after: values that
# must appear in [Unit] Requires= / After=. user: [Service] User=. condition: exact
# ConditionPathExists= lines that must be present.
REQUIRED_UNITS = {
    "thing-revived-etc.service": {"wanted_by": "sysinit.target"},
    "thing-revived-provision.service": {
        "wanted_by": "sysinit.target",
        "requires": ["thing-revived-etc.service"],
        "after": ["thing-revived-etc.service"],
    },
    "thing-revived-terminal-agent.service": {
        "user": KIOSK_USER,
        "after": ["thing-revived-provision.service"],
    },
    "controller-agent.service": {
        "after": ["thing-revived-provision.service", "thing-revived-etc.service"],
    },
    # thing-revived-usb-bind.service's own structural checks (Requires/After/Conflicts) and the
    # rule that it ships disabled live in check_adb_pair, alongside the android-tools-adbd.service
    # side of the same pair. Units B and F are checked further in check_device_apply.
    DEVICE_UNIT_A: {"wanted_by": "sysinit.target"},
    DEVICE_UNIT_B: {"wanted_by": "multi-user.target"},
}
USB_ROLE_UNIT = "superbird-usb-role.service"
USB_ROLE_DROPIN = "10-thing-revived-default-device.conf"
ETC_MOUNT_SCRIPT = "/usr/libexec/thing-revived/thing-revived-etc-mount.sh"
ETC_UPPER_BASE = "/var/lib/thing-revived/etc"
# (label, path as written in the script, required octal mode). The overlay root takes its mode
# from the upper dir, so 0700 there makes /etc 0700 and locks out non-root services.
ETC_DIR_MODES = [
    ("upper dir", "upper", "0755"),
    ("parent dir", "", "0700"),
    ("work dir", "work", "0700"),
]
ENABLE_DIRS = ["/etc/systemd/system", "/usr/lib/systemd/system", "/lib/systemd/system"]
# Directories scanned for private key markers (kept narrow: binaries elsewhere legitimately
# contain such strings in test data).
SECRET_SCAN_DIRS = ["/etc", "/usr/share/thing-revived", "/var", "/home", "/root"]
SECRET_SCAN_MAX_BYTES = 1 << 20
PRIVATE_KEY_RE = re.compile(rb"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----")
ROOT_PARTITION_NAME = "root_a"
MIN_FREE_MIB = 4
WARN_FREE_MIB = 8
# Disk layout of the wic (GPT names in order, MiB). No bandaid and no data partition: data is
# carved at first boot (superbird-provision), so it is absent from the wic.
PARTITION_LAYOUT = [
    ("env", 8),
    ("boot_a", 64),
    ("root_a", 770),
    ("boot_b", 64),
    ("root_b", 770),
]
REMOVED_PARTITIONS = ["bandaid"]
EMMC_FLOOR_MIB = 3600  # SUPERBIRD_MIN_EMMC_SIZE_MIB
OTA_MARGIN_MIB = 64
# Used bytes of root_a: the 770 MiB slot minus a 130 MiB growth margin.
MAX_USED_MIB = 640
# Image content invariants. One-line edits when the image recipe changes the package set.
TOOL_PACKAGES = [
    "curl", "vim", "vim-common", "nano", "htop", "tmux", "procps", "ncurses-tools", "file", "jq",
    "less", "ncdu", "rsync", "bash-completion", "iproute2", "iproute2-ip", "iputils-ping",
    "ethtool", "usbutils", "strace", "lsof", "tcpdump", "python3-core", "python3-pip", "evtest",
    "i2c-tools", "mmc-utils", "util-linux-lsblk", "util-linux-findmnt", "systemd-analyze", "ldd",
]
ABSENT_PACKAGES = ["vim-help", "vim-tutor"]
# Font packages dropped from chromium-kiosk (package name prefix; file names are matched with
# separators removed, case folded).
FONT_PACKAGE_PREFIXES = ["noto-sans-cjk", "noto-color-emoji"]
FONT_FILE_MARKERS = ["notosanscjk", "notocoloremoji"]
FONT_DIR = "/usr/share/fonts"
# opkg status of the installed packages inside the rootfs; the build .manifest ("name arch
# version" per line) is the alternative, given with --manifest.
PACKAGE_STATUS_FILES = ["/var/lib/opkg/status", "/usr/lib/opkg/status"]
# bandaid removal
FSTAB = "/etc/fstab"
BANDAID_PACKAGES = ["superbird-kiosk-daemon"]
BANDAID_PATHS = ["/opt/superbird-kiosk"]
# Stale-filesystem guard for the data partition (recipe thing-revived-data-guard).
DATA_GUARD_UNIT = "thing-revived-data-guard.service"
DATA_GUARD_SCRIPT = "/usr/libexec/thing-revived/thing-revived-data-guard"
DATA_GUARD_BEFORE = "var.mount"
IPK_REQUIRED = ["sudo", "thing-revived-accounts", "pam-plugin-faillock"]
PRESET_FILE = "00-thing-revived.preset"
PRESET_DIRS = ["/usr/lib/systemd/system-preset", "/lib/systemd/system-preset"]
PRESET_DISABLED = ["android-tools-adbd.service", "thing-revived-usb-bind.service", "thing-revived-uart-root@.service"]
