# Reel Studio for LM Studio

Part of the Instagram Video Skill by Giridhar Venkateswaran.

Lets a model in LM Studio research, write, voice, draw and save finished Instagram reels on your own computer. It does not post or schedule anything.

**New to this? Follow the [step-by-step guide](../START-HERE.md#b-with-lm-studio-step-by-step).** This page is the short version.

## Use it
1. Run `python3 install.py`. It lists anything missing with the command to install it, then connects itself to LM Studio. Quit and reopen LM Studio once.
2. Load a model that is good at using tools and set its context length to 40,000 or more. In tests, a 35B model made good reels in 2 to 5 minutes on an M5 Max. A 9B model worked, but its scripts were duller and needed more corrections.
3. Start a chat, choose the preset **Reel Studio**, and switch on **reel-studio** in the tools (plug) menu.
4. Ask, for example: "Make me a new reel", "Make a reel about Moriarty", "Change beat 3 to a night scene", or "Make a Sherlock Holmes quiz with 5 questions that get harder".

LM Studio asks before each tool runs. You can choose to always allow reel-studio.

Finished reels are in `My Reels/`: the video (1440x2560, 15 to 30 seconds, or up to 48 for a photo reel), `caption.txt`, `cover.jpg`, and `script and sources.txt`. Every video is saved twice: one with everything, and one ending in `-add-your-music.mp4` with only the voice and the transition sounds, so you can add a track in the Instagram app.

**Sounds.** Each video gets 5 to 10 different transition sounds from a set of 100, all made by code, and most cuts stay silent. Hear them all: `python3 kit/sounds.py sheet sounds.wav`.

**No repeats.** The same photo or drawn scene is never shown twice in a video, and a photo used in one video is not used in the next.

**Names.** If a name is said wrongly, add it once to `names.json`, such as `{"Siobhan": "Shivawn"}`. Every later video uses it.

**Engagement first, and it learns.** The prompt makes the model test every idea (stop, stay, send, argue) and pick a different kind of opening each time. After each reel it saves at least 3 weak points to `lessons.json`, and the next reel starts from them. That file stays on your computer. Tell it your views, watch time and shares, and it learns from those too.

## Book quizzes
Five questions that get harder. The voice reads each question in full, a 3-second timer ticks, then the answer appears. There are 7 looks (storybook, gaslight, deco, regency, scifi, chalk, poster) and 17 backgrounds, so each quiz suits its book. Every answer must appear in a real source sentence, and a question is never used twice.

## Photo reels about real people
Ask: "Make a photo reel about Ella Fitzgerald". The model then:
1. Reads the person's page and looks for facts few people know. The opening line must be one of them, and it is refused if it comes from the first part of the page, which everybody has read.
2. Finds free photos on Wikimedia Commons and Flickr, with date, photographer and licence. If your channel earns nothing, you can also allow non-commercial licences with `"photos_noncommercial": true` in `rules.json`. It cuts the person out, turns the photo black and white, and keeps only the team colour. Credits go into the caption automatically.
3. Records **one narrator from start to finish**: a studio voice, or your own (below).
4. Builds the video: 20 kinds of picture (cut-outs, full-colour action photos, a table of statistics, your club's badge from `badges/`), 1 or 2 pictures a sentence, warm light flares and other transitions, spinning 3D ball, cup and heart, and music that changes with the story while the voice stays the same.

`length: long` gives 36 to 48 seconds, `short` gives 15 to 30. Prepared photos stay in `library/photos/`; `last-photos.jpg` there shows the latest ones. Look at it, because the model cannot see whether a photo shows the right person.

**Your own voice (optional).** Train or copy your voice with the [voice trainer](https://github.com/garyadher/instagram-video-skill/tree/main/voice-trainer) and keep it running. Then make a file `my-voice.json` in this folder:
```json
{"service": "my_voice"}
```
Every reel, quiz and photo reel is now read in your voice. Ask for "a studio voice" when you want one of the others, or delete the file to go back.

Without the trainer, photo reels can also copy a short clip on Apple silicon. You need a Python with `mlx-audio`, a Qwen3-TTS Base model folder, and a clear recording of yourself, 5 to 15 seconds long:
```json
{"python": "~/path/to/venv/bin/python", "model": "~/path/to/model", "clip": "~/path/to/me.wav", "clip_words": "Exactly the words spoken in the clip."}
```
It makes at least 3 takes of each line and keeps the clear one that sounds most like the opening line. Use only your own voice, or one you have clear permission to use. The file and the recording stay on your computer.

## What works without internet
Writing, voice, music, drawing, rendering and checks. Books and pages it has already read are kept in `library/`. Internet is needed only to look up a new book or Wikipedia page, or to find new photos.

## Files you can edit
- `my-books.txt`: the books it chooses from
- `rules.json`: your rules, and phrases blocked until a date
- `made.json`: stories already used, so it does not repeat them
- `SYSTEM_PROMPT.md`: how the model should work. Run `python3 install.py` after editing it.

## Limits
- It checks that each proof sentence is really in the source. It cannot judge whether the narration says the same thing, so read `script and sources.txt` and watch the video before posting. For facts that are not from a book itself, the source is usually Wikipedia.
- Pictures come from a built-in set of about 90 objects, 19 scenes and 12 art styles. The model can add simple objects.
- Book stories cannot contain people or faces in the pictures. Photo reels can show a real person, but only from free photos. You are responsible for how you use a person's image.

## Optional extras
- **Depth in photos:** run `kit/depth.py install` once with the Python environment from the install step (99 MB, Apache 2.0). The camera then moves inside whole photos.
- **Several openings:** ask for 2 or 3 openings for one photo reel, to test them as Instagram trial reels. To ask for them on every football reel, add `"football_openings": 3` to `rules.json`.
