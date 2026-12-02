"""Pack a prepared Remix mod with NVIDIA's RTXIO resource packager."""

import os
from pathlib import Path
import re
import stat
import subprocess
from tempfile import TemporaryDirectory


SPLIT_SIZES_MB = (1024, 2048, 4096, 8192, 16384)
PACKAGE_MAGIC = b"\x0d\xd0\xad\xba"
PACKAGE_NAME = re.compile(r"mod\.pkg(?:\.\d+)?", re.IGNORECASE)


def _is_link(path):
    info = path.lstat()
    return path.is_symlink() or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def pack_mod_textures(mod_file, packager, split_size_mb=None):
    """Create mod.pkg in the mod directory and leave loose DDS files intact."""
    mod_file = Path(mod_file).resolve(strict=True)
    packager = Path(packager).resolve(strict=True)
    if not mod_file.is_file() or mod_file.suffix.lower() not in {".usd", ".usda", ".usdc"}:
        raise ValueError(f"Select an existing USD mod file: {mod_file}")
    if not packager.is_file() or packager.name.lower() != "rtxioresourcepackager.exe":
        raise ValueError("Select NVIDIA's RtxIoResourcePackager.exe.")
    if split_size_mb is not None and split_size_mb not in SPLIT_SIZES_MB:
        raise ValueError("Unsupported RTXIO split size.")

    root = mod_file.parent
    if any(PACKAGE_NAME.fullmatch(path.name) for path in root.iterdir()):
        raise FileExistsError(f"An RTXIO package or fragment already exists in {root}")

    textures = []
    for folder, dirs, names in os.walk(root):
        folder = Path(folder)
        dirs[:] = [name for name in dirs if not _is_link(folder / name)]
        for name in names:
            path = folder / name
            if path.suffix.lower() == ".dds" and not _is_link(path) and path.is_file():
                textures.append(path)
    if not textures:
        raise ValueError(f"No DDS textures found under {root}")

    with TemporaryDirectory(prefix=".remix-rtxio-", dir=root) as temporary:
        work = Path(temporary)
        file_list = work / "textures.txt"
        file_list.write_text("".join(f"{path}\n" for path in sorted(textures)), encoding="utf-8")
        package = work / "mod.pkg"
        args = [str(packager), "-l", str(file_list), "-o", str(package),
                "-b", str(root), "-c", "12", "-v", "-m", "8"]
        if split_size_mb is not None:
            args.extend(("--split", str(split_size_mb)))
        log_path = work / "packager.log"
        with log_path.open("wb") as log:
            result = subprocess.run(
                args, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        if result.returncode:
            with log_path.open("rb") as log:
                log.seek(max(0, log_path.stat().st_size - 8192))
                detail = log.read().decode("utf-8", errors="replace").strip()
            raise RuntimeError(f"RTXIO packager exited with code {result.returncode}. {detail}")
        if not package.is_file():
            raise RuntimeError("RTXIO packager did not create mod.pkg.")
        with package.open("rb") as stream:
            if stream.read(4) != PACKAGE_MAGIC:
                raise RuntimeError("The generated mod.pkg has an invalid RTXIO signature.")
        fragments = sorted(path for path in work.iterdir()
                           if path != package and PACKAGE_NAME.fullmatch(path.name))
        published = []
        try:
            # Publish the package root last so consumers never see it before its fragments.
            for source in (*fragments, package):
                target = root / source.name
                os.link(source, target)
                published.append(target)
        except OSError:
            for target in reversed(published):
                target.unlink()
            raise
        return tuple(published)
