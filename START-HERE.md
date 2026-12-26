# Make your video

You need a Mac (Linux may work). A phone, or an AI chat in a web browser, can plan a video but can't make the file.

**Pick one way:**

| | A. An AI coding app | B. LM Studio |
|---|---|---|
| Best if | You already use Claude, Codex, Cursor or Gemini | You want it free and running on your own Mac |
| You do | Paste one message | Follow 8 steps once, then just chat |
| Needs | An account with that app | An Apple silicon Mac, ideally with 32 GB of memory or more |

Curious what happens behind the scenes? Read [How it works](HOW-IT-WORKS.md).

---

# A. With an AI coding app

## 1. Open one of these on your computer
- **Claude**: the desktop app, **Code** tab
- **Codex**, **Cursor**, **Gemini CLI**, or another AI coding app
- No account? Use [LM Studio](#b-with-lm-studio-step-by-step), below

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

---

# B. With LM Studio, step by step

[LM Studio](https://lmstudio.ai) is a free app that runs an AI model on your own Mac. This project adds a set of tools to it called **Reel Studio**. You chat, and the model uses those tools to research, write and make the video.

You do steps 1-5 once. Allow about an hour, mostly waiting for downloads. Button names below are from LM Studio 0.4.31, so yours may differ slightly.

## Before you start
- **Mac:** Apple silicon (M1 or newer) with macOS 14 or newer. LM Studio doesn't support Intel Macs. To check, open the Apple menu > **About This Mac**. Note your **Memory** too.
- **Free space:** about 10 GB with a small model, 30 GB or more with a larger one.

## Step 1. Install LM Studio
1. Download it from [lmstudio.ai](https://lmstudio.ai) and drag it into **Applications**.
2. Open it once and finish its welcome screens. This creates the folder that step 3 needs.
3. Turn on the full controls: **Settings** > **Developer** > **Enable Developer Mode**. Without this, some buttons in later steps are hidden.

## Step 2. Install the video maker
Open **Terminal**: press `Cmd + Space`, type `Terminal`, press Return. A window opens where you paste commands. Paste one, press Return, and wait until it finishes before the next.

**2a. Apple's basic tools.** Click **Install** in the window that appears. If it says they are already installed, carry on.
```sh
xcode-select --install
```

**2b. Homebrew**, a free installer for Mac tools. Copy the install command from [brew.sh](https://brew.sh) and run it. It asks for your Mac password. Nothing shows while you type; that is normal. When it ends, it may print **Next steps** with a few more lines: run those too.

**2c. This project.**
```sh
git clone https://github.com/garyadher/instagram-video-skill ~/instagram-video-skill
```

**2d. Everything it needs** (about 2 GB, 5-15 minutes).
```sh
sh ~/instagram-video-skill/skills/instagram-video-skill/scripts/setup.sh
```
It is done when you see **READY**. If it stops, read its last lines, fix what it names, and run the same command again. It carries on from where it stopped.

## Step 3. Connect it to LM Studio
```sh
python3 ~/instagram-video-skill/lm-studio/install.py
```
Every line should start with `OK`. If one says `MISSING`, it prints the command that fixes it. Then **quit LM Studio completely** (`Cmd + Q`) and open it again.

This adds two things to LM Studio: the **reel-studio** tools, and a preset called **Reel Studio** that tells the model how to work. Your other tools and presets are kept.

*Keep the `instagram-video-skill` folder where it is. If you move it, run this step again.*

## Step 4. Download a model
The model is the "brain" that writes your script.

1. Open the **Discover** tab (`Cmd + 2`) and search, for example `qwen`.
2. Choose one marked **Trained for Tool Use**. This matters most: a model without it can chat but can't make a video.
3. Pick a size for your Mac's memory. For the version, choose one with **4-bit** or **Q4** in its name.

| Your Mac's memory | Model size to look for | What to expect |
|---|---|---|
| 16 GB | About 8-9B | Tight. Close other apps. Plainer scripts, more corrections |
| 24-36 GB | About 9-20B | Comfortable |
| 48 GB or more | About 30-35B | Best scripts |

"B" means billions of parameters, roughly how big the brain is. We tested a 9B model (it worked, but its scripts were duller) and a 35B model (good). The memory figures are estimates.

## Step 5. Load the model with enough memory for the job
Models start with a short memory for the conversation, called **context length**. Making a video needs more.

1. Go to the **Chat** tab and click **Select a model to load** at the top.
2. Turn on **Manually choose model load parameters**, then click your model.
3. Set **Context Length** to **40000**.
4. Turn on **Remember settings**, so you only do this once. Click **Load Model**.

If the Mac slows to a crawl or the model won't load, choose a smaller model instead of a shorter context length.

## Step 6. Start a chat with Reel Studio
Do this for each new chat:

1. Click **+** (`Cmd + N`) for a new chat.
2. Open the settings panel on the right (**Show Settings**). Under **Select a Preset...**, choose **Reel Studio**.
3. Click the **plug icon** (Integrations) by the message box and switch on **reel-studio**.

## Step 7. Ask for a video
Type one of these:
- `Make me a new reel`
- `Make a reel about Moriarty`
- `Make a Sherlock Holmes quiz with 5 questions that get harder`

LM Studio asks before each tool runs. Click **Proceed**, or choose **Always allow any tool from** reel-studio so it stops asking.

You will see the model work through these tools:

| Tool | What it is doing |
|---|---|
| `get_started` | Reading the rules, your book list, and the pictures it can use |
| `search_facts`, `read_source` | Finding a true story in free classic books or Wikipedia |
| `create_reel` or `create_quiz` | Handing in the script. If something is wrong, it is told what to fix and tries again |
| `find_photos`, `prepare_photos`, `create_photo_reel` | For a reel about a real person: finding free photos, cutting them out, handing in the script |
| `confirm_reel` | Starting the voice, pictures and music |
| `check_reel` | Waiting for the finished file |

The video itself takes about 1-3 minutes on a fast Mac, longer on others.

## Step 8. Find your video
```sh
open ~/instagram-video-skill/lm-studio/"My Reels"
```
Each video has its own folder:
- the **MP4**, ready to upload
- `caption.txt`, the post text
- `cover.jpg`, a cover picture
- `script and sources.txt`, the script with a source for its facts. **Read this and watch the video before you post**

To change something, say so in the same chat: *Change beat 3 to a night scene.*

## Make it yours
Open these in TextEdit, from `instagram-video-skill/lm-studio`:
- `my-books.txt`: the books and authors it picks stories from
- `rules.json`: rules it must always follow

## If LM Studio gets stuck

| What you see | What to do |
|---|---|
| `command not found: brew` after installing Homebrew | Run the **Next steps** lines Homebrew printed, or close Terminal and open a new window |
| No **Reel Studio** preset, or no **reel-studio** under the plug | Run step 3 again, then quit LM Studio with `Cmd + Q` and reopen it |
| It writes a script in the chat but makes no video | The **reel-studio** switch is off, or the model isn't trained for tool use. Check steps 4 and 6 |
| It stops halfway, forgets things or repeats itself | Context length is too short. Check step 5, then start a new chat |
| It keeps getting the script rejected | Usual with small models. Say *Fix only what the tool named, then try again*, or use a larger model |
| "No internet, or the site did not answer" | It needs internet only to look up a new book or page. Try again, or ask for a book it already used |
| "The drawing step failed" or "The voice step failed" | Run step 2d again. It tests everything and says what is missing |

**To get the latest version later:**
```sh
cd ~/instagram-video-skill && git pull && sh skills/instagram-video-skill/scripts/setup.sh && python3 lm-studio/install.py
```
If you edited `my-books.txt` or `rules.json`, keep a copy first. Git may ask you to set your changes aside.
