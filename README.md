# Read Aloud

Reads any PDF out loud with Microsoft's free neural voices (the ones behind Edge's Read Aloud), using [edge-tts](https://github.com/rany2/edge-tts).

## Start it

Double-click `start.command`. The first time, it installs Edge-TTS into a `.venv` folder, which takes about a minute. Your browser then opens at http://127.0.0.1:8723.

If macOS says it can't open the file, right-click `start.command`, choose **Open**, then **Open** again.

From a terminal you can run this instead:

```bash
pip3 install edge-tts && python3 server.py
```

Leave the Terminal window open while you listen. Press Ctrl+C there to stop.

## Use it

- Press **Open PDF**, or drop a PDF on the page, then press play (or the space bar).
- Click any sentence to start reading from there. The ← and → keys move one sentence back or forward.
- Tap the yellow speed button to step through 1x, 1.5x, 1.75x and 2x (Shift + > and Shift + < also work, like YouTube). The settings button next to it holds the voice, page and speed options. Your voice, speed and place in each PDF are remembered.

## Notes

- Needs an internet connection, unless you download the book first. Each sentence's text is sent to Microsoft's speech service to be turned into audio. The PDF itself stays on your device.

## Listen offline

1. Open a PDF while you're online, tap the **download icon** at the top, and press **Download for offline**. Keep the screen open until it reaches 100% (progress also shows above the player). You can pause and resume.
2. Downloaded books are listed under **Downloads** at the top, with Open and Remove buttons. They play with no internet, in the voice you downloaded them in.
3. On a phone, add the site to your home screen (Safari: Share › Add to Home Screen) so the app itself opens offline.

Audio takes about 20 MB per hour of listening, so a typical 300-page book (around 9 hours) is about 200 MB.
- Scanned PDFs (pictures of pages) have no text to read. Run them through OCR first.
- Edge-TTS uses an unofficial connection to Microsoft's service. If voices stop loading one day, update it with `.venv/bin/pip install -U edge-tts`.
