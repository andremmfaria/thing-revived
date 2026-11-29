"""Package, font, free space and ipk checks."""

import os
import re

from .constants import (
    ABSENT_PACKAGES,
    BANDAID_PACKAGES,
    BANDAID_PATHS,
    FONT_DIR,
    FONT_FILE_MARKERS,
    FONT_PACKAGE_PREFIXES,
    FSTAB,
    IPK_REQUIRED,
    MAX_USED_MIB,
    PACKAGE_STATUS_FILES,
    TOOL_PACKAGES,
    WARN_FREE_MIB,
)
from .sshd import active_lines


def check_free_space(tree, report, min_mib, max_used_mib=MAX_USED_MIB):
    """root_a space: a minimum of free blocks, and a used-size budget that keeps the growth
    margin of the 770 MiB slot (default 640 MiB used, 130 MiB growth)."""
    if tree.free_space is None:
        report.warn("space", "free space not checked (directory input)")
        return
    free, reserved = tree.free_space
    mib = free / (1 << 20)
    note = "%.1f MiB free, %.1f MiB of it reserved" % (mib, reserved / (1 << 20))
    if mib < min_mib:
        report.fail("space", "root_a has %s, need at least %s MiB" % (note, min_mib))
    elif mib < WARN_FREE_MIB:
        report.warn("space", "root_a has %s, under %d MiB" % (note, WARN_FREE_MIB))
    if tree.used_bytes is not None and tree.used_bytes > max_used_mib * (1 << 20):
        report.fail(
            "space",
            "root_a content uses %.1f MiB, over the %s MiB budget (the growth margin of the slot)"
            % (tree.used_bytes / (1 << 20), max_used_mib),
        )


def installed_packages(tree, manifest_text=None):
    """Set of installed package names from the rootfs opkg status and/or a build manifest, or
    None when neither is available."""
    names = None
    for path in PACKAGE_STATUS_FILES:
        text = tree.text(path)
        if text is None:
            continue
        names = set() if names is None else names
        for block in re.split(r"\n\s*\n", text):
            fields = dict(
                (k.strip(), v.strip())
                for k, _, v in (line.partition(":") for line in block.splitlines() if ":" in line)
            )
            if "Package" in fields and "not-installed" not in fields.get("Status", "") \
                    and "deinstall" not in fields.get("Status", ""):
                names.add(fields["Package"])
    if manifest_text is not None:
        names = set() if names is None else names
        for line in manifest_text.splitlines():
            if line.strip() and not line.startswith("#"):
                names.add(line.split()[0])
    return names


def check_fonts(tree, report, packages):
    """noto-sans-cjk and noto-color-emoji were dropped from the image (36 MiB)."""
    for path in tree.walk_files(FONT_DIR):
        flat = re.sub(r"[^a-z0-9]", "", os.path.basename(path).lower())
        if any(marker in flat for marker in FONT_FILE_MARKERS):
            report.fail("fonts", "%s is installed; the CJK and emoji fonts were dropped from the image" % path)
    for name in sorted(packages or []):
        if any(name.startswith(prefix) for prefix in FONT_PACKAGE_PREFIXES):
            report.fail("fonts", "package %s is installed; it was dropped from the image" % name)


def check_packages(tree, report, packages):
    """The baked tools are installed; vim help files and tutor are not."""
    if packages is None:
        report.fail(
            "packages",
            "no installed package list: no opkg status in the image (%s) and no --manifest"
            % ", ".join(PACKAGE_STATUS_FILES),
        )
        return
    for name in TOOL_PACKAGES:
        if name not in packages:
            report.fail("packages", "package %s is not installed" % name)
    for name in ABSENT_PACKAGES:
        if name in packages:
            report.fail("packages", "package %s is installed; it must stay out of the image" % name)


def check_no_bandaid(tree, report, packages):
    """The bandaid partition is gone: no fstab mount, no placeholder daemon, no /opt tree."""
    fstab = tree.text(FSTAB)
    if fstab is None:
        report.fail("bandaid", "%s is missing" % FSTAB)
    else:
        for line in active_lines(fstab):
            if re.search(r"(PART)?LABEL=bandaid\b", line) or "/var/lib/bandaid" in line.split():
                report.fail("bandaid", "%s still mounts bandaid: %s" % (FSTAB, line))
    for name in BANDAID_PACKAGES:
        if packages and name in packages:
            report.fail("bandaid", "package %s is installed; it needs the bandaid partition" % name)
    for path in BANDAID_PATHS:
        if tree.lexists(path):
            report.fail("bandaid", "%s exists; it belonged to the bandaid daemon" % path)


def check_ipks(ipk_dir, report):
    names = os.listdir(ipk_dir) if os.path.isdir(ipk_dir) else []
    for package in IPK_REQUIRED:
        if not any(re.match(re.escape(package) + r"_[^/]*\.ipk$", n) for n in names):
            report.fail("ipk", "no %s_*.ipk in %s" % (package, ipk_dir))
