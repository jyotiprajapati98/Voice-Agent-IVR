"""Pretends to be Exotel, so you can test a bot without a phone call.
Local:  python fake_call.py
Tunnel: python fake_call.py wss://YOUR-TUNNEL-HOST/media"""
import asyncio
import base64
import json
import math
import struct
import sys

import websockets

URL = sys.argv[1] if len(sys.argv) > 1 else "ws://localhost:5001/media"
FRAMES = 50  # 50 frames x 20 ms = 1 second of audio


def tone(n):
    """20 ms of a 440 Hz tone: 160 samples, 16-bit PCM, 8 kHz."""
    s = [int(8000 * math.sin(2 * math.pi * 440 * (n * 160 + i) / 8000))
         for i in range(160)]
    return base64.b64encode(struct.pack("<160h", *s)).decode()


async def main():
    sid = "fake-stream-1"
    async with websockets.connect(URL) as ws:
        async def send(event, **extra):
            await ws.send(json.dumps({"event": event, "stream_sid": sid, **extra}))

        await ws.send(json.dumps({"event": "connected"}))
        await send("start", sequence_number="1", start={
            "call_sid": "fake-call-1", "account_sid": "fake-account",
            "from": "+910000000001", "to": "+910000000002",
            "custom_parameters": {},
            "media_format": {"encoding": "base64", "sample_rate": "8000",
                             "bit_rate": "128kbps"}})
        matched = 0
        for n in range(FRAMES):
            payload = tone(n)
            await send("media", media={"chunk": str(n + 1),
                                       "timestamp": str(n * 20),
                                       "payload": payload})
            reply = json.loads(await asyncio.wait_for(ws.recv(), 5))
            matched += reply["media"]["payload"] == payload
            await asyncio.sleep(0.02)
        await send("dtmf", dtmf={"digit": "1", "duration": "100"})
        await send("stop", stop={"call_sid": "fake-call-1",
                                 "account_sid": "fake-account",
                                 "reason": "test finished"})
    print(f"{matched}/{FRAMES} frames echoed correctly")
    print("PASS" if matched == FRAMES else "FAIL")


asyncio.run(main())
