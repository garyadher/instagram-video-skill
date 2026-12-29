# Instagram Video Skill by Giridhar Venkateswaran

Unofficial: made independently by Giridhar Venkateswaran. Not affiliated with or endorsed by Instagram or Meta.

Give Claude one sentence and get a complete plan for a 15-30 second vertical video: the hook, the narration, a new picture every one to three seconds, captions, transitions, sound notes and the post text. It works for Instagram Reels, TikTok and YouTube Shorts.

## Make the finished video

This plugin writes the plan. To have Claude make the video too, connect a video tool once. Claude can walk you through it, on your own Claude account.

**Easiest: nothing to install.** Works in the Claude app or on the web, and the video is made online.

1. Say to Claude: *Help me connect HyperFrames by HeyGen from the connector directory.*
2. Choose **Connect** and sign in. You need a HeyGen account, and their plan limits apply.
3. Say: *Use HyperFrames to make this video.*

**On your own computer.** Works in the Claude desktop app, in the **Code** tab. The video is made on your computer, which needs Node.js and FFmpeg, both free.

1. Say to Claude: *Help me install the HyperFrames plugin by HeyGen from the plugin directory. Check whether I have Node.js and FFmpeg, and ask me before you install anything.*
2. Start a new chat in the **Code** tab when it's done.
3. Paste your plan, or ask for a new one, and say: *Use HyperFrames to make this video.*

You only set up once. After that, say: *Plan a reel about ... and make it with HyperFrames.*

Stuck? Say: *It didn't work. Help me fix the HyperFrames setup.*

HyperFrames is made by HeyGen, not by this plugin's author. If you already use another video tool with Claude, such as Remotion, name that one instead. There is also a separate, free [full version of this skill on GitHub](https://github.com/garyadher/instagram-video-skill) with its own voice, music and drawing tools, which you can read about and install yourself.

## What it plans

- **Narrated stories** built around one surprising, checked fact
- **Timed quizzes**: five questions, each harder than the last, with three seconds to answer
- **Carousels**: one idea per picture, ending in a question people want to answer
- **A week or month of ideas**, each with a different look, voice and mood

## What to say

- *Plan a reel about why Frankenstein isn't the monster.*
- *Write a hard five-question quiz about ancient Rome.*
- *Turn this quote into a 20-second reel.*
- *Plan seven reels on Greek myths, one a day, each in a different style.*
- *Make question 4 harder and give me three different hooks.*

## Privacy

This edition has no scripts, connectors, accounts, keys or tracking, and it stores nothing. Claude may search the web to check facts when you ask for a plan. It never posts anything. It installs nothing by itself. If you ask Claude to use a video tool that you connected, your plan goes to that tool under its own privacy terms. The full version is a separate download that you choose to install; its own README lists what it runs and downloads.

## License

MIT. Copyright Giridhar Venkateswaran.
