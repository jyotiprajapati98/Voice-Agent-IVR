"""Echo bot for Exotel AgentStream: the caller hears their own voice.
Run: pip install websockets && python echo_bot.py"""
import asyncio
import json

import websockets

PORT = 5001


async def handle_call(ws):
    stream_sid = None
    frames = 0
    print("Connected")
    try:
        async for raw in ws:
            msg = json.loads(raw)
            event = msg.get("event")
            if event == "start":
                stream_sid = msg["stream_sid"]
                info = msg["start"]
                print("Call started:", info.get("from"), "->", info.get("to"))
                print("Audio format:", info.get("media_format"))
            elif event == "media":
                frames += 1
                # Later, replace this echo with STT -> LLM -> TTS.
                await ws.send(json.dumps({
                    "event": "media",
                    "stream_sid": stream_sid,
                    "media": {"payload": msg["media"]["payload"]},
                }))
            elif event == "dtmf":
                print("Key pressed:", msg["dtmf"].get("digit"))
            elif event == "stop":
                print("Call ended:", msg.get("stop", {}).get("reason"))
                break
    except websockets.ConnectionClosed:
        print("Connection closed")
    print("Audio frames received:", frames)


async def main():
    async with websockets.serve(handle_call, "0.0.0.0", PORT):
        print(f"Echo bot listening on ws://localhost:{PORT}/media")
        await asyncio.Future()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
