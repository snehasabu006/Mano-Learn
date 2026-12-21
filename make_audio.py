"""Run ONCE (needs internet):  python make_audio.py
Creates audio/<name>.mp3 for every sentence in texts.py.  Use --force to redo all."""
import sys
import time
from pathlib import Path

from gtts import gTTS

from texts import PHRASES

OUT = Path(__file__).resolve().parent / "audio"
OUT.mkdir(exist_ok=True)
force = "--force" in sys.argv

for i, (key, (spoken, _)) in enumerate(PHRASES.items(), 1):
    path = OUT / f"{key}.mp3"
    if path.exists() and not force:
        continue
    try:
        gTTS(text=spoken, lang="ml").save(str(path))
        print(f"[{i}/{len(PHRASES)}] {path.name}")
        time.sleep(0.3)
    except Exception as exc:
        print("FAILED", path.name, exc)
print("Done.")