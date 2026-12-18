import os, re, json, itertools, threading, webbrowser
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from functools import cache
import cmudict
import listening
import guide
import practice
import numpy as np
import onnxruntime as ort
from rapidfuzz.distance import Levenshtein as lev
from faster_whisper import WhisperModel
from faster_whisper.vad import get_speech_timestamps, VadOptions
from num2words import num2words

HOME = Path(os.environ["LOCALAPPDATA"]) / "SpeakLab"
URL = "http://127.0.0.1:8769"
LOCK = threading.Lock()
RATE = 16000

@cache
def models():
    options = ort.SessionOptions()
    options.intra_op_num_threads = 4
    phones = ort.InferenceSession(str(HOME/"phones.onnx"), options, providers=["CPUExecutionProvider"])
    words = WhisperModel("base.en", device="cpu", cpu_threads=4, compute_type="int8", local_files_only=True)
    return words, phones, cmudict.dict()

def tokens(s):
    s = re.sub(r"[0-9]+", lambda n: " "+num2words(int(n[0]))+" ", s.lower().replace("’","'"))
    return re.findall("[a-z]+(?:'[a-z]+)*", s)

# Speako CTC indices, mapped to CMU phones. Ignore delimiters and blanks.
LABELS = "- AA AE AH AW AY B CH D DH T EH ER EY F G - HH IH IY JH K L M N NG OW OY P R S SH T TH UH UW V W Y Z".split()
def recognize(x, model):
    result = []
    while len(x):
        end = len(x)
        if end > 12*RATE:
            frames = x[9*RATE:12*RATE].reshape(-1,640)
            end = 9*RATE + 640*int(np.argmin(np.mean(frames**2,axis=1))) + 320
        part, x = x[:end], x[end:]
        logits = model.run(None, {"input_values": ((part-part.mean())/(part.std()+1e-6))[None]})[0][0]
        result.extend(LABELS[k] for k,_ in itertools.groupby(logits.argmax(1)) if k<len(LABELS) and LABELS[k]!="-")
    return result

def pronunciation(words, heard, lex):
    target, owners, known = [], [], []
    for i,word in enumerate(words):
        if word not in lex:
            continue
        known.append(i)
        for sound in lex[word][0]:
            p = sound.rstrip("012")
            target.append({"AO":"AA","ZH":"SH"}.get(p,p))
            owners.append(i)
    if not target or not heard:
        return None, [], len(known)
    matches = [0]*len(words)
    for op,a,b,c,d in lev.opcodes(target,heard):
        if op=="equal":
            for i in owners[a:b]:
                matches[i]+=1
    weak = [i for i in known if owners.count(i)>=3 and matches[i]/owners.count(i)<.66]
    return round(100*lev.normalized_similarity(target,heard)),weak,len(known)

def pitch_range(x):
    # Autocorrelation on 50 ms windows. Estimate variation relative to the
    # speaker's own range without rewarding a particular pitch or register.
    windows=np.lib.stride_tricks.sliding_window_view(x,800)[::400]
    energy=np.mean(windows**2,axis=1)
    pitches=[]
    for frame in windows[energy>max(1e-7,np.percentile(energy,90)*.06)]:
        frame=frame-frame.mean()
        ac=np.correlate(frame,frame,"full")[799:1067]
        peaks=np.flatnonzero((ac[1:-1]>ac[:-2])&(ac[1:-1]>=ac[2:]))+1
        peaks=peaks[(peaks>=40)&(ac[peaks]>.48*ac[0])]
        if len(peaks):
            lag=peaks[np.argmax(ac[peaks])]
            pitches.append(RATE/lag)
    if len(pitches)<25:
        return None
    low,high=np.percentile(pitches,[10,90])
    return round(float(12*np.log2(high/low)),1)

