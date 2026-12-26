# Setup (once)
Tested on macOS with Apple silicon. Linux should work but is untested. It needs a real computer: a phone app or a chat without a terminal can't render.

1. Tell the user in one line: it downloads about 2 GB (drawing library, voice, speech timing) and may add Node or ffmpeg through Homebrew. If they asked you to set it up or to make a video, that is enough to start, unless they object.
2. Run `sh <skill>/scripts/setup.sh`. Allow a long timeout or run it in the background; it takes 5-15 minutes. It ends with `READY` after drawing a test sheet.
3. If it stops, it names what is missing and how to get it. Help the user with that one thing, then run it again. It continues where it stopped.
4. Go straight on to the video they asked for.

`setup.sh --check` lists what is missing and changes nothing. To keep the library somewhere else, set `LIB` to that folder for every command.

Optional, for emotion in the voice: `~/lemo-opuscar/.venv/bin/python -m pip install praat-parselmouth` (or `uv pip install --python ~/lemo-opuscar/.venv/bin/python praat-parselmouth`). Without it, `feel` only raises or lowers the line.
