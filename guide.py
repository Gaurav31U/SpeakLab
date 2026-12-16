"""Local streaming word cues. This decoder never contributes to grading."""
import hashlib
import json
import os
import re
import threading
import time
import zipfile
from functools import cache
from pathlib import Path
from urllib.request import urlretrieve

ROOT = Path(os.environ["LOCALAPPDATA"]) / "SpeakLab"
NAME = "vosk-model-small-en-us-0.15"
SHA = "30f26242c4eb449f948e42cb302dd7a686cb29a3423a8367f99ff41780942498"
lock = threading.Lock()
active = {}


def install():
    if not (ROOT / NAME / "am/final.mdl").exists():
        archive = ROOT / "guide.zip"
        if not archive.exists() or hashlib.sha256(archive.read_bytes()).hexdigest() != SHA:
            urlretrieve(f"https://alphacephei.com/vosk/models/{NAME}.zip", archive)
        if hashlib.sha256(archive.read_bytes()).hexdigest() != SHA:
            raise RuntimeError("Unexpected reading guide model checksum")
        with zipfile.ZipFile(archive) as z:
            z.extractall(ROOT)
        archive.unlink()
    model()


@cache
def model():
    import vosk
    vosk.SetLogLevel(-1)
    return vosk.Model(str(ROOT / NAME))


def position(words, heard):
    """Follow the spoken prefix with a small allowance for skipped words."""
    cursor = 0
    for word in heard:
        if cursor == len(words):
            break
        if word == words[cursor]:
            cursor += 1
        elif word not in words[max(0, cursor-2):cursor]:
            for i in range(cursor+1, min(cursor+4, len(words))):
                if words[i] == word:
                    cursor = i+1
                    break
    return cursor


def follow(key, script, pcm, tokenize):
    import vosk
    if not re.fullmatch("[a-f0-9-]{36}", key) or len(script) > 4000 or len(pcm) % 2:
        raise ValueError("Invalid guide request")
    with lock:
        now = time.monotonic()
        for old in list(active):
            if now - active[old]["last"] > 15:
                del active[old]
        if not pcm:
            active.pop(key, None)
            return {}
        if key not in active:
            if len(active) >= 4 or re.search(r"[0-9]{10}", script):
                raise ValueError("Guide unavailable")
            groups = re.findall("[a-z0-9]+(?:'[a-z]+)*", script.lower().replace("’", "'"))
            words, owners = [], []
            for i, group in enumerate(groups):
                parts = tokenize(group)
                words.extend(parts)
                owners.extend([i] * len(parts))
            if not words or len(groups) > 300:
                raise ValueError("Invalid script")
            grammar = json.dumps([" ".join(words), "[unk]"])
            decoder = vosk.KaldiRecognizer(model(), 16000, grammar)
            active[key] = dict(decoder=decoder, words=words, owners=owners, confirmed=[])
        state = active[key]
        state["last"] = now
        decoder = state["decoder"]
        if decoder.AcceptWaveform(pcm):
            state["confirmed"].extend(json.loads(decoder.Result())["text"].split())
            partial = []
        else:
            partial = json.loads(decoder.PartialResult())["partial"].split()
        cursor = position(state["words"], state["confirmed"] + partial)
        owners = state["owners"]
        return {"next": owners[cursor] if cursor < len(owners) else owners[-1]+1}
