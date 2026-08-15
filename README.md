# ⚡ StormCut Studio

**Automatically find and compile lightning strikes from hours of storm footage.**

![Python](https://img.shields.io/badge/python-3.9%2B-blue?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/flask-web%20app-000000?logo=flask&logoColor=white)
![OpenCV](https://img.shields.io/badge/opencv-video%20analysis-5C3EE8?logo=opencv&logoColor=white)
![FFmpeg](https://img.shields.io/badge/ffmpeg-required-007808?logo=ffmpeg&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-lightgrey)

> Built after recording an overnight thunderstorm for my students at Code Ninjas — and realizing that scrubbing through 10 hours of footage by hand to find the good strikes is *nobody's* idea of fun.

---

## 🌩️ What it does

StormCut Studio watches a storm recording frame-by-frame, looks for sudden spikes in brightness (a lightning strike lighting up the sky), and automatically cuts those moments into a highlight montage — no manual scrubbing required.

Point it at your footage, hit **Generate Lightning Montage**, and get a single compiled video of every strike it found, sorted chronologically.

<!--
  📸 Add a screenshot or GIF of the app here once you have one, e.g.:
  ![StormCut Studio UI](docs/screenshot.png)
-->

## ✨ Features

- 🔍 **Automatic strike detection** — analyzes frame-to-frame brightness deltas to catch flashes a human eye might miss during a long scrub
- 🎬 **Smart clip extraction** — grabs a few seconds of padding before each strike so you don't miss the buildup
- 📊 **Intensity-based ranking** — if a storm produces more strikes than you want in the final cut, it keeps the brightest ones first
- ⏱️ **Chronological montage** — selected clips are stitched back together in the order they happened, preserving the storm's timeline
- 🖥️ **Simple local web UI** — no command-line arguments to memorize, just a form in your browser
- 🎞️ **Lossless, fast cuts** — uses stream copy (`-c copy`) in FFmpeg, so extraction is fast and doesn't re-encode your footage

## 🛠️ How it works

1. **Analysis pass** — StormCut reads a (usually downscaled) analysis video frame by frame with OpenCV, converts each frame to grayscale, and tracks the average brightness.
2. **Strike detection** — when brightness jumps by more than your chosen threshold between consecutive frames, that's flagged as a lightning strike, with a little padding added before it for context.
3. **Selection** — all detected strikes are ranked by how intense the brightness jump was, and only the top N (your "Max Montage Clips" setting) make the cut.
4. **Extraction & stitching** — using the *original, full-quality* source video, FFmpeg cuts each selected moment into its own clip, then concatenates them into one final montage.

Using a separate, lower-resolution "analysis" file for step 1 while cutting from the full-quality "source" file in step 4 keeps detection fast without sacrificing output quality.

## 📦 Requirements

- Python 3.9+
- [FFmpeg](https://ffmpeg.org/download.html) installed and available on your system `PATH`
- Python packages:
  ```bash
  pip install flask opencv-python numpy
  ```

## 🚀 Getting started

1. Clone or download this project.
2. Install dependencies:
   ```bash
   pip install flask opencv-python numpy
   ```
3. Place your footage in the project folder:
   - `storm.mp4` — your full-quality source recording
   - `storm_analysis.mp4` — a smaller/lower-res version of the same footage, used just for fast brightness analysis (you can make one with `ffmpeg -i storm.mp4 -vf scale=320:-1 storm_analysis.mp4`)
4. Run the server:
   ```bash
   python stormcut.py
   ```
5. Open your browser to **http://127.0.0.1:5000**
6. Set your filenames, tweak the threshold if needed, and click **Generate Lightning Montage**.

Your finished montage will be saved as `final_lightning_montage.mp4`, with the individual strike clips in the `lightning_clips/` folder.

## ⚙️ Configuration options

| Setting | What it does | Default |
|---|---|---|
| **Source Video Filename** | The full-quality footage clips are cut from | `storm.mp4` |
| **Analysis Proxy Filename** | Lower-res version used to scan for brightness spikes | `storm_analysis.mp4` |
| **Brightness Delta Threshold** | How big a brightness jump must be to count as a strike. Lower = more sensitive (catches dimmer/distant strikes, but more false positives) | `20` |
| **Max Montage Clips** | Caps how many strikes end up in the final montage, keeping the most intense ones | `50` |

## 💡 Tips

- If StormCut finds **too few** strikes, lower the brightness threshold.
- If it finds **too many** false positives (like light from cars or windows), raise it.
- Using a low-resolution analysis proxy dramatically speeds up processing on long recordings — a 10-hour storm doesn't need to be scanned in 4K.
- Great for classroom demos, timelapse recaps, or just sparing yourself the "did I miss a good strike?" anxiety of scrubbing raw footage.

## 📄 License

MIT — use it, remix it, point it at your own storms.

---

*Made for the storm-chasing, footage-hoarding Code Ninjas out there. ⚡*