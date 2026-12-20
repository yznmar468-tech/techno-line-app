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
    media_type = (data.get("type") or "video").strip()
    quality = (data.get("quality") or "720p").strip()

    if not url:
        return jsonify({"ok": False, "error": "missing_url"}), 400

    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            formats = []
            for f in info.get("formats") or []:
                if f.get("url"):
                    formats.append({
                        "format_id": f.get("format_id"),
                        "ext": f.get("ext"),
                        "resolution": f.get("resolution") or f.get("format_note"),
                        "vcodec": f.get("vcodec"),
                        "acodec": f.get("acodec"),
                        "url": f.get("url"),
                    })

            return jsonify({
                "ok": True,
                "title": info.get("title"),
                "duration": info.get("duration"),
                "thumbnail": info.get("thumbnail"),
                "requested_type": media_type,
                "requested_quality": quality,
                "formats": formats[:25],
            })
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
