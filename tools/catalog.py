import argparse
import os
import hashlib
import io
import json
import re
import sys
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / "catalog.json"
VERIFIED = ROOT / "verified.json"
DOWNLOADS = ROOT / "downloads.json"
OWNER = "war3l"
ID_RE = r"[a-z0-9][a-z0-9_-]{1,63}"
LOGIN_RE = r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})"
TAG_RE = r"[a-z0-9][a-z0-9-]{0,23}"
MAX_TAGS = 8
RELEASE_RE = r"https://github\.com/([^/]+)/([^/]+)/releases/download/([^/]+)/([^/]+)"
KINDS = ("ftl", "game", "external")
INTEGRATIONS = ("cyberpunk-2077",)
MAX_ZIP = 80 * 1024 * 1024
FIELDS = {
    "Add-on ID": "id",
    "Name": "name",
    "Version": "version",
    "Type": "type",
    "Description": "description",
    "ZIP download link": "download_url",
    "Page or source code (optional)": "homepage",
    "Image link (optional)": "image",
    "Install notes (optional)": "instructions",
    "Tags (optional)": "tags",
}


class Problem(Exception):
    pass


def load(path):
    try:
        return json.loads(Path(path).read_text("utf-8"))
    except (OSError, ValueError):
        return {"addons": []}


def verified_users():
    data = load(VERIFIED)
    users = data.get("users", []) if isinstance(data, dict) else []
    return {u.lower() for u in users if isinstance(u, str)} | {OWNER}


def https(url, field, required=False):
    if not url:
        if required:
            raise Problem(f"{field} is missing")
        return
    if urlsplit(url).scheme != "https":
        raise Problem(f"{field} must be an https link")


def fetch(url):
    req = urllib.request.Request(
        url, headers={"User-Agent": "FollowTheLyrics-Addons-Check"}
    )
    with urllib.request.urlopen(req, timeout=60) as reply:
        data = reply.read(MAX_ZIP + 1)
    if len(data) > MAX_ZIP:
        raise Problem("the ZIP is bigger than 80 MB")
    return data


def check_zip(entry, data):
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as exc:
        raise Problem("the download is not a ZIP file") from exc
    names = z.namelist()
    if entry["type"] == "external":
        return
    if "manifest.json" not in names:
        raise Problem("manifest.json must be at the root of the ZIP")
    try:
        manifest = json.loads(z.read("manifest.json"))
    except ValueError as exc:
        raise Problem("manifest.json is not valid JSON") from exc
    for key in ("id", "version"):
        if manifest.get(key) != entry[key]:
            raise Problem(f"manifest.json {key} does not match the catalogue")
    if manifest.get("api_version") != 1:
        raise Problem("manifest.json api_version must be 1")
    if entry["type"] == "ftl" and manifest.get("entry") not in names:
        raise Problem("the entry file named in manifest.json is missing")
    for name in names:
        if name.startswith("/") or ".." in name.split("/") or "\\" in name:
            raise Problem(f"unsafe path in the ZIP: {name}")


def check_entry(entry, download=True):
    if not isinstance(entry, dict):
        raise Problem("an entry is not an object")
    ident = entry.get("id", "")
    if not re.fullmatch(ID_RE, str(ident)):
        raise Problem(f"invalid id: {ident!r}")
    for key in ("name", "version", "description", "sha256"):
        if not isinstance(entry.get(key), str) or not entry[key].strip():
            raise Problem(f"{ident}: {key} is missing")
    if not re.fullmatch(r"\d+(?:\.\d+){0,3}", entry["version"]):
        raise Problem(f"{ident}: version must look like 1.0.0")
    if entry.get("type") not in KINDS:
        raise Problem(f"{ident}: type must be one of {', '.join(KINDS)}")
    if entry["type"] == "game" and entry.get("integration") not in INTEGRATIONS:
        raise Problem(f"{ident}: unknown game integration")
    if not re.fullmatch(LOGIN_RE, str(entry.get("author", ""))):
        raise Problem(f"{ident}: author must be a GitHub username")
    https(entry.get("download_url", ""), "download_url", required=True)
    https(entry.get("homepage", ""), "homepage")
    https(entry.get("image", ""), "image")
    tags = entry.get("tags", [])
    if not isinstance(tags, list) or len(tags) > MAX_TAGS:
        raise Problem(f"{ident}: tags must be a list of up to {MAX_TAGS} tags")
    for tag in tags:
        if not isinstance(tag, str) or not re.fullmatch(TAG_RE, tag):
            raise Problem(f"{ident}: bad tag {tag!r} (lowercase letters, numbers and -)")
    if not re.fullmatch(r"[0-9a-f]{64}", entry["sha256"]):
        raise Problem(f"{ident}: sha256 must be 64 lowercase hex characters")
    if download:
        data = fetch(entry["download_url"])
        if hashlib.sha256(data).hexdigest() != entry["sha256"]:
            raise Problem(f"{ident}: sha256 does not match the download")
        check_zip(entry, data)


def changed(base, head):
    before = {e.get("id"): e for e in base.get("addons", [])}
    return [e for e in head.get("addons", []) if before.get(e.get("id")) != e]


