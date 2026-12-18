# SpeakLab

Practice reading English scripts aloud with local speech recognition, pronunciation feedback and score history. SpeakLab compares each take with the previous reading of the same script.

## Windows quick start

1. Install 64-bit Python 3.12 with the Python launcher for Windows.
2. Clone this repository or download and extract its ZIP.
3. Double-click **Setup-SpeakLab.cmd**. The first run requires internet access for dependencies and about 500 MB of model weights. Allow extra space for the model cache and Python packages.
4. Run **Start-SpeakLab.cmd**. Open http://127.0.0.1:8769 in Chrome or Edge. Keep the server window open during practice.
5. Paste an English script or choose **Open .txt** for a UTF-8 text file up to 2 MB. Choose **Show devices** if prompted and allow microphone access. Pick an input device, then click **Start recording**.
6. Click **Stop & score** to finish. Review highlighted words, listen to your take and record again. You can also import an audio file under 50 MB for the selected section (up to three minutes).

Use the same browser profile for comparisons. The optional Listen feature needs an installed local English speech voice. Close the server window to stop SpeakLab. This is a local application. GitHub hosts only its source code.

## Long scripts

Paste the whole text, including scripts of 20,000 words. SpeakLab automatically divides it into sections of up to 230 words, preferring sentence breaks. Pick a section from the menu or use Previous and Next.

Choose **Append text**, paste just the new material or open a text file, then choose **Add sections**. SpeakLab preserves existing section boundaries, scores, timing and word reports. It opens the first unscored section. For example, adding 18 sections after completing 32 shows 32/50 scored and opens section 33.

You can also use **Edit full script** or open an extended copy of the original file. Keep the existing text unchanged and add new words at the end. Changing earlier text prompts you before resetting progress.

For hands-free reading, select **Keep recording across sections** before you start. When the yellow guide reaches the end, pause briefly as the recorder switches to the next section. Earlier sections are scored in the background. If recognition falls behind, tap the current word or press **Next section**. Recording stops after three minutes in any one section. Stop & score ends the session. Only the last segment is available for immediate replay.

The browser stores one active long script, the current section and each section's latest score. The average weights scored sections by word count. Unscored sections are excluded. The last 100 individual reports are kept separately. Reopen in the same browser profile to resume. Clear history removes the saved script and reports.

## Practice flagged words

Open a scored take, scroll to **Word review** and select **Practice flagged words**. The queue groups repeated words and puts possible pronunciation mismatches before words that were missed or heard differently. These are suggestions. Names, background noise and recognition mistakes can also trigger flags.

1. Choose a word. Listen at normal or slow speed and hear it in a short excerpt from your script. Playback uses a local English system voice.
2. Select **Record word** and say it once. Local speech detection waits for speech followed by a short pause. If there are other voices nearby, select **Stop manually in noisy rooms** before recording, then press **Stop & check** when finished. The browser remembers this choice. Both modes have a four-second microphone limit.
3. Replay your attempt. The trainer compares recognized sounds with the closest CMUdict variant, highlights a sound to review when possible and suggests a way to practice. Words outside the dictionary support listening and replay only.
4. Retry and compare the latest and best sound matches. Practice does not change your script score. Scores for short words can vary substantially with a single recognition error.

This browser keeps the most recent 30 scores per word for up to 1,000 words. **Clear history** removes those scores too. The word recording is temporary and is released when you retry, switch words or close the trainer.

## Full script report

Once every section has a score, the full report appears below the last word review. Use **View full report** to return to it. Total speaking time adds the detected speech intervals from the latest scored take of each section. Longer silent gaps and earlier retries are excluded. Old reports without timing data are marked as incomplete.

Review **Missed or heard differently** for omitted words and possible substitutions, and **Pronunciation to review** for sound mismatches. The transcript cannot establish spelling. Counts show repeated flags and section numbers identify where they occurred. Choose an individual word, practice a list or use **Practice all flagged words**. The combined list includes each word once. Practice scores stay separate.

## Live reading guide

Start recording to highlight the next word in yellow. The script scrolls as you speak. Tap a word to resume from that point if you repeat a line or the highlight gets out of sync. Final scoring uses the full recording independently.

Setup installs [Vosk small English US 0.15](https://alphacephei.com/vosk/models) for live tracking. Existing users should rerun Setup-SpeakLab.cmd and restart the server. Audio streams only to the local server. If live recognition is unavailable, tap the words manually. Short recognition delays and jumps are possible, especially with names or skipped phrases.

## Runtime

The Python 3.12 environment is in %LOCALAPPDATA%\SpeakLab\venv. Package versions are listed in requirements.txt. The local server expects these models before launch.

- [Faster Whisper base.en](https://huggingface.co/Systran/faster-whisper-base.en) in the Hugging Face cache for English transcription.
- [Speako](https://huggingface.co/robg/speako-phoneme-recognizer) onnx/model_quantized.onnx in %LOCALAPPDATA%\SpeakLab\phones.onnx with SHA256 1E03FC69AA5BE1F365A94FFA17C060FEAFDADB626B8A662B7BA6B36CB9F0577E.

## Reading reports

The app compares the whole sound sequence with CMUdict using edit distance. Word highlights are approximate. Words outside the dictionary can affect adjacent matches. An omitted phrase can affect both word and pronunciation scores.

Compare readings in similar conditions. Delivery reflects pacing, pauses and recording level. Pitch variation is informational. Scoring weights have not been calibrated against human raters.

The browser keeps up to 100 reports with scripts and transcripts in local storage. Audio is available for immediate replay only. The project folder does not include models or reports.

## How you sound to a listener

Read for 10 seconds or longer. SpeakLab uses [Microsoft DNSMOS P.835](https://arxiv.org/abs/2110.01763) to estimate speech signal quality, background noise quality and overall listening quality on a 1–5 scale. Higher values are better. Compare takes recorded in similar conditions. Microphones, noise suppression and the room affect all three estimates. The tool was developed for evaluating noise suppression. It cannot judge the appeal of a voice or predict a particular person's opinion.

The app repeats short clips to fill the 9.01-second model window and averages overlapping windows across longer clips. It skips estimates below three seconds of detected speech. Pace and pitch suggestions use separate heuristics. The original practice score is unchanged.

For a human perspective, choose **Ask someone to listen** before replacing or reloading a take. Hand the device to someone nearby. The playback form hides the script and scores. Their ease-of-following and engagement ratings and optional comment stay with the report in this browser. Clear history removes the stored reports and comments. No recording is uploaded.

Existing installations can rerun Setup-SpeakLab.cmd to download the additional model, then restart the server and refresh the page. Older reports retain their original scores.

### Attribution

The [DNSMOS P.835 model and calibration coefficients](https://github.com/microsoft/DNS-Challenge/tree/785ab12275d5cf9341c5e946b0eee9f8825ece3b/DNSMOS) come from Microsoft DNS-Challenge, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). SpeakLab adapts the standard calibration and uses its own window sampling and short-clip checks. See Chandan K. A. Reddy, Vishak Gopal and Ross Cutler, *DNSMOS P.835* (2022).
