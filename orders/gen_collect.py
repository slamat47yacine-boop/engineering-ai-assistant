import hashlib
import os
import re
import shutil
from datetime import datetime
from pathlib import Path

SIZE_RE = re.compile(r"^(\d+(?:\.\d+)?)([KMGkmg]?)$")
SFX_RE = re.compile(r"^(pdf|epub|mobi|djvu)?(\d{1,4})?$")

def _parse_size(val: str) -> int:
    m = SIZE_RE.match(val.strip())
    if not m:
        raise ValueError(f"E-ARGS: invalid size '{val}' (use e.g. 500K, 10M, 1G)")
    num = float(m.group(1))
    unit = m.group(2).upper()
    mult = {"": 1, "K": 1024, "M": 1024**2, "G": 1024**3}[unit]
    return int(num * mult)

def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

def _safe_folder(text: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]+", "_", text.strip().lower()).strip("_") or "all"

def handle_collect(ast: dict, root: Path) -> str:
    kw = ast["args"][0][0].strip()
    sfx = ast["suffix"]
    flags = ast["flags"]
    is_dry = bool(flags.get("dry"))

    m = SFX_RE.fullmatch(sfx)
    if not m:
        raise ValueError(f"E-SUFFIX: invalid Collect suffix '{sfx}'")
    sfx_ext, sfx_top = m.group(1), m.group(2)

    exts = set()
    if sfx_ext:
        exts.add(f".{sfx_ext.lower()}")
    if "ext" in flags:
        for e in flags["ext"].split(","):
            e = e.strip().lower().lstrip(".")
            if e:
                exts.add(f".{e}")
    if not exts:
        exts = {".pdf", ".epub", ".mobi", ".djvu"}

    top = int(flags.get("top", sfx_top or 50))
    sort_by = flags.get("sort", "name").lower()
    if sort_by not in ("name", "size", "mtime"):
        raise ValueError(f"E-FLAG: invalid -sort='{sort_by}' (use name|size|mtime)")

    act = flags.get("act", "list").lower()
    if act not in ("list", "copy"):
        raise ValueError(f"E-FLAG: invalid -act='{act}' (use list|copy)")

    search_root = Path(flags["root"]).expanduser() if "root" in flags else Path.home()
    dest_dir = Path(flags["dest"]).expanduser() if "dest" in flags else (root / "outputs" / "collected" / _safe_folder(kw))
    min_bytes = _parse_size(flags["min"]) if "min" in flags else None
    max_bytes = _parse_size(flags["max"]) if "max" in flags else None
    dedupe = bool(flags.get("dedupe"))

    if is_dry:
        return (
            f"[DRY] Collect kw={kw!r} root={search_root} exts={sorted(exts)} "
            f"top={top} sort={sort_by} min={min_bytes} max={max_bytes} "
            f"dedupe={dedupe} act={act} dest={dest_dir}"
        )

    if not search_root.exists():
        raise FileNotFoundError(f"E-NOFILE: search root does not exist: {search_root}")

    kw_low = kw.lower()
    skip_dirs = {".venv", "venv", ".git", "__pycache__", "node_modules", ".cache"}
    matches = []

    for dirpath, dirnames, filenames in os.walk(search_root):
        dirnames[:] = [d for d in dirnames if d not in skip_dirs and not d.startswith(".")]
        for fname in filenames:
            p = Path(dirpath) / fname
            if p.suffix.lower() not in exts:
                continue
            if kw_low and kw_low not in fname.lower():
                continue
            try:
                st = p.stat()
            except OSError:
                continue
            if min_bytes is not None and st.st_size < min_bytes:
                continue
            if max_bytes is not None and st.st_size > max_bytes:
                continue
            matches.append((p, st.st_size, st.st_mtime))

    if sort_by == "name":
        matches.sort(key=lambda x: x[0].name.lower())
    elif sort_by == "size":
        matches.sort(key=lambda x: x[1], reverse=True)
    else:
        matches.sort(key=lambda x: x[2], reverse=True)

    if dedupe:
        seen = set()
        unique = []
        for item in matches:
            digest = _sha256(item[0])
            if digest not in seen:
                seen.add(digest)
                unique.append(item)
        matches = unique

    matches = matches[:top]
    if not matches:
        return f"No files matched kw={kw!r} in {search_root} (exts={sorted(exts)})"

    lines = [f"Found {len(matches)} file(s) in {search_root}:"]
    for idx, (p, sz, mt) in enumerate(matches, start=1):
        sz_mb = sz / (1024**2)
        dt = datetime.fromtimestamp(mt).strftime("%Y-%m-%d")
        lines.append(f"  {idx:2d}. {p.name}  ({sz_mb:.2f} MB, {dt})  -> {p}")

    if act == "copy":
        dest_dir.mkdir(parents=True, exist_ok=True)
        copied = 0
        for p, _, _ in matches:
            target = dest_dir / p.name
            if target.exists():
                stem, suf = p.stem, p.suffix
                k = 1
                while (dest_dir / f"{stem}_{k}{suf}").exists():
                    k += 1
                target = dest_dir / f"{stem}_{k}{suf}"
            shutil.copy2(p, target)
            copied += 1
        lines.append(f"\n[COPIED] {copied} file(s) to {dest_dir}")

    return "\n".join(lines)
