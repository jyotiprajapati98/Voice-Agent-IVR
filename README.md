# Voice agent with IVR

A learning project that builds a phone voice agent step by step, from a simple echo bot to an AI agent behind an IVR menu.

## Status

| Folder | What it does | Status |
|---|---|---|
| `01-exotel-echo` | Repeats the caller's voice on a real phone call through Exotel | Working |
| `02-asterisk-echo` | Same idea with open-source Asterisk, without a phone provider | Planned |
| `03-text-agent-db` | Speech-to-text, LLM, database lookup and text-to-speech | Planned |
| `04-hybrid` | Adds a speech-to-speech path, chosen from the IVR menu | Planned |

The rest of this file explains how to run `01-exotel-echo`.

## How it works

```
Caller -> Exotel number -> Greeting -> Voicebot applet <-> ngrok <-> echo_bot.py
```

1. The caller dials an Exotel number (an ExoPhone).
2. Exotel plays a greeting, then opens a WebSocket to the bot.
3. Exotel sends the caller's audio as JSON messages, one every 20 ms.
4. The bot sends the same audio back, so callers hear their own voice.

Hearing the echo proves that audio works in both directions before any AI is added.

## What you need

- Python 3.10 (the version used here)
- To test on your own computer: nothing else
- To test over the internet: a free [ngrok](https://ngrok.com) account
- To test with a real call: an [Exotel](https://my.exotel.com/auth/register) account with a phone number and the Voicebot applet

The steps below are for Ubuntu or Debian Linux.

## Step 1: Install

```bash
git clone https://github.com/YOUR_USERNAME/voice-agent-ivr.git
cd voice-agent-ivr
sudo apt install python3-venv
python3 -m venv venv
source venv/bin/activate
pip install websockets
cd 01-exotel-echo
```

In each new terminal, run `source venv/bin/activate` from the `voice-agent-ivr` folder before you use Python.

## Step 2: Test on your computer

`fake_call.py` pretends to be Exotel, so you don't need an account or a phone.

Terminal 1:

```bash
python echo_bot.py
```

Terminal 2:

```bash
python fake_call.py
```

Expected result:

```
50/50 frames echoed correctly
PASS
```

## Step 3: Test over the internet

Install ngrok and connect it to your account:

```bash
sudo snap install ngrok
ngrok config add-authtoken YOUR_AUTHTOKEN
```

Keep `echo_bot.py` running and start the tunnel:

```bash
ngrok http 5001
```

Copy the host name from the `Forwarding` line and run this in another terminal:

```bash
python fake_call.py wss://YOUR-NGROK-HOST/media
```

You should see `PASS` again.

## Step 4: Make a real call

1. In the Exotel dashboard, open **Manage > App Bazaar** and click **Create**.
2. Drag in the applets in this order: **Greeting**, **Voicebot**, **Hangup**.
3. In the Voicebot applet, set the URL to `wss://YOUR-NGROK-HOST/media`. Leave **Encrypt DTMF** off.
4. Save the flow.
5. In **Manage > ExoPhones**, assign your number to this flow. This changes what every caller to that number hears.
6. With the bot and ngrok running, call the number and speak after the greeting.

You should hear your own voice, and terminal 1 should show something like:

```
Connected
Call started: 0XXXXXXXXXX -> 0XXXXXXXXXX
Audio format: {'encoding': 'base64', 'sample_rate': '8000', 'bit_rate': '128kbps'}
Key pressed: 1
Call ended: canceled or call ended
Audio frames received: 1327
```

`Key pressed` appears only if you press a key. `canceled or call ended` is the normal message when the caller hangs up.

If Voicebot isn't in the applet list, ask Exotel support to enable it for your account.

## Messages between Exotel and the bot

| Event | Direction | Meaning |
|---|---|---|
| `connected` | Exotel to bot | The WebSocket is open |
| `start` | Exotel to bot | Call details and `stream_sid` |
| `media` | Both | Base64 audio |
| `dtmf` | Exotel to bot | The caller pressed a key |
| `stop` | Exotel to bot | The call ended |

Audio is raw 16-bit mono PCM at 8000 Hz, little-endian, with no WAV header.

Full reference: [Exotel WebSocket protocol](https://developer.exotel.com/docs/agentstream/websocket-protocol)

## Problems and fixes

| Problem | Fix |
|---|---|
| `ConnectionResetError` when testing locally | Use `ws://localhost`, not `wss://localhost` |
| `opening handshake failed` in the bot's terminal | Something connected without a valid WebSocket request. The bot rejects it and keeps running |
| `No module named 'websockets'` | Activate the virtual environment, then run `pip install websockets` |
| `HTTP 502` through ngrok | The bot isn't running. Start `echo_bot.py` |
| Greeting, then silence, and nothing in terminal 1 | Check the Voicebot URL and that ngrok is running |
| `Call started` appears but there is no echo | Check that the flow uses **Voicebot**, not **Stream** |

## Security

- Never commit API keys, the ngrok authtoken, SIP passwords or real phone numbers.
- This bot has no password. Anyone with the ngrok address can connect while it's running, so stop ngrok when you finish.
- This setup is for testing only. For real callers, use a proper server and add authentication.
