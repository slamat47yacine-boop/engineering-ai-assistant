#!/usr/bin/env python3
"""Bridge DSL compiler entry point (M3: check + build)."""
from __future__ import annotations
import os
import sys
from pathlib import Path
from orders.bridge.bridge_parser import parse_source
from orders.bridge.gen.web import generate_web_project

def clean_out_path(raw: str | None, fallback_name: str) -> Path:
    if not raw:
        return Path.home() / "ai-system" / "projects" / fallback_name
    cleaned = raw.replace(" ", "")
    return Path(cleaned).expanduser()

def check_file(path: str) -> int:
    p = Path(path).expanduser()
    if not p.exists():
        print(f"E-PATH  file not found: {p}")
        return 2
    script = parse_source(p.read_text(encoding="utf-8"))
    if script.errors:
        for err in script.errors:
            print(err)
        return 1
    tracks = "+".join(script.header.tracks) if script.header else "?"
    mode = script.header.mode if script.header else "?"
    print(f"OK  {p.name}  [{tracks} {mode}]")
    print(f"    project   : {script.project}")
    print(f"    out       : {clean_out_path(script.out, p.stem)}")
    print(f"    templates : {len(script.templates)}  (default={script.default_tpl})")
    print(f"    DB tables : {'yes' if script.db else 'no'}")
    print(f"    pages     : {len(script.pages)} ({', '.join(pg.name for pg in script.pages)})")
    print(f"    eng / nn  : {len(script.engs)} / {len(script.nns)}")
    return 0

def build_file(path: str) -> int:
    p = Path(path).expanduser()
    if not p.exists():
        print(f"E-PATH  file not found: {p}")
        return 2
    script = parse_source(p.read_text(encoding="utf-8"))
    if script.errors:
        for err in script.errors:
            print(err)
        return 1

    out_dir = clean_out_path(script.out, p.stem)
    out_dir.mkdir(parents=True, exist_ok=True)
    files = generate_web_project(script)

    for rel, content in files.items():
        target = out_dir / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        if rel.endswith(".sh"):
            os.chmod(target, 0o755)

    print(f"BUILT  {p.name}  ->  {out_dir}  ({len(files)} files)")
    for rel in sorted(files):
        print(f"  + {rel}")
    print(f"\nRun with:\n  cd {out_dir} && ./run.sh")
    return 0

def main(argv: list[str]) -> int:
    if len(argv) < 3 or argv[1] not in ("check", "build"):
        print("Usage: python -m orders.gen_code <check|build> <file.bridge>")
        return 1
    if argv[1] == "check":
        return check_file(argv[2])
    return build_file(argv[2])

if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
