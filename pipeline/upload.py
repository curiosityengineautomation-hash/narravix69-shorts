"""Posting to YouTube Shorts, Instagram Reels and TikTok through their official APIs."""
import os
import time

import requests

from . import config


def caption_text(plan):
    tags = " ".join("#" + h for h in plan["hashtags"])
    desc = plan.get("description") or ""
    tail = "" if plan.get("format") == "long" else " #shorts"
    return f"{plan['title']}\n\n{desc}\n\nSubscribe to @Curiosity-Engine-x7i for more.\n\n{tags}{tail}".replace("\n\n\n\n", "\n\n")


# ---------------------------------------------------------------- YouTube
def youtube(path, plan, privacy="public"):
    if not (config.YT_CLIENT_ID and config.YT_CLIENT_SECRET and config.YT_REFRESH_TOKEN):
        return {"ok": False, "skipped": True, "msg": "YouTube secrets missing"}
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    creds = Credentials(None, refresh_token=config.YT_REFRESH_TOKEN, client_id=config.YT_CLIENT_ID,
                        client_secret=config.YT_CLIENT_SECRET, token_uri="https://oauth2.googleapis.com/token",
                        scopes=None)  # use whatever the saved key allows
    yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
    is_long = plan.get("format") == "long"
    yt_title = plan["title"][:100] if is_long else (plan["title"] + " #Shorts")[:100]
    body = {"snippet": {"title": yt_title, "description": caption_text(plan),
                        "tags": plan["hashtags"], "categoryId": "24"},
            "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False,
                       "containsSyntheticMedia": False}}
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(str(path), mimetype="video/mp4", resumable=True))
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    vid = resp["id"]
    status = resp.get("status", {}).get("privacyStatus")
    note = "" if status == privacy else f" (YouTube set it to {status}: the Google project needs the API audit before uploads can be public)"
    yt_url = f"https://www.youtube.com/watch?v={vid}" if is_long else f"https://youtube.com/shorts/{vid}"
    return {"ok": True, "url": yt_url, "msg": f"YouTube: {status}{note}"}


# --------------------------------------------------------------- Instagram
def instagram(path, plan):
    if not (config.IG_USER_ID and config.IG_ACCESS_TOKEN):
        return {"ok": False, "skipped": True, "msg": "Instagram secrets missing"}
    g = f"https://graph.facebook.com/{config.GRAPH_VERSION}"
    tok = config.IG_ACCESS_TOKEN
    r = requests.post(f"{g}/{config.IG_USER_ID}/media", data={
        "media_type": "REELS", "upload_type": "resumable", "caption": caption_text(plan),
        "share_to_feed": "true", "access_token": tok}, timeout=60)
    if not r.ok:
        raise RuntimeError(f"Instagram {r.status_code}: {r.text[:400]}")
    cid = r.json()["id"]
    size = os.path.getsize(path)
    with open(path, "rb") as f:
        body = f.read()
    up = requests.post(f"https://rupload.facebook.com/ig-api-upload/{config.GRAPH_VERSION}/{cid}",
                       headers={"Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(size),
                                "Content-Type": "application/octet-stream"},
                       data=body, timeout=600)
    if not up.ok:
        raise RuntimeError(f"Instagram upload {up.status_code}: {up.text[:400]}")
    for _ in range(60):
        st = requests.get(f"{g}/{cid}", params={"fields": "status_code,status", "access_token": tok}, timeout=30).json()
        code = st.get("status_code")
        if code == "FINISHED":
            break
        if code in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram processing failed: {st}")
        time.sleep(10)
    pub = requests.post(f"{g}/{config.IG_USER_ID}/media_publish", data={"creation_id": cid, "access_token": tok}, timeout=60)
    if not pub.ok:
        raise RuntimeError(f"Instagram publish {pub.status_code}: {pub.text[:400]}")
    mid = pub.json()["id"]
    link = requests.get(f"{g}/{mid}", params={"fields": "permalink", "access_token": tok}, timeout=30).json().get("permalink", "")
    return {"ok": True, "url": link, "msg": "Instagram: published"}


def instagram_token_days_left():
    """Warn before the 60-day token expires."""
    try:
        r = requests.get(f"https://graph.facebook.com/{config.GRAPH_VERSION}/debug_token",
                         params={"input_token": config.IG_ACCESS_TOKEN, "access_token": config.IG_ACCESS_TOKEN}, timeout=30).json()
        exp = r.get("data", {}).get("expires_at", 0)
        return None if not exp else (exp - time.time()) / 86400
    except Exception:  # noqa: BLE001
        return None


# ------------------------------------------------------------------ TikTok
TIKTOK_TOKEN_FILE = "tiktok/token.enc"  # refresh token, encrypted with the TikTok client secret (written by tiktok_connect.yml)


