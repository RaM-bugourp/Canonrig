import os
import stat
import zipfile
from pathlib import Path
from .errors import CANONRIGError
from .util import sha256_file, valid_relpath, portable_path_key

MAX_FILES = 512
MAX_FILE = 2 * 1024 * 1024
MAX_TOTAL = 16 * 1024 * 1024


def _safe_blob(name, data, files, total):
    if not valid_relpath(name):
        raise CANONRIGError(f"unsafe archive path: {name!r}")
    if portable_path_key(name) in {portable_path_key(x) for x in files}:
        raise CANONRIGError(f"duplicate archive member: {name}")
    if len(data) > MAX_FILE or total + len(data) > MAX_TOTAL:
        raise CANONRIGError("archive size limit exceeded")
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise CANONRIGError(f"non-UTF-8 file: {name}") from exc


def _register(name, directory, members, spellings):
    if not valid_relpath(name):
        raise CANONRIGError(f"unsafe archive path: {name!r}")
    key = portable_path_key(name)
    if key in members:
        raise CANONRIGError(f"duplicate archive member: {name}")
    parts = name.split("/")
    for index in range(1, len(parts) + 1):
        prefix = "/".join(parts[:index])
        prefix_key = portable_path_key(prefix)
        if prefix_key in spellings and spellings[prefix_key] != prefix:
            raise CANONRIGError(f"case/Unicode archive collision: {name}")
        spellings[prefix_key] = prefix
        if index < len(parts) and members.get(prefix_key) == "file":
            raise CANONRIGError(f"file/directory archive collision: {name}")
    if not directory and any(k.startswith(key + "/") for k in members):
        raise CANONRIGError(f"file/directory archive collision: {name}")
    members[key] = "directory" if directory else "file"


def _reject_link(path):
    info = path.lstat()
    if path.is_symlink() or (os.name == "nt" and info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT):
        raise CANONRIGError("snapshot path contains symlink or reparse point")


def load_snapshot(manifest):
    mp = Path(manifest["_manifest_path"])
    relative = manifest["source"]["path"]
    if not valid_relpath(relative):
        raise CANONRIGError("unsafe snapshot source path")
    base = mp.parent.resolve()
    source = base
    for part in relative.split("/"):
        source = source / part
        if source.exists() or source.is_symlink():
            _reject_link(source)
    source = source.resolve()
    if not source.is_relative_to(base):
        raise CANONRIGError("snapshot source escapes manifest directory")
    expected = manifest["source"]["sha256"]
    files = {}
    total = 0
    members, spellings = {}, {}
    if manifest["source"]["type"] == "zip":
        if not source.is_file():
            raise CANONRIGError(f"source ZIP missing: {source}")
        if expected and sha256_file(source) != expected:
            raise CANONRIGError("source ZIP hash mismatch")
        try:
            with zipfile.ZipFile(source) as archive:
                infos = archive.infolist()
                if len(infos) > MAX_FILES:
                    raise CANONRIGError("archive member limit exceeded")
                # Validate every member before reading payload, including directories.
                for info in infos:
                    directory = info.is_dir()
                    name = info.filename[:-1] if directory else info.filename
                    if info.orig_filename != info.filename:
                        raise CANONRIGError("archive name contains NUL")
                    if info.flag_bits & 1:
                        raise CANONRIGError("encrypted archive member")
                    kind = stat.S_IFMT(info.external_attr >> 16)
                    if kind not in (0, stat.S_IFREG, stat.S_IFDIR) or (kind == stat.S_IFDIR and not directory):
                        raise CANONRIGError("nonregular archive member")
                    _register(name, directory, members, spellings)
                    if directory:
                        if info.file_size:
                            raise CANONRIGError("directory archive member contains data")
                        continue
                    if info.file_size > MAX_FILE or total + info.file_size > MAX_TOTAL:
                        raise CANONRIGError("archive size limit exceeded")
                    total += info.file_size
                total = 0
                for info in infos:
                    if info.is_dir():
                        continue
                    data = archive.read(info)
                    files[info.filename] = _safe_blob(info.filename, data, files, total)
                    total += len(data)
        except zipfile.BadZipFile as exc:
            raise CANONRIGError("invalid ZIP") from exc
    else:
        if not source.is_dir():
            raise CANONRIGError(f"source directory missing: {source}")
        for folder, directories, filenames in os.walk(source, followlinks=False):
            for entry in sorted(directories + filenames):
                path = Path(folder) / entry
                _reject_link(path)
                directory = path.is_dir()
                name = path.relative_to(source).as_posix()
                _register(name, directory, members, spellings)
                if len(members) > MAX_FILES:
                    raise CANONRIGError("snapshot member limit exceeded")
                if directory:
                    continue
                if not path.is_file():
                    raise CANONRIGError("nonregular snapshot member")
                if path.stat().st_size > MAX_FILE:
                    raise CANONRIGError("snapshot file size limit exceeded")
                data = path.read_bytes()
                files[name] = _safe_blob(name, data, files, total)
                total += len(data)
        if expected:
            raise CANONRIGError("directory snapshots use an empty sha256; content is hashed in the run")
    return files
