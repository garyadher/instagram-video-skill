# Instagram Video Skill

**Type one sentence. Get a finished vertical video.** Script, voice, animation, captions, music and quality checks, made on your own computer by your AI.

Created by **Giridhar Venkateswaran**.

![Example videos made with the skill](media/preview.gif)

> "Make a Sherlock Holmes quiz with 5 questions that get harder."

That is the whole prompt. You get a 1440x2560 MP4 and a caption, ready for Instagram Reels, TikTok or YouTube Shorts.

## Make your first video

**1.** On your computer, open the Claude desktop app (**Code** tab), Codex, Cursor, Gemini CLI or another AI coding app.

**2.** Paste this, with your own idea on the last line:

```text
Set up the Instagram Video Skill on this computer: get https://github.com/garyadher/instagram-video-skill and follow its AGENTS.md.
Then make me the finished video file and open it.

My video: a Sherlock Holmes quiz with 5 questions that get harder
```

**3.** Say yes when it asks for permission. The first time downloads about 2 GB. After that, just ask: *Make me a video about ...*

Not sure this is for you, or want something with nothing to install? [MAKE-YOUR-VIDEO.md](MAKE-YOUR-VIDEO.md) compares three ways to make the video and walks you through each one.

Stuck, or already have a plan? See [START-HERE.md](START-HERE.md). It also has a **step-by-step LM Studio guide for beginners**.

## No paid video tools

You don't need Seedance or another AI video generator, a stock library, a voice subscription, a music licence or an editing app. The pictures are drawn by code, the music is composed for each video, and the voice runs on your computer. No credits are used up, and there is no watermark.

You do need an AI app that can run things on your computer, or the included [LM Studio version](lm-studio/README.md), which uses a free model running on your own machine.

## Use your own voice

The [voice trainer](voice-trainer/README.md) teaches your computer to speak like you. Read lines aloud on a simple page, press Train, and your videos are read in your voice. It runs on your computer, and your recordings never leave it.

## What it makes

| | |
|---|---|
| **Timed quizzes** | 5 questions, each harder. The voice reads each one in full, a 3-second timer ticks, the answer lands. Fonts, colours and pictures match the subject |
| **Narrated stories** | One surprising fact in 15-30 seconds, with a new picture for every thought |
| **Picture posts** | 6-9 swipeable images, plus a silent reel ready for a trending track |
| **Whole series** | A week of videos in one request, each with a different look, voice and transitions |

Inside every video:
- 19 transitions: page turns, ink, tears, glitch, zoom, spin and more
- 100 transition sounds made by code, varied in every video instead of a whoosh on every cut
- Two versions of every video: the full mix, and voice with transition sounds only, so you can add a trending track
- Moving type, counters, charts, arrows, highlighters, confetti and countdown timers
- About 120 ready-made drawn objects, 17 quiz rooms and 7 quiz themes. Claude can draw new ones
- 8 narrator voices, with speed and pitch directed line by line
- Captions timed to the spoken words
- Original music in 8 moods
- Automatic checks for length, loudness, black or frozen frames, pacing, and whether the narration can be understood

## Other ways to install

The message above works in every app. In Claude Code you can also install it as a plugin, then say *"Set up the Instagram Video Skill"*:
```
/plugin marketplace add garyadher/instagram-video-skill
/plugin install instagram-video-skill@instagram-video-skill
```
By hand, with Node 20+, ffmpeg 7+ and Python 3:
```sh
git clone https://github.com/garyadher/instagram-video-skill ~/instagram-video-skill
sh ~/instagram-video-skill/skills/instagram-video-skill/scripts/setup.sh
```
**LM Studio** (free local model): follow the [beginner guide](START-HERE.md#b-with-lm-studio-step-by-step).

## How to prompt it

Start simple:
- *Make me a reel about why Frankenstein isn't the monster.*
- *Make a hard quiz about ancient Rome.*
- *Turn this quote into a reel: "..."*
- *Make a carousel: which classic house would you spend a night in?*

Add direction when you want it. **Subject + format + mood + who it's for** works well:
- *Make a 25-second reel about how coffee reached Europe. Vintage map style, calm British voice, for coffee lovers.*
- *Make a Jane Austen quiz. Soft paper look, easy first question, a last question only real fans will know.*
- *Make a reel about the Antikythera mechanism. Dark and mysterious, end with a question people will argue about.*

Change it in plain words:
- *Make question 4 harder.* / *Use a deeper voice.* / *The third picture should be a ship in a storm.* / *Give me three different hooks.*

## Automate it

- *Plan and make 7 reels on Greek myths, one per day, each in a different style.*
- *Every morning at 7, make one quiz from the topics in topics.txt and save it to my Reels folder.*
- *Make next week's videos, then schedule them with my Buffer connection. Show me the dates first.*

Recurring jobs use Claude's scheduled tasks and need your computer to be on. The skill makes the files. Posting needs a scheduler you have connected yourself.

## How it works

```
your sentence -> story.json + scenes.js -> voice -> word timings -> music + drawing -> checks -> MP4
```

Claude writes two short files. The kit does the rest. [How it works](HOW-IT-WORKS.md) explains the rendering and every library in plain words. A quiz needs only the first file:

```json
{"ask": ["Where does Holmes", "keep his tobacco?"], "answer": "A PERSIAN SLIPPER",
 "level": "TRICKY", "room": "study", "object": "pipe"}
```

You can also run it by hand:
```sh
S=skills/instagram-video-skill/scripts/story.py
python3 $S new my-quiz --quiz     # or --photo, or nothing for a story
python3 $S draft my-quiz          # voice, timing and one sheet of every picture
python3 $S build my-quiz          # the finished video
```

## What it runs, downloads and sends

- Runs Python, Node, a hidden browser window and ffmpeg on your computer to draw, voice and assemble videos.
- One-time downloads: the Lemo-Opuscar library and voice, and the speech-timing model on first use.
- No accounts, keys, tracking or uploads. Claude may look up facts on the web. The LM Studio version looks up books on Project Gutenberg and Wikipedia, and free photos on Wikimedia Commons.

`directory-plugin/` is a smaller, text-only edition for Claude's plugin directory. It plans videos but doesn't render them.

## Good to know

- Unofficial: made independently by Giridhar Venkateswaran. Not affiliated with or endorsed by Instagram or Meta.
- Tested on macOS with Apple silicon only. Linux should work but hasn't been tried. It can't render inside a phone app.
- The style is illustrated motion graphics, not realistic footage or people.
- The voice is computer-generated. Each platform has its own rules on labelling AI content, so check them.
- Claude is told to check facts against sources, but read the script before you post. Listen once too: the checks can't judge taste.
- For books, films and brands you don't own, stick to facts and your own drawings.
- No tool can promise views. This one makes it quick to try more ideas.

## License

MIT, © 2026 Giridhar Venkateswaran. If you share or build on it, keep the license notice. Credits for other projects are in [NOTICE.md](NOTICE.md).
