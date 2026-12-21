import hashlib
import shutil
from pathlib import Path

VALID_TARGETS = {"pics", "refs", "data", "code"}

def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

def handle_asset(ast: dict, root: Path, session=None) -> str:
    name = ast["name"]
    args = ast["args"]
    flags = ast["flags"]
    is_dry = bool(flags.get("dry"))
    move = bool(flags.get("mv"))
    overwrite = bool(flags.get("over"))

    src = Path(args[0][0]).expanduser()
    if not src.is_absolute():
        src = (root / src).resolve() if (root / src).exists() else src.resolve()

    if name == "Pic":
        target_key = "pics"
        if session is not None and session.doc is not None:
            dest_dir = session.doc.out_dir / "figs"
        else:
            dest_dir = root / "pics"
    else:
        target_key = flags.get("to", "refs").lower()
        if target_key not in VALID_TARGETS:
            raise ValueError(f"E-FLAG: invalid -to='{target_key}' (use {sorted(VALID_TARGETS)})")
        dest_dir = root / target_key

    dest_name = args[1][0].strip() if len(args) == 2 else src.name
    if not Path(dest_name).suffix and src.suffix:
        dest_name += src.suffix
    dest = dest_dir / dest_name

    action = "MOVE" if move else "COPY"
    if is_dry:
        return f"[DRY] {name} ({action}): {src} -> {dest} (overwrite={overwrite})"

    if not src.exists():
        raise FileNotFoundError(f"E-NOFILE: source not found: {src}")

    dest_dir.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        if _sha256(src) == _sha256(dest):
            if move:
                src.unlink()
                return f"[SKIP-DUP] identical file already at {dest}; removed source"
            return f"[SKIP-DUP] identical file already exists at {dest}"
        if not overwrite:
            raise FileExistsError(f"E-EXISTS: {dest} already exists with different content (use -over to replace)")

    if move:
        shutil.move(str(src), str(dest))
    else:
        shutil.copy2(str(src), str(dest))

    return f"[{action}D] {src.name} -> {dest}"
