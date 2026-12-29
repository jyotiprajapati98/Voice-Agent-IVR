"""Echo bot for our own Asterisk: the caller hears their own voice.

Run: python3 audiosocket_echo.py   (no packages to install)

Asterisk connects to us over TCP and sends messages shaped like this:

    +--------+-----------------+------------------+
    | type   | length          | data             |
    | 1 byte | 2 bytes, big-   | "length" bytes   |
    |        | endian          |                  |
    +--------+-----------------+------------------+

Audio data is 16-bit PCM, 8000 samples per second, mono, little-endian.
20 ms of it = 8000 * 0.02 * 2 bytes = 320 bytes.
"""
import array
import asyncio
import math
import struct
import sys
import uuid
from collections import deque

HOST = "127.0.0.1"  # only programs on this computer can connect
PORT = 9092

# Message types in the AudioSocket protocol
HANGUP = 0x00
CALL_ID = 0x01
DTMF = 0x03  # only newer Asterisk versions send this
AUDIO = 0x10
ERROR = 0xFF

FRAMES_PER_SECOND = 50  # one frame every 20 ms
DELAY_FRAMES = 25  # wait 0.5 s, so the echo doesn't blend into your own voice


async def read_message(reader):
    """Read exactly one message. TCP is a stream of bytes with no message
    boundaries, so the length field tells us where each message ends."""
    header = await reader.readexactly(3)
    kind, length = struct.unpack(">BH", header)  # B = 1 byte, H = 2 bytes
    data = await reader.readexactly(length)
    return kind, data


def make_message(kind, data=b""):
    return struct.pack(">BH", kind, len(data)) + data


def loudness(pcm):
    """RMS volume: near 0 is silence, 32767 is the maximum.
    Later we use this idea to detect when the caller stops speaking."""
    samples = array.array("h", pcm)  # h = signed 16-bit
    if sys.byteorder == "big":
        samples.byteswap()
    if not samples:
        return 0
    return int(math.sqrt(sum(s * s for s in samples) / len(samples)))


async def handle_call(reader, writer):
    """Runs once per call. asyncio lets many calls run at the same time."""
    call = "unknown"
    frames = 0
    waiting = deque()  # audio received but not sent back yet
    print("Asterisk connected")
    try:
        while True:
            kind, data = await read_message(reader)
            if kind == CALL_ID:
                call = str(uuid.UUID(bytes=data))[:8]
                print(f"[{call}] call started")
            elif kind == AUDIO:
                frames += 1
                if frames == 1:
                    print(f"[{call}] first audio frame: {len(data)} bytes")
                if frames % FRAMES_PER_SECOND == 0:
                    level = loudness(data)
                    print(f"[{call}] {frames // FRAMES_PER_SECOND:3}s "
                          f"loudness {level:5} {'#' * (level // 400)}")
                # Later, replace this echo with STT -> LLM -> TTS.
                waiting.append(data)
                if len(waiting) > DELAY_FRAMES:
                    writer.write(make_message(AUDIO, waiting.popleft()))
                    await writer.drain()  # pause if Asterisk is reading slowly
            elif kind == DTMF:
                print(f"[{call}] key pressed: {data.decode(errors='replace')}")
            elif kind == HANGUP:
                break
            elif kind == ERROR:
                print(f"[{call}] Asterisk reported an error: {data.hex()}")
                break
    except (asyncio.IncompleteReadError, ConnectionError):
        pass  # the connection closed, which is also a normal way for a call to end
    finally:
        print(f"[{call}] call ended, {frames} audio frames received")
        writer.close()


async def main():
    server = await asyncio.start_server(handle_call, HOST, PORT)
    print(f"Echo bot listening on {HOST}:{PORT}")
    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
