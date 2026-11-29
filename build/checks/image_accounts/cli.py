"""Check the account lockdown of a built Thing Revived image (plan section 14, gate G1c).

Input is one of: a rootfs directory, an ext4 image, or a .wic (the root_a partition is carved
out with sfdisk data and read with debugfs, no root needed). Nothing found in the image is ever
executed: files are only read and parsed as text. Symlinks are resolved inside the image, never
on the host.

One failure line per failure, exit status 1 if there is any failure, 2 for a usage or input
error, 0 otherwise. Standard library only; sfdisk, dumpe2fs and debugfs are needed for images.

Beyond the accounts, the checker pins image content: the wic layout (five named partitions, no
bandaid, OTA headroom), root_a used-size budget, absent CJK and emoji fonts, the baked tool
packages, no bandaid leftovers and the data guard unit. Package checks read the opkg status inside
the rootfs and/or --manifest.
"""

import argparse
import os
import sys
import tempfile

from .accounts import (
    check_accounts,
    check_no_baked_keys,
    check_no_private_keys,
    check_pam,
    check_sudo,
)
from .constants import EMMC_FLOOR_MIB, MAX_USED_MIB, MIN_FREE_MIB
from .device import (
    check_data_guard,
    check_device_apply,
    check_device_seed,
    check_etc_overlay_modes,
    check_ssh_gate,
)
from .packages import (
    check_fonts,
    check_free_space,
    check_ipks,
    check_no_bandaid,
    check_packages,
    installed_packages,
)
from .report import Report
from .sshd import check_sshd
from .trees import DirTree, Ext4Tree, ImageError, is_ext4
from .units import (
    check_adb_pair,
    check_preset,
    check_side_doors,
    check_uart_pair,
    check_units,
    check_usb_role_default,
    read_flags,
)
from .wic import carve_root_partition, check_partition_layout, read_partition_table


def run_checks(
    tree, ipk_dir=None, min_free_mib=MIN_FREE_MIB, adb_default=False, uart_default=False,
    max_used_mib=MAX_USED_MIB, manifest=None,
):
    report = Report()
    read_flags(tree, report)
    check_sshd(tree, report)
    check_accounts(tree, report)
    check_no_baked_keys(tree, report)
    check_no_private_keys(tree, report)
    check_sudo(tree, report)
    check_pam(tree, report)
    check_side_doors(tree, report)
    check_units(tree, report)
    check_adb_pair(tree, report)
    check_uart_pair(tree, report)
    check_preset(tree, report)
    check_device_apply(tree, report)
    check_ssh_gate(tree, report)
    check_device_seed(tree, report, adb_default, uart_default)
    check_usb_role_default(tree, report)
    check_etc_overlay_modes(tree, report)
    check_free_space(tree, report, min_free_mib, max_used_mib)
    packages = installed_packages(tree, manifest)
    check_fonts(tree, report, packages)
    check_packages(tree, report, packages)
    check_no_bandaid(tree, report, packages)
    check_data_guard(tree, report)
    if ipk_dir:
        check_ipks(ipk_dir, report)
    return report


def open_tree(path, workdir, root_partition):
    if os.path.isdir(path):
        return DirTree(path)
    if not os.path.isfile(path):
        raise ImageError("no such file or directory: " + path)
    if is_ext4(path):
        return Ext4Tree(path)
    return Ext4Tree(carve_root_partition(path, workdir, index=root_partition))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("image", help="rootfs directory, ext4 image or .wic")
    parser.add_argument("--ipk-dir", help="deploy ipk directory (sudo and accounts ipks)")
    parser.add_argument("--min-free-mib", type=int, default=MIN_FREE_MIB)
    parser.add_argument(
        "--max-used-mib", type=int, default=MAX_USED_MIB,
        help="most MiB root_a content may use (default: the 770 MiB slot minus a 130 MiB growth margin)",
    )
    parser.add_argument("--manifest", help="image .manifest (name arch version per line) for the package checks")
    parser.add_argument(
        "--emmc-floor-mib", type=int, default=EMMC_FLOOR_MIB,
        help="smallest eMMC the image supports, for the OTA headroom check of a .wic",
    )
    parser.add_argument("--skip-layout", action="store_true", help="do not check the GPT layout of a .wic")
    parser.add_argument("--root-partition", type=int, help="1-based partition index, if unnamed")
    parser.add_argument(
        "--adb-default", type=int, choices=[0, 1], default=0,
        help="expected THING_REVIVED_ENABLE_ADB, checked against the adb value of the device seed file",
    )
    parser.add_argument(
        "--uart-default", type=int, choices=[0, 1], default=0,
        help="expected THING_REVIVED_ENABLE_UART, checked against the uart value of the device seed file",
    )
    args = parser.parse_args(argv)
    with tempfile.TemporaryDirectory(prefix="check-image-accounts-") as workdir:
        try:
            tree = open_tree(args.image, workdir, args.root_partition)
            manifest = None
            if args.manifest:
                try:
                    with open(args.manifest, encoding="utf-8") as fh:
                        manifest = fh.read()
                except OSError as exc:
                    raise ImageError("cannot read manifest: %s" % exc)
            report = run_checks(
                tree, args.ipk_dir, args.min_free_mib,
                bool(args.adb_default), bool(args.uart_default),
                args.max_used_mib, manifest,
            )
            if not args.skip_layout and os.path.isfile(args.image) and not is_ext4(args.image):
                sector, parts = read_partition_table(args.image)
                check_partition_layout(parts, sector, report, args.emmc_floor_mib)
        except ImageError as exc:
            print("ERROR: %s" % exc, file=sys.stderr)
            return 2
    for line in report.warnings:
        print(line)
    for line in report.failures:
        print(line)
    if report.failures:
        print("%d check failure(s)" % len(report.failures))
        return 1
    print("OK: image account checks passed")
    return 0
