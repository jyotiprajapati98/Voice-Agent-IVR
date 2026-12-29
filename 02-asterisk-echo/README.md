# Stage 2: echo bot on our own Asterisk

Call extension **100** from a softphone and hear your own voice half a second later.
There is no AI here. The goal is to understand how a phone call reaches our code.

## The flow

```
 Phone app (6001)             Asterisk (Docker)              Python bot
      |                             |                             |
      |--- REGISTER (SIP) --------->|  "6001 is at this address"  |
      |--- INVITE 100 (SIP) ------->|  "I want to call 100"       |
      |<-- 200 OK (SIP) ------------|  dialplan: Answer()         |
      |                             |--- TCP connect, call ID --->|
      |=== voice (RTP, G.711) =====>|=== audio (PCM) ============>|
      |<== voice (RTP, G.711) ======|<== audio (PCM) =============|
      |--- BYE (SIP) -------------->|--- connection closes ------>|
```

| Connection | Protocol | Port | Carries |
|---|---|---|---|
| Phone to Asterisk | SIP over UDP | 5060 | Call setup and hang-up |
| Phone to Asterisk | RTP over UDP | 10000-10100 | Voice |
| Asterisk to bot | AudioSocket over TCP | 9092 | Call ID and voice |

## What happens in one call

1. **Register.** The phone tells Asterisk where it is. Asterisk replies `401` with a
   random challenge, and the phone answers with a hash made from its password.
   The password itself is never sent.
2. **Invite.** The phone asks to call 100 and lists its codecs and the port where it
   wants voice sent. This list is called SDP. Asterisk challenges it again, then accepts.
3. **Dialplan.** `context=from-phone` in `pjsip.conf` sends the call to `[from-phone]`
   in `extensions.conf`, which runs the steps for 100.
4. **AudioSocket.** Asterisk connects to our bot. Asterisk is the client and our bot is
   the server. The first message is the call ID.
5. **Audio.** Every 20 ms the phone sends 160 bytes of G.711. Asterisk converts that to
   320 bytes of PCM for the bot, and converts the bot's reply back.
6. **Hang-up.** The phone sends `BYE`, Asterisk closes the TCP connection, and the bot's
   loop ends.

## The numbers

| | G.711 (phone side) | PCM (bot side) |
|---|---|---|
| Samples per second | 8000 | 8000 |
| Bytes per sample | 1 | 2 |
| One 20 ms frame | 160 bytes | 320 bytes |
| Bit rate | 64 kbit/s | 128 kbit/s |

- **Why 8000 samples per second?** You need twice the highest frequency you want to
  keep, and phone speech stays below 4000 Hz.
- **Why is G.711 half the size?** It stores quiet sounds precisely and loud sounds
  roughly, much as our ears work.
- **Why does the bot need PCM?** Speech models and volume calculations work on plain samples.

## Why UDP for voice, but TCP to the bot?

A lost voice packet is a tiny click. Waiting for it to be resent would delay everything
after it, so RTP uses UDP and skips it. Asterisk and the bot are on the same computer,
where loss isn't a problem, so TCP is simpler.

## Files

| File | Question it answers |
|---|---|
| `asterisk/pjsip.conf.example` | Who can connect? |
| `asterisk/extensions.conf` | What happens when they dial? |
| `asterisk/rtp.conf` | Which ports carry voice? |
| `asterisk/modules.conf` | Which parts of Asterisk are loaded? |
| `audiosocket_echo.py` | What do we do with the audio? |
| `fake_asterisk.py` | Does the bot work without a phone? |
| `softphone.sh` | How do we call from this same computer? |

## Run it

**1. Test the bot alone.** In two terminals:

```
python3 audiosocket_echo.py
python3 fake_asterisk.py        # should print PASS
```

Leave the bot running.

**2. Start Asterisk.** The first build downloads packages.

```
./setup.sh                      # creates the password and prints the login details
sudo docker compose up --build
```

**3. Open a softphone.** Use one of these:

- **On this computer:** download the Linphone AppImage from linphone.org, save it as
  `~/Applications/Linphone.AppImage`, make it executable (`chmod +x`), then run
  `./softphone.sh`. It logs in for you. Wear headphones, or the mic will pick up the echo.
- **On a mobile** on the same network: in Zoiper or Linphone, enter the server, username
  and password from `setup.sh`. Choose **UDP**, and turn encryption off.

**4. Call 101, then 100.**

- **101** is Asterisk's built-in echo. It tests the phone and network only.
- **100** is our Python bot. Watch the loudness bars move as you speak.

Stop Asterisk with Ctrl+C, then `sudo docker compose down`.

## If something goes wrong

| What you see | Likely cause |
|---|---|
| Phone won't register, and nothing is in the Asterisk log | Different network, or a firewall blocks UDP 5060 |
| Phone won't register, and the log says "failed to authenticate" | Wrong username or password |
| Linphone on this computer says "Error during connection" | It wants UDP port 5060, which Asterisk already uses. Start it with `./softphone.sh`, which gives it 5070 |
| 101 connects but is silent | RTP is blocked: UDP 10000-10100 |
| 101 works, but 100 ends immediately, and the log says "Connection refused" | The Python bot isn't running |
| "Unable to load config file" when Asterisk starts | Harmless: optional files we don't use |

To see the raw SIP messages:

```
sudo docker exec ivr-asterisk asterisk -rx "pjsip set logger on"
sudo docker compose logs -f
```

## Security

- Keep this on your local network. Don't open port 5060 to the internet: bots constantly
  scan for phone servers to make expensive calls.
- The bot listens on `127.0.0.1`, because AudioSocket has no password.
- SIP and RTP are not encrypted here. Production systems use TLS and SRTP.

## Exotel compared with this

| | Stage 1: Exotel | Stage 2: Asterisk |
|---|---|---|
| Transport | WebSocket | TCP |
| Audio | base64 text inside JSON | Raw bytes |
| 20 ms of audio | about 428 characters, plus JSON | 323 bytes |
| Who runs the phone server | Exotel | We do |
| Public phone number | Provided | Needs a SIP trunk |

## Questions to practise

1. What is the difference between SIP and RTP?
2. The call connects but nobody hears anything. Where do you look first?
3. Why is one audio frame 320 bytes?
4. Why does each AudioSocket message contain its length?
5. Why does the bot need a call ID?
6. What does calling 101 prove that calling 100 does not?
7. Which line of `audiosocket_echo.py` will the AI replace?
