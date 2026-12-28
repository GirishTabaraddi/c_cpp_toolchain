"""Tool manager for c_cpp_toolchain: download, verify, unpack and update the pinned tools.

Used through "ws tools <command>" (see ws.py). Standard library only; extracting .conda
packages (zstd) needs Python 3.14+, which is why the bundled Python is 3.14.

Manifest (<os>/tools.tsv), tab separated, one archive per line, '#' starts a comment:
    name  version  sha256  root  path  url
    root: number of leading folders to strip, or a folder prefix to extract (and strip)
    path: folders (relative to tools/<name>, separated by ';') that go on PATH, '-' for none
Several lines may share a name; they are unpacked into the same folder (for example sysroot).
"""
import hashlib
import io
import json
import os
import re
import shutil
import stat
import sys
import tarfile
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from collections import OrderedDict, namedtuple
from pathlib import PurePosixPath

IS_WIN = os.name == "nt"
Entry = namedtuple("Entry", "name version sha256 root path url")
MARKER = ".installed"
USER_AGENT = "c_cpp_toolchain/1"


def die(msg):
    print("[ERROR] " + msg, file=sys.stderr)
    sys.exit(1)


# ----------------------------------------------------------------------------- manifest
class Manifest(object):
    """Reads and rewrites <os>/tools.tsv while keeping comments and layout."""

    def __init__(self, os_dir):
        self.os_dir = os_dir
        self.path = os_dir / "tools.tsv"
        self.tools_dir = os_dir / "tools"
        self.lines = []          # raw lines
        self.entries = []        # (line_index, Entry)
        self._load()

    def _load(self):
        if not self.path.exists():
            die("manifest not found: %s" % self.path)
        self.lines = self.path.read_text(encoding="utf-8").splitlines()
        for i, line in enumerate(self.lines):
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            cols = line.split("\t")
            if len(cols) != 6:
                die("%s line %d: expected 6 tab-separated columns, found %d" % (self.path, i + 1, len(cols)))
            self.entries.append((i, Entry(*[c.strip() for c in cols])))

    def tools(self):
        """OrderedDict name -> [Entry, ...] in manifest order."""
        out = OrderedDict()
        for _, e in self.entries:
            out.setdefault(e.name, []).append(e)
        return out

    def replace(self, line_index, entry):
        self.lines[line_index] = "\t".join(entry)
        self.entries = [(i, entry if i == line_index else e) for i, e in self.entries]

    def save(self):
        self.path.write_text("\n".join(self.lines) + "\n", encoding="utf-8")

    def install_dir(self, name):
        return self.tools_dir / name

    def path_dirs(self):
        """Absolute folders to put on PATH, in manifest order."""
        dirs = []
        for name, entries in self.tools().items():
            spec = entries[0].path
            if spec in ("", "-"):
                continue
            for rel in spec.split(";"):
                p = self.install_dir(name) / rel
                if p not in dirs:
                    dirs.append(p)
        return dirs

    def fingerprint(self, name):
        return ",".join(e.sha256 for e in self.tools()[name])

    def installed_fingerprint(self, name):
        marker = self.install_dir(name) / MARKER
        return marker.read_text().strip() if marker.exists() else None


# ----------------------------------------------------------------------------- download
def long_path(p):
    """Windows: use the extended-length prefix so deep toolchain folders do not hit the 260-character limit."""
    p = os.path.abspath(str(p))
    if IS_WIN and not p.startswith("\\\\?\\"):
        return "\\\\?\\" + p
    return p


