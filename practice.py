"""Isolated word practice, independent of the reading score."""
import re
import numpy as np
from rapidfuzz.distance import Levenshtein
from faster_whisper.vad import get_speech_timestamps, VadOptions

# Each cue includes an example word. The phone labels come from CMUdict.
CUES = {
    "AA": "Open your mouth for the vowel in father.",
    "AE": "Use the short, open vowel in cat.",
    "AH": "Use the vowel in cup.",
    "AO": "Listen for the vowel in thought.",
    "AW": "Start open and round your lips as in now.",
    "AY": "Glide from an open vowel toward ee as in my.",
    "EH": "Use the short vowel in bed.",
    "ER": "Use the r-colored vowel in bird.",
    "EY": "Glide through the vowel in day.",
    "IH": "Keep the vowel short and relaxed as in sit.",
    "IY": "Try the ee sound in see.",
    "OW": "Round your lips toward the end as in go.",
    "OY": "Start rounded and glide toward ee as in boy.",
    "UH": "Relax your lips for the vowel in book.",
    "UW": "Round your lips for the oo sound in food.",
    "B": "Close your lips and release with voice as in bat.",
    "CH": "Try the opening sound in chair, starting with a brief stop.",
    "D": "Touch the ridge behind your upper teeth as in day.",
    "DH": "Rest your tongue lightly between your teeth and add voice as in this.",
    "F": "Touch your upper teeth to your lower lip and blow as in fan.",
    "G": "Release the back of your tongue with voice as in go.",
    "HH": "Let air flow gently as in hat.",
    "JH": "Try the voiced opening sound in jump.",
    "K": "Release the back of your tongue as in key.",
    "L": "Touch your tongue behind your upper teeth as in light.",
    "M": "Close your lips and hum as in moon.",
    "N": "Touch the ridge behind your teeth and hum as in no.",
    "NG": "Raise the back of your tongue as at the end of sing.",
    "P": "Close both lips and release air as in pen.",
    "R": "Keep the tongue off the roof of your mouth as in red.",
    "S": "Let air hiss gently through a narrow gap as in sun.",
    "SH": "Round your lips slightly as in shoe.",
    "T": "Release your tongue from behind your top teeth as in tea.",
    "TH": "Let air pass over your tongue between your teeth as in think.",
    "V": "Touch upper teeth to lower lip and add voice as in van.",
    "W": "Round your lips, then release as in wet.",
    "Y": "Start with the glide in yes.",
    "Z": "Add a buzz to the s sound as in zoo.",
    "ZH": "Try the voiced middle sound in vision.",
}


def normalized(phones):
    return [{"AO": "AA", "ZH": "SH"}.get(p, p)
            for p in (s.rstrip("012") for s in phones)]


def compare(variants, heard):
    best = min(variants, key=lambda v: Levenshtein.normalized_distance(normalized(v), heard))
    target = normalized(best)
    focus = next((i for op, i, j in Levenshtein.editops(target, heard) if op != "insert"), None)
    if focus is None and target != heard:
        tip = "An extra sound may have slipped in. Listen slowly, then repeat without adding a vowel."
    elif focus is None:
        tip = "The sounds matched. Now repeat the word in its original phrase."
    else:
        phone = best[focus]
        tip = ("Use a light, unstressed vowel as in the first syllable of about."
               if phone == "AH0" else CUES.get(phone.rstrip("012"), "Listen and repeat slowly."))
    return dict(score=round(100*Levenshtein.normalized_similarity(target, heard)),
                focus=focus, tip=tip, phones=best)


def word_activity(audio):
    """Wait for speech followed by a pause. A peak in level alone is insufficient."""
    if not 0 < len(audio) <= 7*16000:
        raise ValueError("Invalid word sample length.")
    spans = get_speech_timestamps(audio, VadOptions(
        threshold=.5, min_speech_duration_ms=85, min_silence_duration_ms=200,
        speech_pad_ms=0))
    finished = bool(spans and len(audio) - spans[-1]["end"] >= 3520)
    return {"speech": bool(spans), "finished": finished}


def practice(word, audio, models, recognize):
    if not re.fullmatch("[a-z]+(?:'[a-z]+)*", word) or len(word)>100:
        raise ValueError("Choose one English word.")
    if len(audio)>7*16000 or not np.isfinite(audio).all() or np.any(np.abs(audio)>2):
        raise ValueError("Try recording just one word.")
    _, model, lex = models()
    variants = lex.get(word)
    if not variants:
        return dict(phones=[], tip="No dictionary entry. Listen and compare your replay by ear.")
    if not len(audio):
        return dict(phones=variants[0], tip="Listen once, then say just the word at your normal pace.")
    spans = get_speech_timestamps(audio, VadOptions(threshold=.3, min_speech_duration_ms=65,
                                                     speech_pad_ms=140))
    if not spans:
        raise ValueError("I couldn't hear a word. Move closer and try again.")
    clip = audio[spans[0]["start"]:spans[-1]["end"]]
    heard = recognize(clip, model)
    if not heard:
        raise ValueError("No clear sounds detected. Try again.")
    return compare(variants, heard)
