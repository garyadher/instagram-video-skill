# Turn your plan into a finished video

You have a plan, or just an idea. Pick one way to make the video, set it up once, and Claude does the rest.

## Which one should I pick?

| | Pick this if | You need | Made |
|---|---|---|---|
| **[1. HyperFrames](#1-hyperframes-the-quickest)** | You're new to this, or not sure. **Start here** | A HeyGen account; their plan limits apply | Online |
| **[2. Remotion](#2-remotion-on-your-own-computer)** | You want videos made on your own computer | The Claude desktop app and Node.js | Your computer |
| **[3. The full version of this skill](#3-the-full-version-of-this-skill)** | You want voice, music and quality checks built in, in this skill's own style | A Mac (Linux may work) and about 2 GB of space | Your computer |

## 1. HyperFrames, the quickest

Nothing to install.

1. Open Claude in a web browser or the desktop app and say:
   ```text
   Help me connect HyperFrames by HeyGen from the connector directory. Go one step at a time and wait for me.
   ```
   You can also do it yourself: **Customize**, then **Connectors**, then search for *HyperFrames*.
2. Choose **Connect** and sign in to HeyGen.
3. In the chat with your plan, say:
   ```text
   Use HyperFrames to make this video. Keep it vertical, 9:16, and follow my plan shot by shot. Tell me first if you can't add a voice or music.
   ```
4. When it's done, say *Send me the MP4 download link.*

**Claude doesn't use it?** Check that HyperFrames is on for that chat under **+**, then **Connectors**. Or start a new chat and paste your plan.

## 2. Remotion, on your own computer

Free for individuals and teams of up to 3. Larger companies need [a licence](https://www.remotion.dev/docs/license). Remotion has no narrator of its own, so plan on captions, or record your own voice.

1. Open the Claude desktop app, go to the **Code** tab, choose a new empty folder, and say:
   ```text
   Help me add the Remotion plugin from Claude's plugin directory. Check whether I have Node.js, explain anything that's missing, and ask me before you install it. Go one step at a time and wait for me.
   ```
2. Approve the steps you're happy with. If Claude can't see Remotion afterwards, start a new chat.
3. Paste your plan and say:
   ```text
   Use Remotion to make this video. Keep it vertical, 9:16, and follow my plan shot by shot. Check the finished file, then open it.
   ```

## 3. The full version of this skill

1. On your Mac, open the Claude desktop app's **Code** tab, or another AI coding app.
2. Paste this, with your plan or idea on the last line:
   ```text
   Set up the Instagram Video Skill on this computer: get https://github.com/garyadher/instagram-video-skill and follow its AGENTS.md.
   Then make me the finished video file and open it.

   My video: a Sherlock Holmes quiz with 5 questions that get harder
   ```
3. Say yes when it asks for permission. The first time downloads about 2 GB.

More help is in [START-HERE](START-HERE.md).

## After the first time

No more setup. Just say *Plan a reel about ... and make the video.*

## If you get stuck

Tell Claude what you see:

```text
The setup didn't work. This is what I see: (describe it or add a screenshot). Fix one thing at a time.
```

If it still doesn't work after two tries, use option 1.

HyperFrames is made by HeyGen and Remotion by Remotion, not by this skill's author. Their menus, prices and limits can change.
