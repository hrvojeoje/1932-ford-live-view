#!/usr/bin/env python3
"""
onshape_setup.py — Live-View CI/CD & FeatureScript Sync za Onshape

Ciljani dokument:
  - Document ID:  9c547b01feb4d54afb4d62b6
  - Workspace ID: 2e3ae6381f617e1023ac4d2a
  - Tab (FS):     1932_Ford_Coupe_1_14_FS

Sigurnost:
  - Nema ključeva u kodu! Čita isključivo ONSHAPE_ACCESS_KEY i ONSHAPE_SECRET_KEY
    iz varijabli okruženja (npr. GitHub Actions Secrets).
  - Nema vanjskih ovisnosti (Python standardna biblioteka).
"""

from __future__ import annotations

import argparse
import base64
import datetime as dt
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional

BASE_URL = "https://cad.onshape.com"
DOCUMENT_ID = "9c547b01feb4d54afb4d62b6"
WORKSPACE_ID = "2e3ae6381f617e1023ac4d2a"
FEATURE_STUDIO_NAME = "1932_Ford_Coupe_1_14_FS"
API_VERSION = "v6"


def get_auth_header(access_key: str, secret_key: str) -> str:
    token = f"{access_key}:{secret_key}".encode("utf-8")
    return "Basic " + base64.b64encode(token).decode("ascii")


def api_request(
    method: str,
    path: str,
    access_key: str,
    secret_key: str,
    body: Optional[Dict[str, Any]] = None,
    accept: str = "application/json",
    raw_bytes: bool = False,
) -> Any:
    url = f"{BASE_URL}{path}"
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {
        "Authorization": get_auth_header(access_key, secret_key),
        "Accept": accept,
    }
    if data is not None:
        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            payload = resp.read()
            if raw_bytes:
                return payload
            text = payload.decode("utf-8")
            return json.loads(text) if text else {}
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code} na {method} {path}: {err_body}") from exc


def list_elements(did: str, wid: str, ak: str, sk: str) -> List[Dict[str, Any]]:
    return api_request("GET", f"/api/{API_VERSION}/documents/d/{did}/w/{wid}/elements", ak, sk)


def get_feature_studio(did: str, wid: str, eid: str, ak: str, sk: str) -> Dict[str, Any]:
    return api_request("GET", f"/api/{API_VERSION}/featurestudios/d/{did}/w/{wid}/e/{eid}", ak, sk)


def create_feature_studio(did: str, wid: str, name: str, ak: str, sk: str) -> Dict[str, Any]:
    return api_request("POST", f"/api/{API_VERSION}/featurestudios/d/{did}/w/{wid}", ak, sk, body={"name": name})


def update_feature_studio(
    did: str,
    wid: str,
    eid: str,
    contents: str,
    source_microversion: str,
    ak: str,
    sk: str,
) -> Dict[str, Any]:
    return api_request(
        "POST",
        f"/api/{API_VERSION}/featurestudios/d/{did}/w/{wid}/e/{eid}",
        ak,
        sk,
        body={
            "contents": contents,
            "sourceMicroversion": source_microversion,
        },
    )


def list_parts_in_studio(did: str, wid: str, eid: str, ak: str, sk: str) -> List[Dict[str, Any]]:
    return api_request("GET", f"/api/{API_VERSION}/parts/d/{did}/w/{wid}/e/{eid}", ak, sk)


def export_partstudio_stl(did: str, wid: str, eid: str, ak: str, sk: str) -> bytes:
    path = (
        f"/api/{API_VERSION}/partstudios/d/{did}/w/{wid}/e/{eid}/stl"
        "?mode=binary&grouping=true&scale=1&units=millimeter"
    )
    return api_request("GET", path, ak, sk, accept="application/octet-stream", raw_bytes=True)


def find_element_by_name(elements: List[Dict[str, Any]], name: str) -> Optional[Dict[str, Any]]:
    for el in elements:
        if el.get("name") == name:
            return el
    return None


def sync_std_version_header(new_code: str, existing_code: str) -> str:
    m = re.search(r"FeatureScript\s+(\d+)\s*;", existing_code)
    if not m:
        return new_code
    ver = m.group(1)
    updated = re.sub(r"FeatureScript\s+\d+\s*;", f"FeatureScript {ver};", new_code, count=1)
    updated = re.sub(
        r'(import\s*\(\s*path\s*:\s*"onshape/std/(?:common|geometry)\.fs"\s*,\s*version\s*:\s*")\d+\.\d+(")',
        rf"\g<1>{ver}.0\g<2>",
        updated,
        count=1,
    )
    return updated