def _tiktok_refresh_token():
    """the saved refresh token: the encrypted file in the repo first, else the TIKTOK_REFRESH_TOKEN secret"""
    import subprocess
    if os.path.exists(TIKTOK_TOKEN_FILE) and config.TIKTOK_CLIENT_SECRET:
        out = subprocess.run(["openssl", "enc", "-d", "-aes-256-cbc", "-pbkdf2", "-a", "-A", "-in", TIKTOK_TOKEN_FILE, "-pass", "env:TIKTOK_CLIENT_SECRET"],
                             capture_output=True, text=True, env={**os.environ, "TIKTOK_CLIENT_SECRET": config.TIKTOK_CLIENT_SECRET})
        if out.returncode == 0 and out.stdout.strip():
            return out.stdout.strip()
    return config.TIKTOK_REFRESH_TOKEN


def _tiktok_save_refresh_token(tok):
    import subprocess
    os.makedirs(os.path.dirname(TIKTOK_TOKEN_FILE), exist_ok=True)
    subprocess.run(["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-salt", "-a", "-A", "-out", TIKTOK_TOKEN_FILE, "-pass", "env:TIKTOK_CLIENT_SECRET"],
                   input=tok, text=True, check=True, env={**os.environ, "TIKTOK_CLIENT_SECRET": config.TIKTOK_CLIENT_SECRET})


def tiktok(path, plan):
    rt = _tiktok_refresh_token() if (config.TIKTOK_CLIENT_KEY and config.TIKTOK_CLIENT_SECRET) else None
    if not rt:
        return {"ok": False, "skipped": True, "msg": "TikTok not connected yet (skipped)"}
    base = "https://open.tiktokapis.com/v2"
    tr = requests.post(f"{base}/oauth/token/", headers={"Content-Type": "application/x-www-form-urlencoded"}, data={
        "client_key": config.TIKTOK_CLIENT_KEY, "client_secret": config.TIKTOK_CLIENT_SECRET,
        "grant_type": "refresh_token", "refresh_token": rt}, timeout=30).json()
    access = tr.get("access_token")
    if not access:
        raise RuntimeError(f"TikTok token refresh failed: {tr.get('error')} {tr.get('error_description')}")
    if tr.get("refresh_token") and tr["refresh_token"] != rt:  # TikTok may rotate it: keep the new one
        _tiktok_save_refresh_token(tr["refresh_token"])
    hdr = {"Authorization": f"Bearer {access}", "Content-Type": "application/json; charset=UTF-8"}
    info = requests.post(f"{base}/post/publish/creator_info/query/", headers=hdr, timeout=30).json().get("data", {})
    opts = info.get("privacy_level_options") or ["SELF_ONLY"]
    privacy = "PUBLIC_TO_EVERYONE" if "PUBLIC_TO_EVERYONE" in opts else opts[0]
    size = os.path.getsize(path)
    # chunks: one chunk up to 64 MB, otherwise 10 MB chunks (the last one takes the remainder)
    chunk = size if size <= 64 * 1024 * 1024 else 10 * 1024 * 1024
    n = max(1, size // chunk)
    init = requests.post(f"{base}/post/publish/video/init/", headers=hdr, json={
        "post_info": {"title": caption_text(plan)[:2200], "privacy_level": privacy, "disable_duet": False,
                      "disable_comment": False, "disable_stitch": False, "video_cover_timestamp_ms": 1000,
                      "brand_content_toggle": False, "brand_organic_toggle": False, "is_aigc": False},
        "source_info": {"source": "FILE_UPLOAD", "video_size": size, "chunk_size": chunk, "total_chunk_count": n}},
        timeout=30).json()
    data = init.get("data") or {}
    if "upload_url" not in data:
        err = init.get("error") or {}
        raise RuntimeError(f"TikTok init failed: {err.get('code')} {err.get('message')}")
    with open(path, "rb") as f:
        for i in range(n):
            a = i * chunk
            b = size - 1 if i == n - 1 else a + chunk - 1
            f.seek(a)
            put = requests.put(data["upload_url"], data=f.read(b - a + 1), timeout=600, headers={
                "Content-Type": "video/mp4", "Content-Length": str(b - a + 1), "Content-Range": f"bytes {a}-{b}/{size}"})
            put.raise_for_status()
    status = ""
    for _ in range(40):  # wait for TikTok to finish processing
        time.sleep(6)
        st = requests.post(f"{base}/post/publish/status/fetch/", headers=hdr, json={"publish_id": data.get("publish_id")}, timeout=30).json()
        status = (st.get("data") or {}).get("status", "")
        if status in ("PUBLISH_COMPLETE", "FAILED"):
            break
    if status == "FAILED":
        raise RuntimeError(f"TikTok processing failed: {st}")
    note = "" if privacy == "PUBLIC_TO_EVERYONE" else " - private for now (TikTok makes posts from a not-yet-approved app private)"
    return {"ok": True, "url": "https://www.tiktok.com/@narravix69", "msg": f"TikTok: {status or 'uploaded'}, {privacy}{note}"}


def notify(text):
    url = (config.NOTIFY_WEBHOOK or "").strip()
    if not url.startswith("https://"):  # empty or not a real webhook link: just log the message
        print(text)
        return
    try:
        requests.post(url, json={"content": text[:1900], "username": "Narravix69 Pipeline"}, timeout=20)
    except Exception as e:  # noqa: BLE001
        print("notify failed:", type(e).__name__)  # never print the URL
