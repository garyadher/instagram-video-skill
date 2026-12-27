# How it works

No AI video generator is involved. The AI writes a **script and drawing instructions**. Ordinary programs on your computer turn those into sound and pictures, the same way every time.

## The whole journey

```
 your sentence
      |
 1. THE AI WRITES      story.json (words, voice, sounds)  +  scenes.js (drawings)
      |
 2. VOICE              text -> spoken audio
      |
 3. TIMING             when exactly is each word spoken?
      |
      +-------------------------+
      |                         |
 4. PICTURES               5. MUSIC AND EFFECTS
    30 drawings a second      composed by code, mixed with the voice
      |                         |
      +-------------------------+
      |
 6. JOIN               pictures + sound -> one MP4
      |
 7. CHECKS             length, loudness, frozen frames, clear speech
```

The voice comes first because everything else follows it. If a word lands at 3.2 seconds, its caption, picture and sound effect all land at 3.2 seconds.

## Step by step

**1. The AI writes two small files.** `story.json` holds each spoken line and how to say it:
```json
{"id": "c", "say": "And then, it worked.", "feel": "awe", "speed": 0.9, "gap": 0.5,
 "cap": "And then, it *worked*", "music": 0, "fx": [["chime", "worked"]]}
```
`scenes.js` holds one small drawing function per picture. In LM Studio the model doesn't write drawing code. It picks from ready-made scenes and objects, which smaller models handle better.

**2. The voice is made on your computer.** Kokoro, a small speech model, reads each line. If a line has a `feel`, Praat then reshapes its melody: lower and falling for sad, higher and livelier for excited. *(`voice.py`)*

**3. The timing is measured.** Whisper, a speech recognition model, listens to that voice and notes when each word starts and ends. *(`voice.py`)*

**4. The pictures are drawn, frame by frame.** This is the rendering:
- Your computer opens a web browser you can't see, with one blank page containing a canvas, the drawing surface built into every browser.
- For each moment, the program says "draw the video at 3.20 seconds". The page draws the background, objects, type, captions and transition for exactly that moment.
- If the video has a `finish`, the graphics card then lights the drawing: a soft glow from lamps and gold, a drifting pool of light, paper or film texture, and colour grading. *(`finish.js`)*
- Books, coins and other solid objects can be real 3D models with their own lights and shadows, made with three.js. *(`d3.js`)*
- Real moving film can be used for a line or two: `film.py` fetches only those seconds from Archive.org or Wikimedia Commons (open licences only) and saves them as pictures, so each frame is drawn exactly on time.
- It takes a 1440x2560 picture of the page, then asks for the next moment, 1/30 of a second later. A 30-second video is **900 pictures**.
- Five hidden browsers share the work, each drawing its own part of the video. ffmpeg turns the pictures into video as they arrive and joins the parts.

Movement comes from arithmetic: a ball's position is a formula that depends on the time. So the same files give the same pictures, and nothing stutters even on a slow computer. It only takes longer. *(`kit.js`, `objects.js`, `quiz.js`)*

**5. The music is composed from numbers.** There are no recordings or loops. The code builds sound waves for each instrument, plays chords and melody in the chosen mood, adds effects at the right words, and turns the music down while the voice speaks. *(`score.py`)*

**6. Everything is joined.** ffmpeg combines pictures and sound, sets the volume to -14 LUFS (a common target for online video), and saves an H.264 MP4, which phones and social apps accept.

**7. It is checked.** The program measures the size, length, loudness, and any black or frozen frames. Whisper listens to the final video and compares what it hears with the script, to catch mumbled words. *(`story.py`)*

## Python libraries

A library is code other people wrote and share, so nobody has to start from zero.

| Library | What it does here |
|---|---|
| **kokoro-onnx** | Runs the Kokoro voice model: text in, speech out |
| **onnxruntime** | The engine under Kokoro. Runs AI models on an ordinary processor |
| **espeakng-loader** | Loads eSpeak NG, which works out how words are pronounced |
| **faster-whisper** | Speech recognition, for word timing and the final listening check |
| **ctranslate2** | The engine under faster-whisper |
| **praat-parselmouth** | Praat, a tool speech scientists use. Gives lines their emotion. Optional |
| **numpy** | Fast maths on long lists of numbers. Sound is 48,000 numbers a second, so all the music is made with it |
| **scipy** | Sound filters, such as making a drum duller or a noise brighter |
| **soxr** | Converts audio between sample rates cleanly |
| **soundfile** | Reads and writes WAV files |

The LM Studio tool server (`server.py`) uses only what comes with Python.

## Other programs

| Program | What it does here |
|---|---|
| **Python** | Runs the voice, music, checks and overall order of work |
| **Node.js** | Runs the part that controls the hidden browser |
| **Playwright** and **Chromium** | The hidden browser that draws every frame |
| **[three.js](https://github.com/mrdoob/three.js)** | Draws the 3D objects. Included |
| **ffmpeg** | Turns pictures and sound into an MP4 |
| **[Lemo-Opuscar](https://github.com/lemomo-ai/lemo-opuscar)** | An open-source library that provides the frame-by-frame renderer, sound tools and voice setup this project builds on |

Licences and credits are in [NOTICE.md](NOTICE.md).

## How LM Studio fits in

A model on its own can only write text. **MCP** (Model Context Protocol) is a standard way to give it tools.

```
 you  <->  LM Studio + model  <-- MCP -->  server.py  ->  make.py  ->  steps 2-7  ->  My Reels
```

`install.py` tells LM Studio how to start `server.py`. That server offers tools such as `search_facts` and `create_reel`. The model fills in a form, for example nine lines with a scene and an object each. The server checks the form, and checks that every quoted source sentence really is in the source. Then it starts the video maker.

## What leaves your computer

Voice, music, drawing and checking all happen on your computer. Nothing is uploaded.
- **Internet is used** to download the tools once, to look up facts, and to find free photos on Wikimedia Commons.
- **With LM Studio**, the writing is local too.
- **With Claude, Codex, Cursor or Gemini**, your messages go to that company, as in any chat with them.

## Where to look in the code

| File | Job |
|---|---|
| `skills/instagram-video-skill/scripts/story.py` | Runs the steps in order, and the checks |
| `.../story/voice.py` | Voice, emotion, word timing |
| `.../story/score.py` | Music, effects, mixing |
| `.../story/kit.js` | Drawing tools, captions, transitions |
| `.../story/finish.js`, `d3.js` | Light, glow and texture; 3D objects |
| `.../scripts/film.py`, `study.py` | Real film clips; taking a saved reel apart to learn from it |
| `.../story/objects.js`, `quiz.js` | Ready-made objects and quiz scenes |
| `lm-studio/server.py`, `make.py` | The LM Studio tools |
| `voice-trainer/` | Optional: record, train and use your own voice, on your own computer |
| `lm-studio/kit/photos.py`, `photo_scenes.js`, `myvoice.py` | Free photos with credits, their scenes, and one narrator in your own voice |
