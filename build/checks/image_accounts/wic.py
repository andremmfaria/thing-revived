"""The .wic container: partition table parsing, root partition carving and the layout checks."""

import os
import re
import subprocess

from .constants import (
    EMMC_FLOOR_MIB,
    OTA_MARGIN_MIB,
    PARTITION_LAYOUT,
    REMOVED_PARTITIONS,
    ROOT_PARTITION_NAME,
)
from .trees import ImageError


def read_partition_table(wic):
    """Return (sector_size, [(start, size, name)]) from `sfdisk -d` of a disk image."""
    proc = subprocess.run(["sfdisk", "-d", wic], capture_output=True, text=True)
    if proc.returncode != 0:
        raise ImageError("sfdisk -d failed on %s: %s" % (wic, proc.stderr.strip()))
    return parse_sfdisk(proc.stdout)


def parse_sfdisk(text):
    sector = 512
    parts = []
    for line in text.splitlines():
        match = re.match(r"sector-size:\s*(\d+)", line)
        if match:
            sector = int(match.group(1))
        match = re.match(r"\S+\s*:\s*(.*)", line)
        if not match or "start=" not in line:
            continue
        fields = dict(re.findall(r'(\w+)=\s*("[^"]*"|[^,\s]+)', match.group(1)))
        parts.append(
            (int(fields["start"]), int(fields["size"]), fields.get("name", "").strip('"'))
        )
    return sector, parts


def carve_root_partition(wic, workdir, name=ROOT_PARTITION_NAME, index=None):
    """Copy the root partition out of a disk image into workdir and return its path."""
    sector, parts = read_partition_table(wic)
    chosen = None
    if index is not None:
        if 1 <= index <= len(parts):
            chosen = parts[index - 1]
    else:
        for part in parts:
            if part[2] == name:
                chosen = part
    if chosen is None:
        raise ImageError(
            "no partition named %r in %s (use --root-partition N); found %s"
            % (name, wic, [p[2] for p in parts])
        )
    start, size, _ = chosen
    out = os.path.join(workdir, "root_a.ext4")
    remaining = size * sector
    with open(wic, "rb") as src, open(out, "wb") as dst:
        src.seek(start * sector)
        while remaining:
            chunk = src.read(min(remaining, 1 << 20))
            if not chunk:
                raise ImageError("wic is shorter than its partition table says")
            dst.write(chunk)
            remaining -= len(chunk)
    return out


def check_partition_layout(parts, sector, report, emmc_floor_mib=EMMC_FLOOR_MIB):
    """GPT layout of the wic: five named partitions, no bandaid, enough room left for an OTA."""
    mib = 1 << 20
    names = [p[2] for p in parts]
    expected = dict(PARTITION_LAYOUT)
    for name in REMOVED_PARTITIONS:
        if name in names:
            report.fail("layout", "wic has a %s partition; it was removed from the layout" % name)
    for name, _size in PARTITION_LAYOUT:
        if name not in names:
            report.fail("layout", "wic has no %s partition" % name)
    for name in names:
        if name not in expected and name not in REMOVED_PARTITIONS:
            report.fail(
                "layout",
                "wic has an unexpected partition %r (data is carved at first boot, not in the wic)" % name,
            )
    for start, size, name in parts:
        if name in expected and size * sector != expected[name] * mib:
            report.fail(
                "layout",
                "partition %s is %s MiB, expected %d MiB" % (name, _fmt_mib(size * sector / mib), expected[name]),
            )
    known = [n for n in names if n in expected]
    if sorted(known) == sorted(expected) and known != [n for n, _ in PARTITION_LAYOUT]:
        report.fail("layout", "partitions are ordered %s, expected %s" % (known, [n for n, _ in PARTITION_LAYOUT]))
    if not parts:
        return
    end_mib = max(start + size for start, size, _ in parts) * sector / mib
    sizes = {name: size * sector / mib for _s, size, name in parts}
    boot = sizes.get("boot_a", expected["boot_a"])
    root = sizes.get("root_a", expected["root_a"])
    required = boot + root + OTA_MARGIN_MIB
    data_mib = emmc_floor_mib - end_mib
    if data_mib < required:
        report.fail(
            "layout",
            "OTA headroom: the wic ends at %s MiB, leaving %s MiB on a %d MiB eMMC, but boot %s + root %s "
            "+ margin %d = %s MiB must fit"
            % (_fmt_mib(end_mib), _fmt_mib(data_mib), emmc_floor_mib, _fmt_mib(boot), _fmt_mib(root),
               OTA_MARGIN_MIB, _fmt_mib(required)),
        )


def _fmt_mib(value):
    return "%d" % value if float(value).is_integer() else "%.1f" % value