def grade(script,x):
    if len(script)>4000 or re.search(r"[0-9]{10}",script):
        raise ValueError("Shorten the script and spell out long numbers.")
    ref = tokens(script)
    if not 1<=len(ref)<=300:
        raise ValueError("Use 1 to 300 English words.")
    if not 8000<=len(x)<=RATE*181 or not np.isfinite(x).all() or np.max(abs(x))>2:
        raise ValueError("Record between half a second and three minutes.")
    spans=get_speech_timestamps(x,VadOptions(threshold=.4,min_speech_duration_ms=150,min_silence_duration_ms=350,speech_pad_ms=60))
    if not spans:
        raise ValueError("No clear speech detected. Check your microphone and try again.")
    x=x[spans[0]["start"]:spans[-1]["end"]]
    asr, model, lex = models()
    segments,_=asr.transcribe(x,language="en",beam_size=3,condition_on_previous_text=False)
    transcript=" ".join(s.text.strip() for s in segments)
    spoken=tokens(transcript)
    if not spoken:
        raise ValueError("I couldn't make out any words. Try closer to the microphone.")
    missing,extra,substitutions,insertions=[],[],{},[]
    for op,a,b,c,d in lev.opcodes(ref,spoken):
        if op!="equal":
            missing.extend(range(a,b))
            extra.extend(spoken[c:d])
            if op=="replace":
                substitutions.update(zip(range(a,b),spoken[c:d]))
            elif op=="insert":
                insertions.extend(spoken[c:d])
    match=round(100*lev.normalized_similarity(ref,spoken))
    phone,weak,known=pronunciation(ref,recognize(x,model),lex)
    duration=len(x)/RATE
    wpm=round(60*len(spoken)/duration)
    pauses=sum((b["start"]-a["end"])/RATE>1.2 for a,b in zip(spans,spans[1:]))
    # Measure loud syllables and clipping separately from long pauses.
    frames=x[:len(x)//640*640].reshape(-1,640)
    level=float(10*np.log10(np.percentile(np.mean(frames**2,axis=1),90)+1e-10))
    clipped=float(np.mean(abs(x)>.99))
    volume=max(0,100-round(max(-28-level,0)*3+max(level+6,0)*4+min(60,clipped*5000)))
    pace=None if len(spoken)<6 else max(0,100-round(max(105-wpm,wpm-165,0)*.8)-min(40,pauses*8))
    voice=volume if pace is None else round(.4*volume+.6*pace)
    # An unrelated reading should never earn a high overall score on delivery alone.
    total=round(.5*match+.3*(phone if phone is not None else match)+.2*voice*match/100)
    pitch=pitch_range(x) if pace is not None else None
    tips=[]
    if missing or extra:
        tips.append("Read the highlighted words again." if missing else "Try once more without adding words.")
    practice=[ref[i] for i in weak if i not in missing]
    if practice:
        tips.append("Listen, then repeat slowly: "+", ".join(dict.fromkeys(practice[:5]))+".")
    if volume<90:
        tips.append("Move a little closer to the mic." if level < -28 and clipped<.002 else "Move back slightly to avoid distortion.")
    if pace is not None and not 105<=wpm<=165:
        tips.append("Pause briefly after each phrase." if wpm>165 else "Link words within each phrase to pick up the pace.")
    elif pauses:
        tips.append("Try shortening the longest breaks between phrases.")
    if pitch is not None and pitch<2.5:
        tips.append("Your pitch stayed fairly even. Try lifting one important word, then lowering your voice at the end.")
    speech_seconds=sum(s["end"]-s["start"] for s in spans)/RATE
    quality=listening.estimate(x,speech_seconds)
    return dict(speechSeconds=round(speech_seconds,3),substitutions=substitutions,insertions=insertions,
                quality=quality,pitch=pitch,total=total,match=match,phone=phone,known=known,voice=voice,volume=volume,pace=pace,
                level=round(level),wpm=wpm,pauses=pauses,transcript=transcript,words=ref,missing=missing,
                weak=weak,extra=extra,tips=tips or ["Try emphasizing one key word in each sentence."])

class Handler(BaseHTTPRequestHandler):
    def reply(self,data,status=200):
        html=isinstance(data,bytes)
        if not html:
            data=json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type",("text/html" if html else "application/json")+"; charset=utf-8")
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Frame-Options","DENY")
        self.send_header("Content-Length",str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.headers.get("Host")!=URL[7:] or self.path!="/":
            return self.reply({},404)
        self.reply(Path(__file__).with_name("index.html").read_bytes())

    def do_POST(self):
        if self.path not in ("/grade","/follow","/practice","/word-activity") or self.headers.get("Host")!=URL[7:] or self.headers.get("Origin")!=URL:
            return self.reply({},403)
        try:
            size=int(self.headers.get("Content-Length","0"))
            if not 0<size<12000000:
                raise ValueError("Recording is too large.")
            if self.path == "/word-activity":
                if size > 224000 or size % 2:
                    raise ValueError("Invalid word sample.")
                samples = np.frombuffer(self.rfile.read(size), dtype="<i2")
                return self.reply(practice.word_activity(samples.astype(np.float32)/32768))
            script,raw=self.rfile.read(size).split(b"\0",1)
            if self.path == "/follow":
                if size > 256000:
                    raise ValueError("Guide chunk too large")
                return self.reply(guide.follow(self.headers.get("X-Take",""),script.decode(),raw,tokens))
            with LOCK:
                audio=np.frombuffer(raw,dtype="<f4")
                if self.path == "/practice":
                    result=practice.practice(script.decode(),audio,models,recognize)
                else:
                    result=grade(script.decode(),audio)
            self.reply(result)
        except ValueError as e:
            self.reply(dict(error=str(e)),400)
        except Exception:
            import traceback
            traceback.print_exc()
            self.reply(dict(error="Analysis failed. Check the server window and retry."),500)

class LocalServer(ThreadingHTTPServer):
    # Windows allows two SO_REUSEADDR listeners to split requests across versions.
    allow_reuse_address = False

    def server_bind(self):
        import socket
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


if __name__=="__main__":
    import sys
    try:
        server=LocalServer(("127.0.0.1",8769),Handler)
    except OSError:
        import urllib.request
        if b"<title>SpeakLab" in urllib.request.urlopen(URL,timeout=2).read(1024):
            webbrowser.open(URL)
            sys.exit()
        raise
    if (guide.ROOT / guide.NAME / "am/final.mdl").exists():
        threading.Thread(target=guide.model, daemon=True).start()
    print("SpeakLab is running at",URL,"  Close this window to stop.")
    if "--quiet" not in sys.argv:
        webbrowser.open(URL)
    server.serve_forever()
