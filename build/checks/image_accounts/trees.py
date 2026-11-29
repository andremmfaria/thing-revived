"""Read-only views of an image: a rootfs directory or an ext4 filesystem read with debugfs."""

import os
import re
import subprocess


class ImageError(Exception):
    """The input could not be read; reported as a usage error (exit 2)."""


# ---------------------------------------------------------------------------------------------
# Image access. Trees resolve symlinks inside the image by themselves.
# ---------------------------------------------------------------------------------------------
class Tree:
    """Read-only view of a rootfs. Subclasses give lstat, readlink, raw read and listing."""

    free_space = None  # (free_bytes, reserved_bytes) when known
    used_bytes = None  # bytes in use when known

    def _lstat(self, path):
        raise NotImplementedError

    def _readlink(self, path):
        raise NotImplementedError

    def _read_raw(self, path):
        raise NotImplementedError

    def _listdir_raw(self, path):
        raise NotImplementedError

    def _mode(self, path):
        raise NotImplementedError

    def mode(self, path):
        """Permission bits of the file path resolves to, or None when it is not a regular file."""
        try:
            real = self.resolve(path)
        except ImageError:
            return None
        if self._lstat(real) != "file":
            return None
        return self._mode(real)

    def resolve(self, path, follow_last=True):
        """Return a normalised absolute path with symlinks resolved inside the image."""
        pending = [p for p in path.split("/") if p]
        done = []
        hops = 0
        while pending:
            part = pending.pop(0)
            if part == ".":
                continue
            if part == "..":
                if done:
                    done.pop()
                continue
            candidate = "/" + "/".join(done + [part])
            if (pending or follow_last) and self._lstat(candidate) == "link":
                hops += 1
                if hops > 40:
                    raise ImageError("too many symlinks resolving " + path)
                target = self._readlink(candidate)
                if target is None:
                    raise ImageError("cannot read symlink " + candidate)
                if target.startswith("/"):
                    done = []
                pending = [p for p in target.split("/") if p] + pending
                continue
            done.append(part)
        return "/" + "/".join(done)

    def kind(self, path, follow=True):
        """'file', 'dir', 'link' or None."""
        try:
            return self._lstat(self.resolve(path, follow_last=follow))
        except ImageError:
            return None

    def exists(self, path):
        return self.kind(path) is not None

    def lexists(self, path):
        return self.kind(path, follow=False) is not None

    def read(self, path):
        """File bytes, or None when the path is missing or not a regular file."""
        try:
            real = self.resolve(path)
        except ImageError:
            return None
        if self._lstat(real) != "file":
            return None
        return self._read_raw(real)

    def text(self, path):
        data = self.read(path)
        return None if data is None else data.decode("utf-8", "replace")

    def listdir(self, path):
        try:
            real = self.resolve(path)
        except ImageError:
            return []
        if self._lstat(real) != "dir":
            return []
        return sorted(self._listdir_raw(real))

    def walk_files(self, path):
        """Yield absolute paths of regular files below path without following symlinks."""
        for name in self.listdir(path):
            child = path.rstrip("/") + "/" + name
            kind = self.kind(child, follow=False)
            if kind == "dir":
                yield from self.walk_files(child)
            elif kind == "file":
                yield child


class DirTree(Tree):
    def __init__(self, root):
        self.root = os.path.realpath(root)

    def _host(self, path):
        return os.path.join(self.root, path.lstrip("/"))

    def _lstat(self, path):
        host = self._host(path)
        if os.path.islink(host):
            return "link"
        if os.path.isdir(host):
            return "dir"
        if os.path.isfile(host):
            return "file"
        return None

    def _readlink(self, path):
        return os.readlink(self._host(path))

    def _read_raw(self, path):
        with open(self._host(path), "rb") as fh:
            return fh.read()

    def _listdir_raw(self, path):
        return os.listdir(self._host(path))

    def _mode(self, path):
        return os.stat(self._host(path)).st_mode & 0o7777


class Ext4Tree(Tree):
    """Read an ext4 image with debugfs (read-only, no root)."""

    def __init__(self, image):
        self.image = image
        self._stat_cache = {}
        self.free_space = self._free_space()

    def _debugfs(self, request):
        proc = subprocess.run(
            ["debugfs", "-R", request, self.image], capture_output=True, check=False
        )
        return proc.stdout, proc.stderr.decode("utf-8", "replace")

    def _free_space(self):
        proc = subprocess.run(["dumpe2fs", "-h", self.image], capture_output=True, text=True)
        fields = {}
        for line in proc.stdout.splitlines():
            key, _, value = line.partition(":")
            fields[key.strip()] = value.strip()
        try:
            block = int(fields["Block size"])
            self.used_bytes = (int(fields["Block count"]) - int(fields["Free blocks"])) * block
            return int(fields["Free blocks"]) * block, int(fields["Reserved block count"]) * block
        except (KeyError, ValueError):
            raise ImageError("dumpe2fs could not read block counts of " + self.image)

    def _stat(self, path):
        if path in self._stat_cache:
            return self._stat_cache[path]
        out, err = self._debugfs("stat " + _debugfs_quote(path))
        text = out.decode("utf-8", "replace")
        info = None
        match = re.search(r"Type:\s+(\w+)", text)
        if match and "not found" not in err:
            kind = {"regular": "file", "directory": "dir", "symlink": "link"}.get(match.group(1))
            link = re.search(r'Fast link dest: "(.*)"', text)
            mode = re.search(r"Mode:\s+([0-7]+)", text)
            info = (kind, link.group(1) if link else None, int(mode.group(1), 8) if mode else None)
        self._stat_cache[path] = info
        return info

    def _lstat(self, path):
        if path == "/":
            return "dir"
        info = self._stat(path)
        return info[0] if info else None

    def _readlink(self, path):
        info = self._stat(path)
        return info[1] if info else None

    def _read_raw(self, path):
        out, _ = self._debugfs("cat " + _debugfs_quote(path))
        return out

    def _mode(self, path):
        info = self._stat(path)
        return info[2] if info else None

    def _listdir_raw(self, path):
        out, _ = self._debugfs("ls -p " + _debugfs_quote(path))
        names = []
        for line in out.decode("utf-8", "replace").splitlines():
            parts = line.split("/")
            if len(parts) >= 7 and parts[5] not in (".", ".."):
                names.append(parts[5])
        return names


def _debugfs_quote(path):
    if re.search(r"[\s\"']", path):
        raise ImageError("refusing unusual path " + repr(path))
    return path


def is_ext4(path):
    with open(path, "rb") as fh:
        fh.seek(1080)
        return fh.read(2) == b"\x53\xef"
