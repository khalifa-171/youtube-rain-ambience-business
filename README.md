# youtube-rain-ambience-business

Original rain ambience videos for YouTube: seamless Shorts, plus long videos for sleep and study.
Every scene and every rain sound is made by the code here. No stock footage, music or recordings.

## Setup

Needs Python 3.13 and FFmpeg 6.

    pip install -r requirements.txt

Run everything from the repository root. Rendered files are not stored in git, so build the 3D scenes first:

    python3 pipeline/plates.py sill 1080 1920 plates/sill_v 64
    python3 pipeline/plates.py sill 1920 1080 plates/sill_h 64
    python3 pipeline/plates.py city 1080 1920 plates/city_v 48
    python3 pipeline/plates.py city 1920 1080 plates/city_h 48
    python3 pipeline/plates.py attic 1080 1920 plates/attic_v 64
    python3 pipeline/plates.py attic 1920 1080 plates/attic_h 64

## Make videos

    bash pipeline/make_short.sh window window 101 15 S01_candle-window
    bash pipeline/make_short.sh lake   lake   102 15 S02_misty-pine-lake
    bash pipeline/make_short.sh city   street 103 15 S03_neon-street
    bash pipeline/make_short.sh moon   lake   104 15 S04_moon-water
    bash pipeline/make_short.sh attic  roof   105 45 S05_attic-skylight
    bash pipeline/make_long.sh  window window 301 60 L01_candle-window-1h
    bash pipeline/make_long.sh  lake   lake   302 60 L02_misty-pine-lake-1h
    bash pipeline/make_long.sh  city   street_calm 304 180 L03_neon-street-3h
    bash pipeline/make_long.sh  attic  roof_calm 303 180 L04_attic-skylight-3h
    python3 pipeline/qc.py shorts/*.mp4 longform/*.mp4

Arguments: scene, sound profile, seed, length (seconds for Shorts, minutes for long videos), output name.

## What is here

| Path | Purpose |
|---|---|
| `pipeline/plates.py` | 3D scenes (Blender) |
| `pipeline/engine.py` | Rain, wet glass, ripples and mist, in a seamless loop |
| `pipeline/rain_audio.py` | Synthesized rain and thunder, in a seamless loop |
| `pipeline/qc.py` | Checks size, loudness and the loop join |
| `pipeline/make_calendar.py` | Rebuilds the 30-day calendar |
| `docs/calendar.csv` | 30-day publishing calendar (Dubai time) |
| `docs/uploads.json` | Titles, descriptions and tags for the first five videos |
| `docs/site/build.py` | Builds the operations page: rules, benchmarks, scenarios, tools. Run it from `docs/site` |

## Rules

- Label every upload as AI-generated or altered content.
- Never use borrowed footage, music or recordings.
- Never buy views or engagement.
- Every upload is a different scene with its own sound.
