"""sshd configuration checks (effective settings, Match blocks)."""

import fnmatch
import re

from .constants import (
    KIOSK_MATCH_SETTINGS,
    KIOSK_USER,
    SSHD_BASE_DIR,
    SSHD_CONFIGS,
    SSHD_EXPECTED,
    SSHD_MAX_AUTH_TRIES,
    SSHD_NAMES,
    SSHD_REQUIRED_CONFIG,
)


def active_lines(text):
    """Non-empty, non-comment lines with backslash continuations joined."""
    joined = re.sub(r"\\\r?\n", " ", text)
    for raw in joined.splitlines():
        line = raw.strip()
        if line and not line.startswith("#"):
            yield line


# ---------------------------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------------------------
def parse_sshd(tree, path, depth=0):
    """Return (settings, matches). settings: key -> (args, file), first value wins, global scope.

    matches is a list of (file, criteria_args, [(key, args)]) for every Match block found.
    """
    settings = {}
    matches = []
    text = tree.text(path)
    if text is None or depth > 4:
        return settings, matches
    current = None
    for line in active_lines(text):
        parts = _split_args(line)
        key = parts[0].lower()
        args = parts[1:]
        if key == "match":
            current = (path, args, [])
            matches.append(current)
            continue
        if key == "include" and current is None:
            for pattern in args:
                for inc in _expand_include(tree, pattern):
                    sub, sub_matches = parse_sshd(tree, inc, depth + 1)
                    for k, v in sub.items():
                        settings.setdefault(k, v)
                    matches.extend(sub_matches)
            continue
        if current is not None:
            current[2].append((key, args))
            continue
        settings.setdefault(key, (args, path))
    return settings, matches


def _split_args(line):
    line = re.sub(r"^([A-Za-z]+)\s*=\s*", r"\1 ", line)
    return [a.strip('"') for a in re.findall(r'"[^"]*"|\S+', line)]


def _expand_include(tree, pattern):
    if not pattern.startswith("/"):
        pattern = SSHD_BASE_DIR + "/" + pattern
    directory, _, base = pattern.rpartition("/")
    return [
        directory + "/" + name
        for name in tree.listdir(directory or "/")
        if fnmatch.fnmatchcase(name, base)
    ]


def is_kiosk_match(criteria):
    return [c.lower() for c in criteria[:1]] == ["user"] and criteria[1:] == [KIOSK_USER]


def check_match_blocks(config, matches, report):
    kiosk_blocks = 0
    for path, criteria, body in matches:
        label = "Match " + " ".join(criteria)
        if not is_kiosk_match(criteria):
            report.fail("sshd", "%s: a Match block in %s is not allowed: '%s'" % (config, path, label))
            continue
        kiosk_blocks += 1
        seen = set()
        for key, args in body:
            name = SSHD_NAMES.get(key, key)
            if key in ("permitrootlogin", "permitemptypasswords"):
                report.fail("sshd", "%s: '%s' in %s overrides %s" % (config, label, path, name))
            elif key not in KIOSK_MATCH_SETTINGS or key in seen:
                report.fail(
                    "sshd",
                    "%s: '%s' in %s has an extra or repeated key %s" % (config, label, path, name),
                )
            else:
                expected = KIOSK_MATCH_SETTINGS[key]
                if [a.lower() for a in args] != expected:
                    report.fail(
                        "sshd",
                        "%s: '%s' %s is '%s', expected '%s'"
                        % (config, label, name, " ".join(args), " ".join(expected)),
                    )
            seen.add(key)
        for key in KIOSK_MATCH_SETTINGS:
            if key not in seen:
                report.fail("sshd", "%s: 'Match User kiosk' does not set %s" % (config, SSHD_NAMES[key]))
    if kiosk_blocks == 0:
        report.fail("sshd", "%s: no 'Match User kiosk' block" % config)
    elif kiosk_blocks > 1:
        report.fail("sshd", "%s: %d 'Match User kiosk' blocks, expected exactly one" % (config, kiosk_blocks))


def check_sshd(tree, report):
    if not tree.exists(SSHD_REQUIRED_CONFIG):
        report.fail("sshd", "%s is missing" % SSHD_REQUIRED_CONFIG)
        return
    for config in SSHD_CONFIGS:
        if not tree.exists(config):
            continue
        settings, matches = parse_sshd(tree, config)
        check_match_blocks(config, matches, report)
        for key, expected in SSHD_EXPECTED.items():
            name = SSHD_NAMES[key]
            if key not in settings:
                report.fail(
                    "sshd", "%s: %s is not set, expected '%s'" % (config, name, " ".join(expected))
                )
                continue
            args, source = settings[key]
            got = [a if key == "authorizedkeysfile" else a.lower() for a in args]
            if got != expected:
                report.fail(
                    "sshd",
                    "%s: %s is '%s' (from %s), expected '%s'"
                    % (config, name, " ".join(args), source, " ".join(expected)),
                )
        if "maxauthtries" not in settings:
            report.fail("sshd", "%s: MaxAuthTries is not set, expected <= %d" % (config, SSHD_MAX_AUTH_TRIES))
        else:
            args, source = settings["maxauthtries"]
            if len(args) != 1 or not args[0].isdigit() or not 1 <= int(args[0]) <= SSHD_MAX_AUTH_TRIES:
                report.fail(
                    "sshd",
                    "%s: MaxAuthTries is '%s' (from %s), expected 1 to %d"
                    % (config, " ".join(args), source, SSHD_MAX_AUTH_TRIES),
                )
