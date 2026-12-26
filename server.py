#!/usr/bin/env python3
"""Read Aloud: a local PDF reader that speaks with Microsoft Edge's neural voices (via edge-tts).

Run:  python3 server.py          (opens http://127.0.0.1:8723 in your browser)
      python3 server.py --no-browser
"""
import asyncio
import json
import os
import re
import sys
import threading
import time
import webbrowser
from collections import defaultdict, deque
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

try:
    import edge_tts
except ImportError:
    sys.exit("edge-tts isn't installed. Run:  pip3 install edge-tts   (or double-click start.command)")

HERE = os.path.dirname(os.path.abspath(__file__))
HOST = os.environ.get("HOST", "127.0.0.1")   # set HOST=0.0.0.0 when hosting online
PORT = int(os.environ.get("PORT", "8723"))
RATE_RE = re.compile(r"^[+-]\d{1,3}%$")

# Per-visitor limit so a public copy can't be used as a free bulk TTS service.
LIMIT_CHARS_PER_MIN = int(os.environ.get("LIMIT_CHARS_PER_MIN", "60000"))
_usage = defaultdict(deque)
_usage_lock = threading.Lock()


def allow(ip, chars):
    now = time.time()
    with _usage_lock:
        q = _usage[ip]
        while q and q[0][0] < now - 60:
            q.popleft()
        if sum(c for _, c in q) + chars > LIMIT_CHARS_PER_MIN:
            return False
        q.append((now, chars))
        if len(_usage) > 5000:
            for k in [k for k, v in _usage.items() if not v]:
                del _usage[k]
        return True

_voices = None

# Files the page needs to install and work offline.
STATIC = {
    "/sw.js": ("sw.js", "text/javascript; charset=utf-8"),
    "/manifest.webmanifest": ("manifest.webmanifest", "application/manifest+json"),
    "/icon-512.png": ("icon-512.png", "image/png"),
}


def get_voices():
    global _voices
    if _voices is None:
        raw = asyncio.run(edge_tts.list_voices())
        _voices = [
            {"name": v["ShortName"], "locale": v["Locale"], "gender": v.get("Gender", "")}
            for v in raw
        ]
    return _voices


# edge-tts returns 48 kbps, 24 kHz mono MP3: fixed 144-byte frames of 24 ms each.
FRAME_BYTES, FRAME_SECONDS = 144, 0.024
TAIL_SECONDS = 0.3   # natural pause to keep after the last word


def trim_tail(audio, speech_end):
    """Drop the silence Microsoft adds after the last word (up to a second)."""
    if not speech_end or audio[:1] != b"\xff" or len(audio) % FRAME_BYTES:
        return audio
    frames = int((speech_end + TAIL_SECONDS) / FRAME_SECONDS) + 1
    return audio[:frames * FRAME_BYTES]


async def synthesize(text, voice, rate):
    audio = bytearray()
    speech_end = 0
    async for chunk in edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary").stream():
        if chunk["type"] == "audio":
            audio += chunk["data"]
        elif chunk["type"] == "WordBoundary":
            speech_end = max(speech_end, (chunk["offset"] + chunk["duration"]) / 1e7)
    return trim_tail(bytes(audio), speech_end)


class Handler(BaseHTTPRequestHandler):
    def send(self, code, body, ctype="application/json"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body).encode()
        elif isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            with open(os.path.join(HERE, "index.html"), "rb") as f:
                self.send(200, f.read(), "text/html; charset=utf-8")
        elif path in STATIC:
            name, ctype = STATIC[path]
            with open(os.path.join(HERE, name), "rb") as f:
                self.send(200, f.read(), ctype)
        elif path == "/voices":
            try:
                self.send(200, get_voices())
            except Exception as e:
                self.send(502, {"error": "Couldn't reach Microsoft's voice service: %s" % e})
        else:
            self.send(404, {"error": "Not found"})

    def do_POST(self):
        if self.path != "/tts":
            return self.send(404, {"error": "Not found"})
        try:
            n = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(min(n, 100_000)) or b"{}")
            text = str(body.get("text", "")).strip()[:3000]
            voice = str(body.get("voice", "en-US-AvaNeural"))
            rate = str(body.get("rate", "+0%"))
        except Exception:
            return self.send(400, {"error": "Bad request"})
        if not text:
            return self.send(400, {"error": "No text"})
        if not RATE_RE.match(rate):
            rate = "+0%"
        ip = (self.headers.get("X-Forwarded-For") or self.client_address[0]).split(",")[0].strip()
        if not allow(ip, len(text)):
            return self.send(429, {"error": "Too many requests, slow down for a minute"})
        try:
            if voice not in {v["name"] for v in get_voices()}:
                return self.send(400, {"error": "Unknown voice"})
            audio = asyncio.run(synthesize(text, voice, rate))
        except Exception as e:
            return self.send(502, {"error": "Speech service error: %s" % e})
        if not audio:
            return self.send(502, {"error": "The speech service returned no audio"})
        self.send(200, audio, "audio/mpeg")

    def log_message(self, *args):
        pass


def main():
    port = PORT
    for _ in range(20):
        try:
            server = ThreadingHTTPServer((HOST, port), Handler)
            break
        except OSError:
            port += 1
    else:
        sys.exit("No free port found.")
    url = "http://%s:%d" % ("127.0.0.1" if HOST == "0.0.0.0" else HOST, port)
    print("Read Aloud is running at %s  (press Ctrl+C to stop)" % url, flush=True)
    if "--no-browser" not in sys.argv and HOST == "127.0.0.1":
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
