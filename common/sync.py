"""Sync with your own Cloudflare Worker. The whole data set has one version number."""
import hashlib
import json

import httpx

import core


def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def sync(url, token, data, state, choice=None):
    """Returns (action, new_data, new_state). action: same / pushed / pulled / conflict.
    choice ("local" or "cloud") settles a conflict."""
    url = url.strip().rstrip("/")
    if not url.startswith("https://"):
        raise ValueError("آدرس باید با https:// شروع شود")
    headers = {"Authorization": f"Bearer {token.strip()}"}
    reply = httpx.get(url, headers=headers, timeout=20)
    reply.raise_for_status()
    remote = reply.json()
    version, seen = remote["version"], state.get("version", 0)
    if version:
        core.parse_backup(remote["data"])
    changed_here = digest(data) != state.get("digest") and any(data[k] for k in core.KEYS)
    changed_there = version != seen
    if changed_there and version and changed_here and choice is None:
        return "conflict", data, state
    if version and changed_there and (not changed_here or choice == "cloud"):
        new = core.parse_backup(remote["data"])
        return "pulled", new, {"version": version, "digest": digest(new)}
    if changed_here or (version == 0 and any(data[k] for k in core.KEYS)):
        body = {"version": version, "data": json.dumps(data, ensure_ascii=False)}
        reply = httpx.put(url, headers=headers, json=body, timeout=20)
        reply.raise_for_status()
        return "pushed", data, {"version": reply.json()["version"], "digest": digest(data)}
    return "same", data, state
