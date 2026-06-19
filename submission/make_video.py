#!/usr/bin/env python3
# Narrated demo for Re:Bite — adapted from ~/.kiro/templates/narrated-video-template.py
# Local-only pipeline: Kokoro TTS (af_heart) + ffmpeg (libopenh264). Narration only, no captions/music.
import os, subprocess, inspect
import soundfile as sf
import kokoro_onnx

SUB = "/home/ritesh/Downloads/Cold-to-Closed-26/submission"
FR = f"{SUB}/screenshots"
BASE = f"{SUB}/video"
AU = f"{BASE}/audio"
WORK = f"{BASE}/work"
os.makedirs(AU, exist_ok=True); os.makedirs(WORK, exist_ok=True)

MODEL = "/home/ritesh/.cache/hyperframes/tts/models/kokoro-v1.0.onnx"
VOICES = "/home/ritesh/.cache/hyperframes/tts/voices/voices-v1.0.bin"
VOICE = "af_heart"
SPEED = 0.96
OUT = f"{SUB}/Re-Bite-reorder-demo.mp4"

W, H, FPS = 1920, 1080, 30
BG = "0xF4F7F8"
LEAD, TRAIL, T = 0.5, 0.85, 0.6

SCENES = [
    (f"{FR}/01-home-usuals.png",
     "Order the same meal every week? You still do the whole dance: find the place, re-add each item, re-enter your address. Ten taps to repeat an order you've made dozens of times."),
    (f"{FR}/02-review-happy-path.png",
     "Re:Bite is different. Your usuals live on the home screen. Tap reorder, and everything's already there: items, customisations, address and payment."),
    (f"{FR}/03-confirmation.png",
     "Tap place order, and you're done. Two taps from craving to confirmed, about eighty percent fewer than starting over."),
    (f"{FR}/04-edge-address-unserviceable.png",
     "And it handles real life. If the kitchen doesn't deliver to you, Re:Bite catches it and offers a one-tap fix."),
    (f"{FR}/06-edge-restaurant-closed.png",
     "Sold-out dish, price change, closed kitchen, expired card. Eight edge cases, each fixed right inside the order. Never back to square one."),
    (f"{FR}/07-stats.png",
     "Fewer taps, no surprises, full context kept. Re:Bite, your weekly usual, just two taps away."),
]

print("loading kokoro...")
k = kokoro_onnx.Kokoro(MODEL, VOICES)
supports_lang = "lang" in inspect.signature(k.create).parameters

def synth(text, path):
    kw = {"voice": VOICE, "speed": SPEED}
    if supports_lang: kw["lang"] = "en-us"
    s, sr = k.create(text, **kw)
    sf.write(path, s, sr)
    return len(s) / sr

durs = []
for i, (img, text) in enumerate(SCENES):
    wav = f"{AU}/line{i}.wav"
    d = synth(text, wav)
    durs.append(d)
    print(f"  line {i}: {d:.2f}s")

scene_dur = [LEAD + d + TRAIL for d in durs]

clips = []
for i, (img, _) in enumerate(SCENES):
    vf = (f"scale={W}:{H}:force_original_aspect_ratio=decrease,"
          f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color={BG},setsar=1")
    out = f"{WORK}/clip{i}.mp4"
    cmd = ["ffmpeg","-y","-loop","1","-framerate",str(FPS),"-t",f"{scene_dur[i]:.3f}",
           "-i",img,"-vf",vf,"-c:v","libopenh264","-b:v","12M","-pix_fmt","yuv420p","-r",str(FPS), out]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    clips.append(out)
    print(f"  clip {i} built ({scene_dur[i]:.2f}s)")

inputs = []
for c in clips: inputs += ["-i", c]
for i in range(len(SCENES)): inputs += ["-i", f"{AU}/line{i}.wav"]

vfilters = []
prev = "[0:v]"
cum = scene_dur[0]
for m in range(1, len(SCENES)):
    offset = cum - T
    label = f"[vx{m}]"
    vfilters.append(f"{prev}[{m}:v]xfade=transition=fade:duration={T}:offset={offset:.3f}{label}")
    prev = label
    cum = cum + scene_dur[m] - T
total = cum
vfilters.append(f"{prev}fade=t=in:st=0:d=0.5,fade=t=out:st={total-0.8:.3f}:d=0.8[vout]")

starts = [0.0]
for m in range(1, len(SCENES)):
    starts.append(starts[m-1] + scene_dur[m-1] - T)
afilters = []
alabels = []
na = len(SCENES)
for i in range(na):
    delay = int(round((starts[i] + LEAD) * 1000))
    lab = f"[a{i}]"
    afilters.append(f"[{na+i}:a]adelay={delay}|{delay}{lab}")
    alabels.append(lab)
afilters.append("".join(alabels) + f"amix=inputs={na}:normalize=0,afade=t=out:st={total-0.8:.3f}:d=0.8[aout]")

fc = ";".join(vfilters + afilters)
cmd = ["ffmpeg","-y"] + inputs + ["-filter_complex", fc,
       "-map","[vout]","-map","[aout]",
       "-c:v","libopenh264","-b:v","6M","-pix_fmt","yuv420p","-r",str(FPS),
       "-c:a","aac","-b:a","160k","-movflags","+faststart","-shortest", OUT]
print("encoding final video...")
subprocess.run(cmd, check=True)
print(f"total ~{total:.1f}s -> {OUT}")
