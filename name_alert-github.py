"""Alerts you when your name is said in a meeting.
# ============ BEFORE YOU RUN ============
# 1. NAMES: replace "YourName" with your name and any nicknames,
#    e.g. ["Alex", "Al"]
# 2. DEVICE: leave "" to use your default speaker. To listen to Zoom
#    only, install VB-CABLE, set Zoom's speaker to CABLE Input, turn on
#    "Listen to this device" for CABLE Output, then set "CABLE Input" here.
# Optional:
# - IGNORE: words that cause false alarms, in lowercase
# - THRESHOLD: lower = more alerts, higher = fewer
# - NTFY_TOPIC: for phone alerts (don't share or upload your topic)
# - SAVE_LOGS: True saves what's heard to a logs folder (don't share logs)
# ========================================

Install:  pip install vosk soundcard numpy
Run:      python name_alert.py
Test:     python name_alert.py --test   (checks that the alert works)

Speech is transcribed on your computer. Audio is never saved.
If SAVE_LOGS is on, the text is saved in the "logs" folder next to this file.
"""
import json
import platform
import re
import subprocess
import sys
import time
import urllib.request
import warnings
from datetime import datetime
from pathlib import Path
from difflib import SequenceMatcher

# ---------------- SETTINGS (edit these) ----------------
NAMES = ["Peyton", "Peyto"]   # your name, nicknames, common mishearings
IGNORE = ["pay to", "put on", "key to", "python"]   # false alarms to skip
THRESHOLD = 0.70              # 0.70 = 70% similar
COOLDOWN = 8                  # seconds between alerts
NTFY_TOPIC = ""               # optional phone alerts: install the ntfy app,
                              # subscribe to a hard-to-guess topic, put it here
DEVICE = ""                   # speaker Zoom plays through, e.g. "Headphones"
                              # (blank = your computer's default speaker)
SHOW_HEARD = True             # print what it hears (useful for tuning)
SAVE_LOGS = True              # save what it hears to the logs folder
# -------------------------------------------------------

RATE = 16000
# hide the repeated "skipped a bit of audio" warning
warnings.filterwarnings("ignore", message="data discontinuity")


def clean(text):
    return re.sub(r"[^\w\s]", "", text.lower()).split()


def find_name(text):
    """Return (heard, name, score) for the best match, or None."""
    words = clean(text)
    best = None
    for name in NAMES:
        parts = clean(name)
        target = "".join(parts)
        # also try one word more or less, in case the name gets split or merged
        for size in {max(1, len(parts) - 1), len(parts), len(parts) + 1}:
            for i in range(len(words) - size + 1):
                heard = " ".join(words[i:i + size])
                if heard in IGNORE:
                    continue
                score = SequenceMatcher(None, heard.replace(" ", ""), target).ratio()
                if score >= THRESHOLD and (best is None or score > best[2]):
                    best = (heard, name, score)
    return best


def alert(message):
    print(f"\n*** {message} ***\n", flush=True)
    system = platform.system()
    if system == "Windows":
        import winsound
        for _ in range(3):
            winsound.Beep(1500, 250)
    elif system == "Darwin":
        subprocess.Popen(["osascript", "-e",
                          'display notification "Your name was said!" with title "Name Alert"'])
        subprocess.Popen(["afplay", "/System/Library/Sounds/Sosumi.aiff"])
    else:
        print("\a", end="", flush=True)

    if NTFY_TOPIC:
        try:
            request = urllib.request.Request(
                f"https://ntfy.sh/{NTFY_TOPIC}",
                data=b"Your name was said in the meeting!",
                headers={"Priority": "urgent"})
            urllib.request.urlopen(request, timeout=5)
        except Exception as error:
            print(f"Phone alert failed: {error}")


def start_log():
    """Create a new log file for this run, or return None if logging is off."""
    if not SAVE_LOGS:
        return None
    folder = Path(__file__).resolve().parent / "logs"
    folder.mkdir(exist_ok=True)
    path = folder / f"meeting_{datetime.now():%Y-%m-%d_%H-%M-%S}.txt"
    print(f"Saving log to: {path}")
    return open(path, "w", encoding="utf-8")


def write_log(log, line):
    if log:
        log.write(f"[{datetime.now():%H:%M:%S}] {line}\n")
        log.flush()   # save right away, even if the window gets closed


def get_audio_source():
    import soundcard as sc
    if platform.system() == "Darwin":
        # Macs need the free BlackHole driver to capture meeting audio
        for mic in sc.all_microphones():
            if "blackhole" in mic.name.lower():
                return mic
        sys.exit("Install BlackHole and route Zoom's speaker output to it.")
    # "loopback" = what comes out of your speakers/headphones, not your mic
    speaker = sc.get_speaker(DEVICE) if DEVICE else sc.default_speaker()
    return sc.get_microphone(str(speaker.id), include_loopback=True)


def main():
    if "--test" in sys.argv:
        alert("Test alert")
        return

    from vosk import Model, KaldiRecognizer, SetLogLevel
    SetLogLevel(-1)
    print("Loading speech model (downloads once on first run)...")
    recognizer = KaldiRecognizer(Model(lang="en-us"), RATE)
    source = get_audio_source()
    print(f"Listening to: {source.name}. Press Ctrl+C to stop.")

    last_alert = 0
    log = start_log()
    try:
        with source.recorder(samplerate=RATE, blocksize=RATE) as recorder:
            while True:
                data = recorder.record(numframes=RATE // 4)
                mono = data.mean(axis=1) if data.ndim > 1 else data
                pcm = (mono.clip(-1, 1) * 32767).astype("int16").tobytes()

                finished = recognizer.AcceptWaveform(pcm)
                if finished:
                    text = json.loads(recognizer.Result()).get("text", "")
                    if text:
                        write_log(log, f"Heard: {text}")
                        if SHOW_HEARD:
                            print("Heard:", text)
                else:
                    # partial results let it alert mid-sentence
                    text = json.loads(recognizer.PartialResult()).get("partial", "")

                match = find_name(text)
                if match and time.time() - last_alert > COOLDOWN:
                    heard, name, score = match
                    message = f'Heard "{heard}" ({score:.0%} match for {name})'
                    write_log(log, f"*** ALERT: {message}")
                    alert(message)
                    last_alert = time.time()
    finally:
        # runs when you press Ctrl+C: save any half-finished sentence
        if log:
            text = json.loads(recognizer.FinalResult()).get("text", "")
            if text:
                write_log(log, f"Heard: {text}")
            log.close()
            print(f"Log saved: {log.name}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped.")
