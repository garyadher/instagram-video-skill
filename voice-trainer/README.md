# Voice trainer

**Teach your computer to speak in your own voice.** Read some lines aloud, press Train, and get a voice that can read any text. Everything runs on your computer. Nothing is uploaded, and there is no account, key or fee.

This folder starts empty: it contains no recordings and no ready-made voice.

## Start
You need about 12 GB of free disk space and Python 3.10 to 3.13. If you have the free tool [uv](https://docs.astral.sh/uv/), any Python will do.

```sh
git clone https://github.com/garyadher/instagram-video-skill
cd instagram-video-skill/voice-trainer
python3 start.py
```
On Windows type `python start.py`. The first start asks before it downloads about 6.5 GB: the Python packages, the free voice model and the word checker. If it is interrupted, run it again and it carries on. After that, the same command just opens the page.

You can also ask your AI app: *"Set up the voice trainer from the Instagram Video Skill and open it."*

## The four steps on the page
1. **Confirm that it is your voice.**
2. **Read aloud.** The page shows a line and a feeling. Press Record, read, press Stop. It tells you at once if a word was missed, or if you were too loud or too quiet. Already have recordings? Add the files: they are cut into lines and written down for you. Then check the words.
3. **Train** (optional). Afterwards you hear three sentences it never trained on: really you, the trained voice and the quick copy. Keep the one that sounds like you.
4. **Speak any text**, and save it as a sound file. Every piece is listened to and recorded again if a word is wrong.

## How much to record
| Recorded | What you can do |
|---|---|
| 3 or 4 lines | The **quick copy**, with no training |
| 20 lines and 2 minutes | The least for training |
| 10 to 15 minutes | A good trained voice |

A quiet room, one microphone and your normal accent matter more than length. Don't mix old recordings from another microphone with new ones. Act the feelings, because a flat reading gives a flat voice.

## Which computer
| | Quick copy | Training |
|---|---|---|
| Mac with Apple silicon | 16 GB of memory or more | 64 GB or more. It uses about 41 GB while it runs, and took about 2 minutes for 6 minutes of speech on an M5 Max |
| NVIDIA card | 8 GB or more | 40 GB or more |
| No graphics chip | Works, but slowly | No |

Tested on a Mac with Apple silicon. The NVIDIA, Windows and Linux paths are written but **not tested yet**, and the smaller memory sizes are estimates. The word checker and the reading lines are for English.

## Use your voice in videos
Keep the trainer running. In `story.json` write `"voice": "service:my_voice"`. For the LM Studio version, make a file `lm-studio/my-voice.json` with `{"service": "my_voice"}`. More in [own-voice.md](../skills/instagram-video-skill/references/own-voice.md).

Any other program that supports the OpenAI speech format can use it too: address `http://localhost:8765/v1`, voice `my_voice`, no key.
```sh
curl http://localhost:8765/v1/audio/speech -H "Content-Type: application/json" -d '{"input":"Hello from my own voice.","response_format":"mp3"}' -o hello.mp3
```

## Your voice stays yours
- Recordings and the voice are kept in `MyVoice` in your home folder, never in this folder. Set `VOICE_HOME` to choose another place.
- Only your own computer can reach the page. Other websites open in your browser are refused.
- **Don't share the MyVoice folder.** Whoever has it can speak as you. To delete everything, delete the folder.
- Use only your own voice, or the voice of a person who has clearly agreed. Tell listeners when a voice is computer-made wherever the law or the platform asks for it.

## If something goes wrong
| | |
|---|---|
| The microphone does not start | Allow it in the browser's address bar, and in your computer's privacy settings |
| Training stops early | Usually not enough memory. Close big programs, or use the quick copy. Details are in `MyVoice/voice/training.log` |
| "Something is already using port 8765" | The trainer is open in another window. Or start it with `VOICE_PORT=8766 python3 start.py` |
| A name sounds wrong | Write it the way it sounds, such as "Her-my-oh-nee" |

## Files
`start.py` setup and start, `app.py` page service, `page.html` the page, `lines.json` the reading lines, `sound.py` sound and word checks, `speaker.py` speaking, `train.py` training.

The voice model is [Qwen3-TTS](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-Base) by Alibaba's Qwen team (Apache 2.0). `train.py` is based on their example. The word checker is Whisper through [faster-whisper](https://github.com/SYSTRAN/faster-whisper) (MIT). This project is not affiliated with them.
