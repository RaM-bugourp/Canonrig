import os
import stat
import zipfile
from pathlib import Path
from .errors import CANONRIGError
from .util import sha256_file, valid_relpath

MAX_FILES = 512
MAX_FILE = 2 * 1024 * 1024
MAX_TOTAL = 16 * 1024 * 1024

def _safe_blob(name, data, files, total):
    if not valid_relpath(name): raise CANONRIGError(f"unsafe archive path: {name!r}")
    if name.casefold() in {x.casefold() for x in files}: raise CANONRIGError(f"duplicate archive member: {name}")
    if len(data) > MAX_FILE or total + len(data) > MAX_TOTAL: raise CANONRIGError("archive size limit exceeded")
    try: return data.decode("utf-8")
    except UnicodeDecodeError as e: raise CANONRIGError(f"non-UTF-8 file: {name}") from e

def load_snapshot(manifest):
    mp = Path(manifest["_manifest_path"])
    source = (mp.parent / manifest["source"]["path"]).resolve()
    expected = manifest["source"]["sha256"]
    files = {}
    total = 0
    if manifest["source"]["type"] == "zip":
        if not source.is_file(): raise CANONRIGError(f"source ZIP missing: {source}")
        if expected and sha256_file(source) != expected: raise CANONRIGError("source ZIP hash mismatch")
        try:
            with zipfile.ZipFile(source) as z:
                infos = z.infolist()
                if len(infos) > MAX_FILES: raise CANONRIGError("archive member limit exceeded")
                for i in infos:
                    if i.is_dir(): continue
                    if i.flag_bits & 1: raise CANONRIGError("encrypted archive member")
                    if stat.S_IFMT(i.external_attr >> 16) == stat.S_IFLNK: raise CANONRIGError("symlink archive member")
                    if i.file_size > MAX_FILE or total + i.file_size > MAX_TOTAL: raise CANONRIGError("archive size limit exceeded")
                    data = z.read(i)
                    files[i.filename] = _safe_blob(i.filename, data, files, total)
                    total += len(data)
        except zipfile.BadZipFile as e: raise CANONRIGError("invalid ZIP") from e
    else:
        if not source.is_dir(): raise CANONRIGError(f"source directory missing: {source}")
        for p in sorted(source.rglob("*")):
            if p.is_symlink(): raise CANONRIGError("directory snapshot contains symlink")
            if not p.is_file(): continue
            if len(files) >= MAX_FILES: raise CANONRIGError("snapshot file limit exceeded")
            name = p.relative_to(source).as_posix()
            data = p.read_bytes()
            files[name] = _safe_blob(name, data, files, total)
            total += len(data)
        if expected:
            raise CANONRIGError("directory snapshots use an empty sha256; content is hashed in the run")
    return files
