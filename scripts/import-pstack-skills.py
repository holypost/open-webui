#!/usr/bin/env python3
"""Import every pstack Agent Skill into Open WebUI, one skill at a time.

Open WebUI stores SKILL.md bundles as chat instructions. Cursor orchestration
(playbooks, Task subagents, /poteto-mode) will not run after import.

  WEBUI_URL=http://localhost:9090 WEBUI_TOKEN=... python3 scripts/import-pstack-skills.py
  python3 scripts/import-pstack-skills.py --dry-run
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

SKIP_DIR_NAMES = {".git", "__pycache__", "node_modules", ".venv"}
SKIP_FILE_NAMES = {".ds_store", ".gitignore"}
DEFAULT_PSTACK_SKILLS = Path.home() / ".claude/plugins/cache/cursor-plugins/pstack/0.15.51/skills"
FRONTMATTER = re.compile(r"\A---\s*\n(.*?)\n---\s*", re.DOTALL)


def parse_frontmatter(text: str) -> dict[str, str]:
    match = FRONTMATTER.match(text)
    if not match:
        return {}
    meta: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ":" not in line or line.lstrip().startswith("#"):
            continue
        key, value = line.split(":", 1)
        key = key.strip()
        value = value.strip().strip("\"'")
        if key in {"name", "description"}:
            meta[key] = value
    return meta


def slug_id(name: str) -> str:
    slug = re.sub(r"[^a-z0-9_-]+", "-", name.lower()).strip("-")
    return slug or "imported-skill"


def iter_skill_dirs(root: Path) -> list[Path]:
    dirs = []
    for path in sorted(root.iterdir()):
        if path.is_dir() and (path / "SKILL.md").is_file():
            dirs.append(path)
    return dirs


def pack_skill(skill_dir: Path) -> dict:
    files: list[dict] = []
    for path in sorted(skill_dir.rglob("*")):
        if not path.is_file():
            continue
        if any(part in SKIP_DIR_NAMES for part in path.parts):
            continue
        if path.name.lower() in SKIP_FILE_NAMES:
            continue
        rel = path.relative_to(skill_dir).as_posix()
        data = path.read_bytes()
        if b"\x00" in data:
            continue
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            continue
        files.append({"path": rel, "content": text})
    skill_md = next(f["content"] for f in files if f["path"] == "SKILL.md")
    meta = parse_frontmatter(skill_md)
    name = meta.get("name") or skill_dir.name
    return {
        "id": slug_id(skill_dir.name),
        "name": name,
        "description": meta.get("description") or "",
        "files": files,
        "is_active": True,
        "access_grants": [],
        "commit_message": f"Import pstack skill {skill_dir.name}",
    }


def request(url: str, token: str, method: str, path: str, body: dict | None = None) -> tuple[int, dict | str]:
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        url.rstrip("/") + path,
        data=data,
        method=method,
        headers={
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as response:
            payload = response.read().decode("utf-8")
            return response.status, json.loads(payload) if payload else {}
    except urllib.error.HTTPError as error:
        raw = error.read().decode("utf-8", errors="replace")
        try:
            return error.code, json.loads(raw)
        except json.JSONDecodeError:
            return error.code, raw


def detail_message(payload: dict | str) -> str:
    if isinstance(payload, str):
        return payload
    detail = payload.get("detail", payload)
    if isinstance(detail, list):
        return "; ".join(str(item.get("msg", item)) for item in detail)
    return str(detail)


def import_one(base: str, token: str, package: dict, replace: bool) -> str:
    status, payload = request(base, token, "POST", "/api/v1/skills/create", package)
    if status in (200, 201) and isinstance(payload, dict) and payload.get("id"):
        return f"created {payload['id']}"
    taken = status in (400, 409)
    if not (taken and replace):
        raise RuntimeError(f"create failed ({status}): {detail_message(payload)}")
    skill_id = package["id"]
    get_status, existing = request(base, token, "GET", f"/api/v1/skills/id/{skill_id}")
    if get_status != 200 or not isinstance(existing, dict):
        raise RuntimeError(f"lookup failed ({get_status}): {detail_message(existing)}")
    update_body = {
        **package,
        "expected_version_id": existing.get("version_id"),
        "access_grants": None,
    }
    up_status, updated = request(base, token, "POST", f"/api/v1/skills/id/{skill_id}/update", update_body)
    if up_status != 200:
        raise RuntimeError(f"replace failed ({up_status}): {detail_message(updated)}")
    return f"replaced {skill_id}"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        type=Path,
        default=Path(os.environ.get("PSTACK_SKILLS", DEFAULT_PSTACK_SKILLS)),
        help="Directory of pstack skill folders",
    )
    parser.add_argument(
        "--url",
        default=os.environ.get("WEBUI_URL", "http://localhost:9090"),
        help="Open WebUI origin (backend or Vite proxy)",
    )
    parser.add_argument("--token", default=os.environ.get("WEBUI_TOKEN", ""), help="Bearer token")
    parser.add_argument("--replace", action="store_true", help="Overwrite skills that already exist")
    parser.add_argument("--dry-run", action="store_true", help="Pack and list skills without calling the API")
    args = parser.parse_args()

    if not args.source.is_dir():
        print(f"skills directory not found: {args.source}", file=sys.stderr)
        return 1
    packages = [pack_skill(path) for path in iter_skill_dirs(args.source)]
    if not packages:
        print(f"no SKILL.md folders under {args.source}", file=sys.stderr)
        return 1

    print(f"{len(packages)} skills in {args.source}")
    for package in packages:
        print(f"  {package['id']}  {len(package['files'])} files  {package['name']}")

    if args.dry_run:
        return 0
    if not args.token:
        print("set WEBUI_TOKEN or pass --token (copy from localStorage.token)", file=sys.stderr)
        return 1

    failed = 0
    for package in packages:
        try:
            result = import_one(args.url, args.token, package, args.replace)
            print(f"ok  {result}")
        except Exception as error:
            failed += 1
            print(f"err {package['id']}: {error}", file=sys.stderr)
    print(f"done: {len(packages) - failed} saved, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
