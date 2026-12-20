"""Daily YouTube per-video stats (free YouTube Data API, same secrets as yt_comments.py).
Writes yt-stats/videos.json: every upload with title, privacy, publishedAt/publishAt, duration, views, likes, comments,
and yt-stats/duplicates.json: titles uploaded more than once (7-14 Dec double uploads). ~3-5 quota units per run."""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from yt_comments import token, call, CHANNEL
tok = token()
uploads = call(tok, "GET", "channels", {"part": "contentDetails,statistics", "id": CHANNEL})["items"][0]
plist = uploads["contentDetails"]["relatedPlaylists"]["uploads"]
ids, page = [], None
while True:
    p = {"part": "contentDetails", "playlistId": plist, "maxResults": 50}
    if page: p["pageToken"] = page
    r = call(tok, "GET", "playlistItems", p)
    ids += [i["contentDetails"]["videoId"] for i in r.get("items", [])]
    page = r.get("nextPageToken")
    if not page: break
ids = list(dict.fromkeys(ids))  # playlist can list a video twice
out = []
for k in range(0, len(ids), 50):
    r = call(tok, "GET", "videos", {"part": "snippet,statistics,status,contentDetails", "id": ",".join(ids[k:k+50])})
    for v in r.get("items", []):
        s, st, ss = v["snippet"], v.get("statistics", {}), v["status"]
        out.append({"videoId": v["id"], "title": s["title"], "publishedAt": s.get("publishedAt"), "publishAt": ss.get("publishAt"),
                    "privacy": ss.get("privacyStatus"), "duration": v["contentDetails"].get("duration"),
                    "views": int(st.get("viewCount", 0)), "likes": int(st.get("likeCount", 0)), "comments": int(st.get("commentCount", 0))})
out.sort(key=lambda x: x["publishedAt"] or "", reverse=True)
os.makedirs("yt-stats", exist_ok=True)
json.dump({"channel": uploads.get("statistics"), "videos": out}, open("yt-stats/videos.json", "w"), indent=1, ensure_ascii=False)
dup = {}
for v in out: dup.setdefault(v["title"], []).append({k: v[k] for k in ("videoId", "privacy", "views", "publishedAt")})
json.dump({t: l for t, l in dup.items() if len(l) > 1}, open("yt-stats/duplicates.json", "w"), indent=1, ensure_ascii=False)
print(len(out), "videos;", sum(1 for l in dup.values() if len(l) > 1), "duplicated titles")
