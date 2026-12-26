# For AI agents

This repository makes finished vertical videos (MP4). These steps work for any agent with a terminal. The user may not be technical: do the work yourself and speak plainly.

1. **Get it.** If this repository is not on the computer yet, clone it to `~/instagram-video-skill`.
2. **Set up once.** Say in one line that about 2 GB will be downloaded, then run `sh skills/instagram-video-skill/scripts/setup.sh`. It takes 5-15 minutes, so allow a long timeout or run it in the background. It is ready when it prints `READY`. If it names a missing program, help the user install it and run it again. `--check` only lists what is missing.
3. **Make the video.** Read `skills/instagram-video-skill/SKILL.md` and follow it to the end. If the user gave a plan, build that plan. If they gave only an idea, choose the details yourself instead of asking.
4. **Hand it over.** Give the full path of the MP4 and the caption, and open the video. Don't stop at a script, a plan or a draft.

Put projects in `~/Instagram Videos/<short-name>` unless the user names a place. Never post anything unless asked.
