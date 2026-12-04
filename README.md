# name-alert
# Name Alert

Beeps when your name is said in a Zoom meeting. It matches similar-sounding spellings (70% similarity by default).

Speech is transcribed on your computer using [Vosk](https://alphacephei.com/vosk/).

## Features
- Fuzzy name matching with an ignore list for false alarms
- Sound alert, plus optional phone notifications through ntfy
- Optional text logs saved to a `logs` folder

## Requirements
- Windows (the setup below is for Windows)
- Python 3
- Optional: [VB-CABLE](https://vb-audio.com/Cable/) to listen to Zoom only

## Setup
```
python -m pip install vosk soundcard numpy
```
Edit `NAMES` at the top of `name_alert.py`.

## Usage
```
python name_alert.py --test    # check the alert sound
python name_alert.py           # start listening (Ctrl+C to stop)
```
The speech model downloads on the first run.

## Listen to Zoom only (optional)
1. Install VB-CABLE and restart.
2. In Zoom, set Speaker to **CABLE Input**.
3. In Windows, run `mmsys.cpl`, go to Recording > CABLE Output > Listen, check **Listen to this device**, and choose your headphones.
4. In `name_alert.py`, set `DEVICE = "CABLE Input"`.

Without VB-CABLE, set `DEVICE = ""` to listen to your default speaker.

## Limitations
Speech recognition isn't perfect, so it can miss your name or give false alarms.

## Privacy
Audio is never saved. Text logs are on by default; set `SAVE_LOGS = False` to turn them off. Check your school's or workplace's rules before transcribing meetings, and don't share logs.
