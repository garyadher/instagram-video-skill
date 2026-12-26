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

Finished reels are in `My Reels/`: the video (1440x2560, 15 to 30 seconds), `caption.txt`, `cover.jpg`, and `script and sources.txt`.

## Book quizzes
Five questions that get harder. The voice reads each question in full, a 3-second timer ticks, then the answer appears. There are 7 looks (storybook, gaslight, deco, regency, scifi, chalk, poster) and 17 backgrounds, so each quiz suits its book. Every answer must appear in a real source sentence, and a question is never used twice.

## What works without internet
Writing, voice, music, drawing, rendering and checks. Books and pages it has already read are kept in `library/`. Internet is needed only to look up a new book or Wikipedia page.

## Files you can edit
- `my-books.txt`: the books it chooses from
- `rules.json`: your rules, and phrases blocked until a date
- `made.json`: stories already used, so it does not repeat them
- `SYSTEM_PROMPT.md`: how the model should work. Run `python3 install.py` after editing it.

## Limits
- It checks that each proof sentence is really in the source. It cannot judge whether the narration says the same thing, so read `script and sources.txt` and watch the video before posting. For facts that are not from a book itself, the source is usually Wikipedia.
- Pictures come from a built-in set of about 90 objects, 19 scenes and 12 art styles. The model can add simple objects.
- Stories cannot contain people or faces in the pictures.
