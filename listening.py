"""Local listening-quality estimates using Microsoft's DNSMOS P.835 model."""
from functools import cache
from pathlib import Path
import hashlib
import os
import numpy as np
import onnxruntime as ort

MODEL = Path(os.environ["LOCALAPPDATA"]) / "SpeakLab" / "dnsmos.onnx"
URL = ("https://raw.githubusercontent.com/microsoft/DNS-Challenge/"
       "785ab12275d5cf9341c5e946b0eee9f8825ece3b/DNSMOS/DNSMOS/sig_bak_ovr.onnx")
SHA = "269fbebdb513aa23cddfbb593542ecc540284a91849ac50516870e1ac78f6edd"
WINDOW = 144160  # 9.01 seconds at 16 kHz
# Standard (non-personalized) calibration from Microsoft DNS-Challenge,
# DNSMOS/dnsmos_local.py. See README for attribution and license.
CALIBRATION = [
    [-.08397278, 1.22083953, .0052439],
    [-.13166888, 1.60915514, -.39604546],
    [-.06766283, 1.11546468, .04602535],
]


def verified(data):
    return hashlib.sha256(data).hexdigest() == SHA


def install():
    from urllib.request import urlopen
    if not MODEL.exists() or not verified(MODEL.read_bytes()):
        with urlopen(URL, timeout=45) as response:
            data = response.read(2_000_000)
        if not verified(data):
            raise RuntimeError("Unexpected DNSMOS checksum")
        temp = MODEL.with_suffix(".tmp")
        temp.write_bytes(data)
        temp.replace(MODEL)
    session()


@cache
def session():
    data = MODEL.read_bytes()
    if not verified(data):
        raise ValueError("DNSMOS checksum mismatch")
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    return ort.InferenceSession(data, options, providers=["CPUExecutionProvider"])


def estimate(samples, speech_seconds):
    if speech_seconds < 3:
        return {"status": "short"}
    try:
        model = session()
        # Cover the take evenly with overlapping windows. Repeat short clips.
        x = np.resize(samples, WINDOW) if len(samples) < WINDOW else samples
        count = 1 + int(np.ceil((len(x) - WINDOW) / 80000))
        scores = []
        for start in np.linspace(0, len(x) - WINDOW, count, dtype=int):
            clip = x[start:start + WINDOW].astype(np.float32, copy=False)
            raw = model.run(None, {"input_1": clip[None]})[0][0]
            scores.append([np.polyval(c, v) for c, v in zip(CALIBRATION, raw)])
        means = np.mean(scores, axis=0)
        if not np.isfinite(means).all():
            raise ValueError("Invalid quality estimates")
        result = {k: round(float(np.clip(v, 1, 5)), 2)
                  for k, v in zip(("speech", "background", "overall"), means)}
        return dict(result, status="ok", repeated=len(samples) < WINDOW)
    except Exception:
        # An optional model failure must not discard a completed reading.
        import traceback
        traceback.print_exc()
        return {"status": "unavailable"}
