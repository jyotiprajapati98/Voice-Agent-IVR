"""Pretends to be Asterisk, so you can test the bot without a phone.
Start audiosocket_echo.py first, then run: python3 fake_asterisk.py"""
import asyncio
import math
import struct
import uuid

from audiosocket_echo import (AUDIO, CALL_ID, DELAY_FRAMES, HANGUP, HOST, PORT,
                              make_message, read_message)

FRAMES = 100  # 100 frames x 20 ms = 2 seconds


def tone(n):
    """20 ms of a 440 Hz tone: 160 samples, 16-bit little-endian PCM, 8 kHz."""
    samples = [int(8000 * math.sin(2 * math.pi * 440 * (n * 160 + i) / 8000))
               for i in range(160)]
    return struct.pack("<160h", *samples)


async def main():
    reader, writer = await asyncio.open_connection(HOST, PORT)
    writer.write(make_message(CALL_ID, uuid.uuid4().bytes))

    sent, received = [], []

    async def collect():
        while True:
            kind, data = await read_message(reader)
            if kind == AUDIO:
                received.append(data)

    collector = asyncio.create_task(collect())
    for n in range(FRAMES):
        sent.append(tone(n))
        writer.write(make_message(AUDIO, sent[-1]))
        await writer.drain()
        await asyncio.sleep(0.02)  # real phone audio arrives at this speed
    writer.write(make_message(HANGUP))
    try:
        await asyncio.wait_for(collector, 5)
    except asyncio.IncompleteReadError:
        pass  # the bot closed the connection, as expected

    expected = sent[:FRAMES - DELAY_FRAMES]  # the last 0.5 s is never echoed
    print(f"{len(received)}/{len(expected)} frames echoed")
    print("PASS" if received == expected else "FAIL")


asyncio.run(main())
