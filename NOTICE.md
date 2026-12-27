# Credits and licenses

Instagram Video Skill was created by **Giridhar Venkateswaran**. Its own code is MIT (`LICENSE`). It relies on other people's work:

| Project | How it is used | License |
|---|---|---|
| [Lemo-Opuscar](https://github.com/lemomo-ai/lemo-opuscar) (LemoLab) | Its renderer, audio helpers and narration are called from your own install. Not bundled. | MIT for code |
| [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M) | Narration voices, through Lemo-Opuscar. Not bundled. | Apache-2.0 |
| [faster-whisper](https://github.com/SYSTRAN/faster-whisper) | Caption timing and the "was it understood" check. Not bundled. | MIT |
| [Praat](https://www.praat.org) through [Parselmouth](https://github.com/YannickJadoul/Parselmouth) | Optional: emotion in the voice. Installed separately. Not bundled. | GPL-3.0 |
| [three.js](https://github.com/mrdoob/three.js) r170 | Real 3D objects. Bundled as `story/three.module.min.js`. | MIT, see `LICENSES/three.js-MIT.txt` |
| [Qwen3-TTS](https://github.com/QwenLM/Qwen3-TTS) (Alibaba Qwen team) | Optional voice trainer. The model and the `qwen-tts` package are downloaded separately. `voice-trainer/train.py` is based on their fine-tuning example, with changes listed in the file. | Apache-2.0, see `LICENSES/Qwen3-TTS-Apache-2.0.txt` |
| [OpenMontage](https://github.com/OpenMontageInc/OpenMontage) | Two ideas only: studying a reference video, and using archive film. No code or text copied. | AGPL-3.0 |
| Abril Fatface, Playfair Display | Bundled fonts | SIL OFL 1.1, see `LICENSES/Fonts-OFL-1.1.txt` |

Other fonts named in the designs come from your own computer, with a fallback if one is missing.

This project is not affiliated with or endorsed by any of them, nor by Instagram, Meta, TikTok, YouTube, Anthropic or LM Studio.