def sha256_of(path):
    h = hashlib.sha256()
    with open(str(path), "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch(url, dest, label=None, retries=3):
    """Download url to dest (a Path). Returns the sha256 of the downloaded file."""
    label = label or os.path.basename(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    last = None
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=60) as resp, open(str(dest), "wb") as out:
                total = int(resp.headers.get("Content-Length") or 0)
                done, shown = 0, 0
                h = hashlib.sha256()
                while True:
                    chunk = resp.read(1 << 20)
                    if not chunk:
                        break
                    out.write(chunk)
                    h.update(chunk)
                    done += len(chunk)
                    if total:
                        pct = done * 100 // total
                        if pct // 10 != shown // 10:
                            shown = pct
                            print("  %s: %d%% (%d MB)" % (label, pct, done >> 20), flush=True)
                print("  %s: downloaded %d MB" % (label, done >> 20))
                return h.hexdigest()
        except (urllib.error.URLError, OSError) as exc:
            last = exc
            print("  download failed (%s), attempt %d of %d" % (exc, attempt, retries), file=sys.stderr)
            time.sleep(2 * attempt)
    die("could not download %s: %s" % (url, last))


def cache_name(url):
    return urllib.parse.unquote(os.path.basename(url.split("?")[0]))


def get_text(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read().decode("utf-8", "replace"), resp.geturl()


# ----------------------------------------------------------------------------- extraction
def _map_name(name, root):
    """Apply 'root' (strip N folders, or keep only a prefix) to an archive member name.
    Returns the new relative posix name, or None to skip the member."""
    parts = [p for p in PurePosixPath(name).parts if p not in (".", "/")]
    if ".." in parts:
        return None
    if root.isdigit():
        parts = parts[int(root):]
    else:
        prefix = [p for p in PurePosixPath(root).parts if p != "."]
        if parts[:len(prefix)] != prefix:
            return None
        parts = parts[len(prefix):]
    return "/".join(parts) if parts else None


def _extract_tar(tar, dest, root):
    for member in tar:
        new = _map_name(member.name, root)
        if new is None:
            continue
        member.name = new
        if member.islnk():
            link = _map_name(member.linkname, root)
            if link is None:
                continue
            member.linkname = link
        try:
            tar.extract(member, dest, filter="tar")
        except TypeError:                      # Python without extraction filters
            tar.extract(member, dest)


def _extract_zip(z, dest, root):
    for info in z.infolist():
        new = _map_name(info.filename, root)
        if new is None:
            continue
        target = os.path.join(dest, *new.split("/"))
        if info.is_dir():
            os.makedirs(target, exist_ok=True)
            continue
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with z.open(info) as src, open(target, "wb") as out:
            shutil.copyfileobj(src, out)
        mode = info.external_attr >> 16
        if mode and not IS_WIN:
            os.chmod(target, stat.S_IMODE(mode))


def extract(archive, dest, root):
    name = str(archive).lower()
    dest = long_path(dest)
    if name.endswith(".conda"):
        with zipfile.ZipFile(str(archive)) as z:
            inner = [n for n in z.namelist() if n.startswith("pkg-") and n.endswith(".tar.zst")]
            if not inner:
                die("%s does not contain a pkg-*.tar.zst" % archive)
            try:
                with z.open(inner[0]) as f, tarfile.open(fileobj=f, mode="r|zst") as tar:
                    _extract_tar(tar, dest, root)
            except tarfile.CompressionError:
                die("unpacking .conda packages needs Python 3.14 or newer (zstd). Use the bundled Python: run install.sh / install.cmd.")
    elif name.endswith(".zip"):
        with zipfile.ZipFile(str(archive)) as z:
            _extract_zip(z, dest, root)
    elif name.endswith((".tar.gz", ".tgz", ".tar.bz2", ".tar.xz")):
        with tarfile.open(str(archive), "r:*") as tar:
            _extract_tar(tar, dest, root)
    else:
        die("unsupported archive type: %s" % archive)


def rmtree(path):
    def fix(func, p, _exc):
        os.chmod(p, stat.S_IWRITE)
        func(p)
    p = long_path(path)
    if not os.path.lexists(p):
        return
    if sys.version_info >= (3, 12):
        shutil.rmtree(p, onexc=fix)
    else:
        shutil.rmtree(p, onerror=fix)


# ----------------------------------------------------------------------------- commands
def _running_inside(folder):
    try:
        exe = os.path.normcase(os.path.realpath(sys.executable))
        return exe.startswith(os.path.normcase(os.path.realpath(str(folder))) + os.sep)
    except OSError:
        return False


def _check_sha(entry):
    if not re.fullmatch(r"[0-9a-f]{64}", entry.sha256 or ""):
        die("'%s' has no valid sha256 in the manifest. Run: ws tools pin %s" % (entry.name, entry.name))


def sync(manifest, names=None, force=False):
    cache = manifest.tools_dir / ".cache"
    tools = manifest.tools()
    wanted = names or list(tools)
    for n in wanted:
        if n not in tools:
            die("unknown tool '%s' (manifest has: %s)" % (n, ", ".join(tools)))
    if manifest.tools_dir.exists():                      # leftovers of an interrupted install
        for stale in manifest.tools_dir.glob("*.tmp"):
            rmtree(stale)
    changed = 0
    for name in wanted:
        entries = tools[name]
        target = manifest.install_dir(name)
        if not force and manifest.installed_fingerprint(name) == manifest.fingerprint(name):
            print("%-8s %-12s up to date" % (name, entries[0].version))
            continue
        if _running_inside(target):
            print("%-8s %-12s is the Python running this command: to switch versions delete\n"
                  "         %s and run the install script again." % (name, entries[0].version, target))
            continue
        print("%-8s %-12s installing" % (name, entries[0].version))
        tmp = manifest.tools_dir / (name + ".tmp")
        rmtree(tmp)
        os.makedirs(long_path(tmp))
        for e in entries:
            _check_sha(e)
            archive = cache / cache_name(e.url)
            if not (archive.exists() and sha256_of(archive) == e.sha256):
                got = fetch(e.url, archive)
                if got != e.sha256:
                    archive.unlink()
                    die("checksum mismatch for %s\n  expected %s\n  got      %s" % (e.url, e.sha256, got))
            print("  unpacking %s" % archive.name)
            extract(archive, tmp, e.root)
        (tmp / MARKER).write_text(manifest.fingerprint(name) + "\n")
        rmtree(target)
        os.replace(long_path(tmp), long_path(target))
        changed += 1
    if cache.exists():
        rmtree(cache)
    print("Done." if changed else "Everything is up to date.")


def list_tools(manifest):
    print("%-9s %-14s %-14s %s" % ("tool", "pinned", "installed", "status"))
    for name, entries in manifest.tools().items():
        inst = manifest.installed_fingerprint(name)
        if inst is None:
            status, shown = "not installed", "-"
        elif inst == manifest.fingerprint(name):
            status, shown = "ok", entries[0].version
        else:
            status, shown = "differs from manifest (run sync)", "?"
        print("%-9s %-14s %-14s %s" % (name, entries[0].version, shown, status))


def pin(manifest, names=None, everything=False):
    """Download archives whose sha256 is missing (or all with --all) and write the hashes."""
    cache = manifest.tools_dir / ".cache"
    n = 0
    for idx, e in list(manifest.entries):
        if names and e.name not in names:
            continue
        if not everything and re.fullmatch(r"[0-9a-f]{64}", e.sha256 or ""):
            continue
        archive = cache / cache_name(e.url)
        digest = fetch(e.url, archive)
        manifest.replace(idx, e._replace(sha256=digest))
        print("  %s %s -> %s" % (e.name, e.version, digest))
        n += 1
    manifest.save()
    if cache.exists():
        rmtree(cache)
    print("Pinned %d archive(s)." % n)


# ----------------------------------------------------------------------------- update check / update
def _load_sources(toolchain_dir):
    path = toolchain_dir / "sources.json"
    if not path.exists():
        die("sources.json not found: %s" % path)
    data = json.loads(path.read_text(encoding="utf-8"))
    return {k: v for k, v in data.items() if not k.startswith("_")}


def _latest_release(repo):
    """Return (tag, [asset names]) of the latest GitHub release without using the API (no rate limit)."""
    _, final = get_text("https://github.com/%s/releases/latest" % repo)
    m = re.search(r"/releases/tag/([^/?#]+)", final)
    if not m:
        die("could not determine the latest release of %s" % repo)
    tag = urllib.parse.unquote(m.group(1))
    html, _ = get_text("https://github.com/%s/releases/expanded_assets/%s" % (repo, urllib.parse.quote(tag)))
    assets = re.findall(r'/releases/download/[^"/]+/([^"?#]+)"', html)
    assets = [urllib.parse.unquote(a) for a in dict.fromkeys(assets)]
    return tag, assets


def _find_update(name, src, os_tag, tag, assets):
    """Return (version, asset_name) for this OS or None."""
    regex = src["assets"].get(os_tag)
    if not regex:
        return None
    for a in assets:
        m = re.search(regex, a)
        if m:
            version = m.groupdict().get("v")
            if not version:
                vt = re.match(src.get("version_from_tag", r"^v?(.+)$"), tag)
                version = vt.group(1) if vt else tag
            return version, a
    return None


def _version_key(v):
    return [int(x) if x.isdigit() else x for x in re.split(r"[.\-]", v)]


def check(manifests, toolchain_dir):
    """Print pinned vs latest. Returns the list of (tool, latest_version) with updates."""
    sources = _load_sources(toolchain_dir)
    updates = []
    print("%-9s %-14s %-14s %s" % ("tool", "pinned", "latest", "status"))
    for name, src in sources.items():
        pinned = None
        for m in manifests.values():
            if name in m.tools():
                pinned = m.tools()[name][0].version
                break
        if pinned is None:
            continue
        try:
            tag, assets = _latest_release(src["repo"])
            first_os = next(iter(src["assets"]))
            found = _find_update(name, src, first_os, tag, assets)
        except (urllib.error.URLError, OSError) as exc:
            print("%-9s %-14s %-14s %s" % (name, pinned, "?", "check failed: %s" % exc))
            continue
        latest = found[0] if found else "?"
        if found and _version_key(latest) != _version_key(pinned):
            status = "UPDATE AVAILABLE"
            updates.append((name, latest))
        else:
            status = "up to date"
        print("%-9s %-14s %-14s %s" % (name, pinned, latest, status))
    skipped = [n for n in set(sum([list(m.tools()) for m in manifests.values()], [])) if n not in sources]
    if skipped:
        print("Not checked (pinned by hand): %s" % ", ".join(sorted(skipped)))
    return updates


def update(manifests, toolchain_dir, names=None, keep_os=None):
    """Move the pins of the given tools (default: all with updates) to the latest release, in every OS manifest."""
    sources = _load_sources(toolchain_dir)
    candidates = [n for n in sources if (not names or n in names)]
    for n in names or []:
        if n not in sources:
            die("'%s' cannot be updated automatically (not in sources.json)" % n)
    done = []
    for m in manifests.values():                          # start from a clean download cache
        if (m.tools_dir / ".cache").exists():
            rmtree(m.tools_dir / ".cache")
    for name in candidates:
        src = sources[name]
        tag, assets = _latest_release(src["repo"])
        for os_tag, manifest in manifests.items():
            if name not in manifest.tools():
                continue
            found = _find_update(name, src, os_tag, tag, assets)
            if not found:
                die("%s: no asset for %s matched '%s' in release %s" % (name, os_tag, src["assets"].get(os_tag), tag))
            version, asset = found
            idx, entry = [(i, e) for i, e in manifest.entries if e.name == name][0]
            if _version_key(version) == _version_key(entry.version) and entry.sha256:
                continue
            url = "https://github.com/%s/releases/download/%s/%s" % (src["repo"], urllib.parse.quote(tag), urllib.parse.quote(asset))
            print("%s (%s): %s -> %s" % (name, os_tag, entry.version, version))
            cache = manifest.tools_dir / ".cache"
            archive = cache / asset
            digest = fetch(url, archive)
            expected = _published_checksum(src, repo=src["repo"], tag=tag, asset=asset, version=version)
            if expected and expected != digest:
                die("checksum mismatch for %s: publisher says %s, downloaded %s" % (asset, expected, digest))
            note = "verified against publisher checksum" if expected else "no publisher checksum: hash recorded from the download"
            print("  sha256 %s (%s)" % (digest, note))
            manifest.replace(idx, entry._replace(version=version, sha256=digest, url=url))
            done.append((name, os_tag, version))
            if os_tag != keep_os:
                archive.unlink()
    for m in manifests.values():
        m.save()
        leftover = m.tools_dir / ".cache"
        if leftover.exists() and not any(leftover.iterdir()):
            leftover.rmdir()
    return done


def _published_checksum(src, repo, tag, asset, version):
    """Look the asset up in the publisher's checksum file, if sources.json names one."""
    tmpl = src.get("checksums")
    if not tmpl:
        return None
    fname = tmpl.format(asset=asset, version=version, tag=tag)
    url = "https://github.com/%s/releases/download/%s/%s" % (repo, urllib.parse.quote(tag), urllib.parse.quote(fname))
    try:
        text, _ = get_text(url)
    except (urllib.error.URLError, OSError):
        return None
    for line in text.splitlines():
        parts = line.replace("*", " ").split()
        if len(parts) >= 2 and parts[-1] == asset and re.fullmatch(r"[0-9a-fA-F]{64}", parts[0]):
            return parts[0].lower()
        if len(parts) == 1 and re.fullmatch(r"[0-9a-fA-F]{64}", parts[0]):       # xPack: one hash per .sha file
            return parts[0].lower()
    return None