def check(base_path, author, verified_changed):
    head = load(CATALOG)
    base = load(base_path)
    if not isinstance(head.get("addons"), list):
        raise Problem("catalog.json must have an addons list")
    ids = [e.get("id") for e in head["addons"]]
    if len(ids) != len(set(ids)):
        raise Problem("two add-ons use the same id")
    owner = author.lower() == OWNER
    if verified_changed and not owner:
        raise Problem("only the owner can change verified.json")
    before = {e.get("id"): e for e in base.get("addons", [])}
    removed = set(before) - set(ids)
    if removed and not owner:
        for ident in removed:
            if before[ident].get("author", "").lower() != author.lower():
                raise Problem(f"you can't remove {ident}, it isn't yours")
    for entry in changed(base, head):
        check_entry(entry)
        if owner:
            continue
        if entry.get("author", "").lower() != author.lower():
            raise Problem(f"{entry['id']}: author must be your account")
        old = before.get(entry["id"])
        if old and old.get("author", "").lower() != author.lower():
            raise Problem(f"{entry['id']} belongs to someone else")
        if entry["type"] == "game":
            raise Problem("game integrations are added by the owner")
    print("catalogue OK")


def parse_issue(body):
    out = {}
    for block in re.split(r"^### ", body or "", flags=re.M)[1:]:
        title, _, value = block.partition("\n")
        key = FIELDS.get(title.strip())
        if key:
            value = value.strip()
            out[key] = "" if value == "_No response_" else value
    out["type"] = out.get("type", "").split(" ", 1)[0]
    tags = []
    for raw in re.split(r"[\s,]+", out.pop("tags", "") or ""):
        tag = raw.strip().lstrip("#").lower()
        if tag and tag not in tags:
            tags.append(tag)
    if tags:
        out["tags"] = tags
    return out


def submit(issue_path, author):
    issue = json.loads(Path(issue_path).read_text("utf-8"))
    entry = parse_issue(issue.get("body", ""))
    entry["author"] = author
    url = entry.get("download_url", "")
    https(url, "ZIP download link", required=True)
    data = fetch(url)
    entry["sha256"] = hashlib.sha256(data).hexdigest()
    entry = {k: v for k, v in entry.items() if v}
    check_entry(entry, download=False)
    check_zip(entry, data)
    if entry["type"] == "game":
        raise Problem("game integrations are added by the owner")
    catalog = load(CATALOG)
    addons = catalog.setdefault("addons", [])
    for i, old in enumerate(addons):
        if old.get("id") == entry["id"]:
            if old.get("author", "").lower() != author.lower():
                raise Problem(f"the id {entry['id']} is already used by someone else")
            addons[i] = entry
            break
    else:
        addons.append(entry)
    CATALOG.write_text(
        json.dumps(catalog, indent=2, ensure_ascii=False) + "\n", "utf-8"
    )
    print(json.dumps({
        "id": entry["id"],
        "version": entry["version"],
        "verified": author.lower() in verified_users(),
    }))


def release_count(url, token):
    m = re.fullmatch(RELEASE_RE, url or "")
    if not m:
        return None
    owner, repo, tag, name = m.groups()
    headers = {
        "User-Agent": "FollowTheLyrics-Addons-Stats",
        "Accept": "application/vnd.github+json",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(
        f"https://api.github.com/repos/{owner}/{repo}/releases/tags/{tag}",
        headers=headers,
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as reply:
            release = json.loads(reply.read())
    except (OSError, ValueError):
        return None
    for asset in release.get("assets", []):
        if asset.get("name") == urllib.parse.unquote(name):
            return int(asset.get("download_count", 0))
    return None


def stats(token):
    catalog = load(CATALOG)
    old = load(DOWNLOADS)
    assets = old.get("assets") if isinstance(old.get("assets"), dict) else {}
    for entry in catalog.get("addons", []):
        url = entry.get("download_url", "")
        n = release_count(url, token)
        if n is None:
            continue
        before = assets.get(url, {}).get("count", 0)
        assets[url] = {"id": entry.get("id"), "count": max(n, before)}
    totals = {}
    for item in assets.values():
        ident = item.get("id")
        if ident:
            totals[ident] = totals.get(ident, 0) + int(item.get("count", 0))
    data = {"downloads": dict(sorted(totals.items())), "assets": dict(sorted(assets.items()))}
    DOWNLOADS.write_text(json.dumps(data, indent=2) + chr(10), "utf-8")
    print(json.dumps(data["downloads"]))


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("--base", required=True)
    c.add_argument("--author", required=True)
    c.add_argument("--verified-changed", action="store_true")
    s = sub.add_parser("submit")
    s.add_argument("--issue", required=True)
    s.add_argument("--author", required=True)
    sub.add_parser("stats")
    args = parser.parse_args()
    if args.cmd == "stats":
        stats(os.environ.get("GITHUB_TOKEN", ""))
        return 0
    try:
        if args.cmd == "check":
            check(args.base, args.author, args.verified_changed)
        else:
            submit(args.issue, args.author)
    except Problem as exc:
        print(f"Problem: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
