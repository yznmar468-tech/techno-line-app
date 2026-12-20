import os
from flask import Flask, request, jsonify
from flask_cors import CORS
import yt_dlp

app = Flask(__name__)
CORS(app)


@app.get("/")
def home():
    return jsonify({"status": "ok", "service": "techno-line-extractor"})


@app.post("/api/extract")
def extract_media():
    data = request.get_json(silent=True) or {}
    url = (data.get("url") or "").strip()
    media_type = (data.get("type") or "video").strip().lower()
    quality = (data.get("quality") or "720p").strip().lower()

    if not url:
        return jsonify({"ok": False, "error": "Missing url"}), 400

    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "extractor_args": {
            "youtube": {
                "player_client": ["android", "ios", "web"]
            }
        },
        "http_headers": {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            )
        },
    }

    cookies_file = os.environ.get("YTDLP_COOKIES_FILE", "").strip()
    if cookies_file and os.path.exists(cookies_file):
        ydl_opts["cookiefile"] = cookies_file

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400

    raw_formats = info.get("formats") or []
    formats = []

    for fmt in raw_formats:
        fmt_url = fmt.get("url")
        if not fmt_url:
            continue

        vcodec = fmt.get("vcodec") or "none"
        acodec = fmt.get("acodec") or "none"
        height = fmt.get("height")
        resolution = fmt.get("resolution") or (f"{height}p" if height else "audio")

        if media_type == "audio" and vcodec != "none":
            continue

        formats.append({
            "format_id": fmt.get("format_id"),
            "ext": fmt.get("ext"),
            "resolution": resolution,
            "height": height,
            "vcodec": vcodec,
            "acodec": acodec,
            "url": fmt_url,
        })

    if media_type != "audio":
        target_map = {"144p": 144, "240p": 240, "720p": 720, "hd": 720}
        target_h = target_map.get(quality)
        if target_h:
            formats.sort(
                key=lambda f: abs((f.get("height") or 9999) - target_h)
            )

    return jsonify({
        "ok": True,
        "title": info.get("title"),
        "duration": info.get("duration"),
        "thumbnail": info.get("thumbnail"),
        "requested_type": media_type,
        "requested_quality": quality,
        "formats": formats[:25],
    })


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