def sanitize_filename(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("_") or "part_studio"


def save_backup(name: str, contents: str, backup_dir: Path) -> Path:
    backup_dir.mkdir(parents=True, exist_ok=True)
    ts = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d_%H%M%S")
    out = backup_dir / f"backup_{sanitize_filename(name)}_{ts}.fs"
    out.write_text(contents, encoding="utf-8")
    return out


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Onshape Live-View pipeline: sync FeatureScripta, lista dijelova i eksport binarnog STL-a."
    )
    parser.add_argument("--did", default=os.environ.get("ONSHAPE_DID", DOCUMENT_ID))
    parser.add_argument("--wid", default=os.environ.get("ONSHAPE_WID", WORKSPACE_ID))
    parser.add_argument("--name", default=os.environ.get("ONSHAPE_FS_NAME", FEATURE_STUDIO_NAME))
    parser.add_argument("--inspect", action="store_true", help="Ispiši sve tabove i spremi backup FS-a")
    parser.add_argument("--push", type=Path, help="Pošalji lokalnu .fs datoteku u Feature Studio")
    parser.add_argument("--create-if-missing", action="store_true", help="Kreiraj FS tab ako ne postoji")
    parser.add_argument("--dry-run", action="store_true", help="Bez upisa na Onshape")
    parser.add_argument("--export-dir", type=Path, help="Direktorij za izvoz STL modela i manifesta parts.json")
    parser.add_argument("--backup-dir", type=Path, default=Path("onshape_backups"))
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if not (args.inspect or args.push or args.export_dir):
        args.inspect = True

    ak = os.environ.get("ONSHAPE_ACCESS_KEY", "").strip()
    sk = os.environ.get("ONSHAPE_SECRET_KEY", "").strip()
    if not ak or not sk:
        print(
            "GREŠKA: Postavi ONSHAPE_ACCESS_KEY i ONSHAPE_SECRET_KEY u okruženju / GitHub Secrets.",
            file=sys.stderr,
        )
        return 1

    print(f"Povezivanje na dokument {args.did} / workspace {args.wid} ...")
    elements = list_elements(args.did, args.wid, ak, sk)
    print(f"Pronađeno {len(elements)} elemenata:")
    for el in elements:
        print(f"  - {el.get('name')} [tip: {el.get('type')}, id: {el.get('id')}]")

    fs_el = find_element_by_name(elements, args.name)

    if args.inspect:
        if fs_el is None:
            print(f"Tab '{args.name}' nije pronađen.")
        else:
            data = get_feature_studio(args.did, args.wid, fs_el["id"], ak, sk)
            contents = data.get("contents", "")
            backup_path = save_backup(args.name, contents, args.backup_dir)
            print(
                f"Tab '{args.name}' (id: {fs_el['id']}, microversion: {data.get('sourceMicroversion')}) -> "
                f"{len(contents)} znakova, backup: {backup_path}"
            )

    if args.push:
        if not args.push.exists():
            print(f"GREŠKA: Datoteka ne postoji: {args.push}", file=sys.stderr)
            return 1
        new_code = args.push.read_text(encoding="utf-8")

        if fs_el is None:
            if not args.create_if_missing:
                print(
                    f"GREŠKA: Tab '{args.name}' ne postoji. Dodaj --create-if-missing.",
                    file=sys.stderr,
                )
                return 1
            if args.dry_run:
                print(f"[DRY-RUN] Kreirao bih '{args.name}' i poslao {len(new_code)} znakova.")
            else:
                created = create_feature_studio(args.did, args.wid, args.name, ak, sk)
                fs_el = created
                print(f"Kreiran Feature Studio '{args.name}' (id: {created['id']})")

        if fs_el is not None:
            eid = fs_el["id"]
            current = get_feature_studio(args.did, args.wid, eid, ak, sk)
            existing_contents = current.get("contents", "")
            source_micro = current.get("sourceMicroversion", "")
            synced_code = sync_std_version_header(new_code, existing_contents)
            if existing_contents:
                backup_path = save_backup(args.name, existing_contents, args.backup_dir)
                print(f"Backup starog FS koda: {backup_path}")
            if args.dry_run:
                print(f"[DRY-RUN] Ažurirao bih '{args.name}' (id: {eid}, {len(synced_code)} znakova).")
            else:
                res = update_feature_studio(args.did, args.wid, eid, synced_code, source_micro, ak, sk)
                print(
                    f"USPJELO: '{args.name}' ažuriran. Nova sourceMicroversion: "
                    f"{res.get('sourceMicroversion', 'n/a')}"
                )

    if args.export_dir:
        args.export_dir.mkdir(parents=True, exist_ok=True)
        part_studios = [el for el in elements if el.get("type") == "Part Studio"]
        manifest: Dict[str, Any] = {
            "documentId": args.did,
            "workspaceId": args.wid,
            "generatedAtUtc": dt.datetime.now(dt.timezone.utc).isoformat(),
            "models": [],
        }

        for idx, ps in enumerate(part_studios):
            ps_id = ps["id"]
            ps_name = ps.get("name", f"PartStudio_{idx + 1}")
            parts_raw = list_parts_in_studio(args.did, args.wid, ps_id, ak, sk)
            parts_clean = [
                {
                    "name": p.get("name"),
                    "partId": p.get("partId"),
                    "bodyType": p.get("bodyType"),
                    "isHidden": p.get("isHidden", False),
                }
                for p in parts_raw
            ]

            stl_bytes = export_partstudio_stl(args.did, args.wid, ps_id, ak, sk)
            fname = f"{sanitize_filename(ps_name)}.stl"
            out_file = args.export_dir / fname
            out_file.write_bytes(stl_bytes)

            if idx == 0:
                (args.export_dir / "latest.stl").write_bytes(stl_bytes)

            manifest["models"].append(
                {
                    "elementId": ps_id,
                    "name": ps_name,
                    "stlFile": fname,
                    "stlBytes": len(stl_bytes),
                    "partCount": len(parts_clean),
                    "parts": parts_clean,
                }
            )
            print(f"Izvezen STL: {out_file} ({len(stl_bytes)} B, dijelova: {len(parts_clean)})")

        manifest_path = args.export_dir / "parts.json"
        manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Manifest spremljen: {manifest_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
