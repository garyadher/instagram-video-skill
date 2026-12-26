# Make your video

You need a Mac (Linux may work) and an AI app that can use your computer. A phone, or an AI chat in a web browser, can plan a video but can't make the file.

## 1. Open one of these on your computer
- **Claude**: the desktop app, **Code** tab
- **Codex**, **Cursor**, **Gemini CLI**, or another AI coding app
- No account? Use the free [LM Studio version](lm-studio/README.md)

## 2. Paste this message
Change the last line to your idea, or paste a plan you already have.

```text
Set up the Instagram Video Skill on this computer: get https://github.com/garyadher/instagram-video-skill and follow its AGENTS.md.
Then make me the finished video file and open it.

My video: a Sherlock Holmes quiz with 5 questions that get harder
```

Say yes when the app asks for permission to run things.

## 3. Watch your video
The first time takes about 5-15 minutes longer, because it downloads about 2 GB. After that, a video usually takes a few minutes. You get an MP4 and a caption, ready to upload.

**Next time, just ask:** *Make me a video about ...*

## Want to change something?
Say it in plain words: *Make question 4 harder. Use a deeper voice. Make the third picture a ship in a storm.*

## Planning somewhere else first?
Plan in any AI chat, on any device. Then paste the whole plan after **My video:** in the message above.

To plan in an AI without this skill, paste this:

```text
Plan a 15-30 second vertical video about: [your idea]
Give me: a hook for the first 3 seconds, 45-65 words of narration, a new picture every 1-3 seconds, short captions, the art style, the music mood, a one-word question for the comments, and a source for every fact.
```

## If it gets stuck
Paste this into the same chat: *Run the skill's setup again, read the message it prints, and fix what is missing.*

| It says | Do this |
|---|---|
| Please install first: git, python3 | Run `xcode-select --install`, click Install, then try again |
| Please install first: node, ffmpeg | Install [Homebrew](https://brew.sh), then try again. The rest is automatic |
| "I can't run commands" or "I can't make files" | You are in a chat without computer access. Use an app from step 1 |
