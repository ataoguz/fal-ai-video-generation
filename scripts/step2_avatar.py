"""Adım 2: Kling AI Avatar v2 (fal.ai): görsel + ses -> konuşan video.

Kullanım: python -I scripts/step2_avatar.py <görsel> <ses.mp3> <çıktı.mp4> [standard|pro]
Maliyet: standard $0.0562/sn (720p, varsayılan) · pro $0.115/sn (1080p).
Not: fal_client.upload_file takılıyor/"Invalid storage type" veriyor -> girdiler data URI olarak gönderilir.
"""
import base64, json, mimetypes, os, sys, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for line in (ROOT / ".env").read_text().splitlines():
    k, _, v = line.partition("=")
    if k: os.environ[k.strip()] = v.strip()

import fal_client

image, audio, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
tier = sys.argv[4] if len(sys.argv) > 4 else "standard"

PROMPT = (
    "She speaks directly to the camera in a slightly serious, cautionary but friendly tone. "
    "Natural blinking, subtle head movement, hands relaxed at her sides. Camera static."
)


def data_uri(p: Path) -> str:
    mime = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
    return f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()


res = fal_client.subscribe(
    f"fal-ai/kling-video/ai-avatar/v2/{tier}",
    arguments={"image_url": data_uri(image), "audio_url": data_uri(audio), "prompt": PROMPT},
)
out.parent.mkdir(parents=True, exist_ok=True)
urllib.request.urlretrieve(res["video"]["url"], out)
out.with_suffix(".json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
print("ok", res.get("duration"), out)
