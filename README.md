# SpeakLab

Practice reading English scripts aloud with local speech recognition, pronunciation feedback and score history. SpeakLab compares each take with the previous reading of the same script.

## Windows quick start

1. Install 64-bit Python 3.12 with the Python launcher for Windows.
2. Clone this repository or download and extract its ZIP.
3. Double-click **Setup-SpeakLab.cmd**. The first run requires internet access for dependencies and about 500 MB of model weights. Allow extra space for the model cache and Python packages.
4. Run **Start-SpeakLab.cmd**. Open http://127.0.0.1:8769 in Chrome or Edge. Keep the server window open during practice.
5. Paste an English script (up to 300 words). Choose **Show devices** if prompted and allow microphone access. Pick an input device, then click **Start recording**. The active microphone name appears during recording and beside the replay.
6. Click **Stop & score** within three minutes. Review highlighted words, listen to your take and record again. You can also import an audio file under 50 MB.

Use the same browser profile for comparisons. The optional Listen feature needs an installed local English speech voice. Close the server window to stop SpeakLab. This is a local application. GitHub hosts only its source code.

## Runtime

The Python 3.12 environment is in %LOCALAPPDATA%\SpeakLab\venv. Package versions are listed in requirements.txt. The local server expects these models before launch.

- [Faster Whisper base.en](https://huggingface.co/Systran/faster-whisper-base.en) in the Hugging Face cache for English transcription.
- [Speako](https://huggingface.co/robg/speako-phoneme-recognizer) onnx/model_quantized.onnx in %LOCALAPPDATA%\SpeakLab\phones.onnx with SHA256 1E03FC69AA5BE1F365A94FFA17C060FEAFDADB626B8A662B7BA6B36CB9F0577E.

## Reading reports

The app compares the whole sound sequence with CMUdict using edit distance. Word highlights are approximate. Words outside the dictionary can affect adjacent matches. An omitted phrase can affect both word and pronunciation scores.

Compare readings in similar conditions. Delivery reflects pacing, pauses and recording level. Pitch variation is informational. Scoring weights have not been calibrated against human raters.

The browser keeps up to 100 reports with scripts and transcripts in local storage. Audio is available for immediate replay only. The project folder does not include models or reports.
