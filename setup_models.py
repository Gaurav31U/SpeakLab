"""Prepare local inference models without bundling weights in Git."""
import hashlib
import os
from pathlib import Path
import shutil
from huggingface_hub import hf_hub_download
from server import models
import listening
import guide

ROOT = Path(os.environ["LOCALAPPDATA"]) / "SpeakLab"
SHA = "1e03fc69aa5be1f365a94ffa17c060feafdadb626b8a662b7ba6b36cb9f0577e"


def verified(path):
    if not path.is_file():
        return False
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest() == SHA


if __name__ == "__main__":
    ROOT.mkdir(exist_ok=True)
    phones = ROOT / "phones.onnx"
    if not verified(phones):
        src = hf_hub_download("robg/speako-phoneme-recognizer", "onnx/model_quantized.onnx",
                              revision="ad0f63cd58fc1bb1e9c261a3b4135997a31c2e58")
        if not verified(Path(src)):
            raise RuntimeError("Unexpected phoneme model checksum")
        temp = phones.with_suffix(".part")
        shutil.copyfile(src, temp)
        temp.replace(phones)
    from faster_whisper.utils import download_model
    from huggingface_hub.errors import LocalEntryNotFoundError
    try:
        download_model("base.en", local_files_only=True)
    except LocalEntryNotFoundError:
        download_model("base.en")
    models()
    listening.install()
    guide.install()
    print("All four speech models loaded successfully.")
