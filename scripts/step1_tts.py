"""Adım 1: ElevenLabs eleven-v3 (fal.ai) ile Türkçe ses + karakter zamanlamaları.

Kullanım: python -I scripts/step1_tts.py "<replik>" <çıktı_klasörü> [ses=Sarah]
Maliyet: $0.10 / 1000 karakter (~$0.0015 / konuşma saniyesi).
"""
import json, os, sys, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for line in (ROOT / ".env").read_text().splitlines():
    k, _, v = line.partition("=")
    if k: os.environ[k.strip()] = v.strip()

import fal_client

text, out_dir = sys.argv[1], Path(sys.argv[2])
voice = sys.argv[3] if len(sys.argv) > 3 else "Sarah"
out_dir.mkdir(parents=True, exist_ok=True)

res = fal_client.subscribe(
    "fal-ai/elevenlabs/tts/eleven-v3",
    arguments={"text": text, "voice": voice, "language_code": "tr", "timestamps": True},
)
urllib.request.urlretrieve(res["audio"]["url"], out_dir / "ses.mp3")
(out_dir / "ses_zamanlamalar.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
print("ok", out_dir / "ses.mp3")
