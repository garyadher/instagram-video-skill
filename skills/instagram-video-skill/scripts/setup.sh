#!/bin/sh
# One-time setup for the Instagram Video Skill, by Giridhar Venkateswaran. Safe to run again.
#   sh setup.sh          install what is missing, then draw a test video sheet
#   sh setup.sh --check  only say what is missing; change nothing
# It installs into ~/lemo-opuscar (drawing library, voice) and ~/.cache/huggingface (speech timing).
# If Homebrew is present it also installs Node or ffmpeg when they are missing. It never uses sudo.
set -e
HERE=$(cd "$(dirname "$0")" && pwd -P); SKILL=$(dirname "$HERE"); LIB=${LIB:-$HOME/lemo-opuscar}; PY=$LIB/.venv/bin/python
CHECK=; [ "$1" = --check ] && CHECK=1
say() { printf '\n%s\n' "$1"; }
has() { command -v "$1" >/dev/null 2>&1; }
node_ok() { has node && has npm && [ "$(node -p 'process.versions.node.split(".")[0]')" -ge 20 ]; }
ff_ok() { has ffmpeg && has ffprobe; }

case "$(uname -s)" in Darwin|Linux) ;; *) echo "This needs a Mac or Linux. On Windows, try it inside WSL (not tested)."; exit 1 ;; esac

need=; tools=
has git || need="$need git"; has python3 || need="$need python3"
node_ok || tools="$tools node"; ff_ok || tools="$tools ffmpeg"

if [ -n "$CHECK" ]; then
  [ -z "$need$tools" ] || echo "MISSING programs:$need$tools"
  { [ -x "$PY" ] && [ -f "$LIB/core/tts/kokoro-v1.0.onnx" ]; } || echo "MISSING drawing library and voice (most of a 2 GB download)"
  for m in base.en small.en; do [ -d "$HOME/.cache/huggingface/hub/models--Systran--faster-whisper-$m" ] || echo "MISSING speech timing model $m"; done
  [ ! -x "$PY" ] || "$PY" -c "import parselmouth" 2>/dev/null || echo "OPTIONAL praat-parselmouth (more emotion in the voice)"
  echo "Check finished."; exit 0
fi

if [ -n "$need" ]; then
  echo "Please install first:$need"; [ "$(uname -s)" = Darwin ] && echo "On a Mac, run: xcode-select --install"
  echo "Then run this again."; exit 1
fi
if [ -n "$tools" ]; then
  if has brew; then say "1/4 Installing$tools with Homebrew"; brew install $tools
  else
    echo "Please install first:$tools"; echo "Easiest on a Mac: install Homebrew from https://brew.sh and run this again; it will do the rest."
    echo "Or: Node 20+ from https://nodejs.org and ffmpeg 7+ from https://ffmpeg.org/download.html"; exit 1
  fi
else say "1/4 Programs: ready"; fi

# uv fetches the right Python for the voice, whatever version this computer has
if ! has uv; then
  T=$HOME/.cache/instagram-video-skill/tools; [ -x "$T/bin/uv" ] || { python3 -m venv "$T" && "$T/bin/python" -m pip install --quiet --disable-pip-version-check uv; }
  PATH=$T/bin:$PATH; export PATH
fi

say "2/4 Drawing library and voice (the long part: 5-15 minutes)"
if [ -x "$PY" ] && [ -f "$LIB/core/tts/kokoro-v1.0.onnx" ]; then echo "ready"
else
  [ -d "$LIB/core/render" ] || git clone --quiet --depth 1 https://github.com/lemomo-ai/lemo-opuscar.git "$LIB"
  LEMO_OPUSCAR_HOME=$LIB sh "$LIB/plugin/skills/lemo-opuscar/scripts/setup.sh" deps voice
fi

say "3/4 Speech timing for captions"
L=$(mktemp)
if "$PY" -c "from faster_whisper import WhisperModel as W
for m in ('base.en','small.en'): W(m,device='cpu',compute_type='int8')" >"$L" 2>&1; then rm -f "$L"; echo "ready"
else tail -5 "$L"; echo "The download did not finish. Check the internet connection and run this again."; exit 1; fi
# Praat (small, optional) lets a line sound sad, excited or happy
"$PY" -c "import parselmouth" 2>/dev/null || uv pip install --quiet --python "$PY" praat-parselmouth || echo "note: could not add praat-parselmouth; videos still work, with less emotion in the voice"

# let AI tools find the skill from any folder (skipped when a plugin manager installed it, or if one is already there)
case "$SKILL" in */plugins/*) ;; *)
  for d in "$HOME/.claude" "$HOME/.agents"; do
    [ "$d" = "$HOME/.agents" ] || [ -d "$d" ] || continue
    t=$d/skills/instagram-video-skill; mkdir -p "$d/skills"; [ -e "$t" ] || [ -L "$t" ] || { ln -s "$SKILL" "$t"; echo "added to $d/skills"; }
  done ;;
esac

say "4/4 Testing"
W=$(mktemp -d); export LIB
if python3 "$HERE/story.py" new "$W/test" --quiz >/dev/null && python3 "$HERE/story.py" draft "$W/test" > "$W/log" 2>&1 && [ -f "$W/test/out/draft.jpg" ]; then rm -rf "$W"
else tail -5 "$W/log"; echo "The test did not finish. Files: $W"; exit 1; fi
say "READY. Now ask your AI: \"Make me a video about ...\""
