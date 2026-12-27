#!/usr/bin/env python3
"""python3 start.py          sets everything up the first time, then opens the page
python3 start.py --yes    the same, without asking before the download
python3 start.py --check  only says what is ready
Your recordings and voice live in ~/MyVoice (or the folder in VOICE_HOME), never in this folder."""
import os,shutil,subprocess as sp,sys,platform,time,threading,webbrowser,urllib.request as U
from pathlib import Path
HERE=Path(__file__).resolve().parent;HOME=Path(os.environ.get('VOICE_HOME','~/MyVoice')).expanduser().resolve();ENV=HOME/'env';PY=ENV/('Scripts/python.exe' if os.name=='nt' else 'bin/python');PORT=int(os.environ.get('VOICE_PORT','8765'))
MODEL=Path(os.environ['VOICE_MODEL']).expanduser() if os.environ.get('VOICE_MODEL') else HOME/'base-model';CHECK=Path(os.environ['VOICE_CHECKER']).expanduser() if os.environ.get('VOICE_CHECKER') else HOME/'checker'
packs=lambda:PY.exists() and sp.run([str(PY),'-c','import torch,qwen_tts,faster_whisper,fastapi,psutil,av; assert av.__version__[:3]=="18."'],capture_output=True).returncode==0
model=lambda:(MODEL/'config.json').exists() and (MODEL/'model.safetensors').exists() and (MODEL/'speech_tokenizer/model.safetensors').exists()
checker=lambda:(CHECK/'model.bin').exists()
def run(*c):
    r=sp.run([str(x) for x in c])
    if r.returncode:sys.exit('\nThis step did not work. Check your internet connection and run start.py again: it carries on where it stopped.')
def setup():
    HOME.mkdir(parents=True,exist_ok=True);uv=shutil.which('uv')
    if not packs():
        print('\n1 of 3  Python packages...',flush=True)
        if not PY.exists():
            if uv:run(uv,'venv','--python','3.12',ENV)
            elif (3,10)<=sys.version_info[:2]<=(3,13):run(sys.executable,'-m','venv',ENV)
            else:sys.exit(f'You have Python {platform.python_version()}, and this needs 3.10 to 3.13. Install Python 3.12 from python.org (or the free tool "uv"), then run it with that version: python3.12 start.py')
        pip=[uv,'pip','install','--python',PY] if uv else [PY,'-m','pip','install','--disable-pip-version-check']
        extra=['--extra-index-url','https://download.pytorch.org/whl/cu126'] if os.name=='nt' and shutil.which('nvidia-smi') else []
        run(*pip,*extra,'-r',HERE/'requirements.txt');run(*pip,'--no-deps','qwen-tts==0.1.1')
        if not packs():sys.exit('The packages were installed but do not load. Please report this with your computer model and Python version.')
    get="import sys;from huggingface_hub import snapshot_download as d;d(sys.argv[1],local_dir=sys.argv[2])"
    if not model():print('\n2 of 3  Voice model...',flush=True);run(PY,'-c',get,'Qwen/Qwen3-TTS-12Hz-1.7B-Base',MODEL)
    if not checker():print('\n3 of 3  Word checker...',flush=True);run(PY,'-c',get,'Systran/faster-whisper-small.en',CHECK)
if __name__=='__main__':
    if '-h' in sys.argv or '--help' in sys.argv:print(__doc__);sys.exit()
    if HOME==HERE or HERE in HOME.parents:sys.exit('Choose a VOICE_HOME outside this folder, so your voice can never be shared with the code by mistake.')
    S=[('Python packages (about 1.5 GB, more with an NVIDIA card)',packs()),('Voice model Qwen3-TTS 1.7B (about 4.5 GB, free, Apache 2.0)',model()),('Word checker Whisper small (about 0.5 GB, free, MIT)',checker())]
    for n,ok in S:print('READY  ' if ok else 'NEEDED ',n)
    if '--check' in sys.argv:sys.exit(0 if all(o for _,o in S) else 1)
    if not all(o for _,o in S):
        d=HOME
        while not d.exists():d=d.parent
        if shutil.disk_usage(d).free<12e9:sys.exit('Please free up at least 12 GB of disk space first.')
        if '--yes' not in sys.argv and input(f'\nDownload what is needed into {HOME}? This happens once. [y/n] ').strip().lower()[:1]!='y':sys.exit('Nothing was downloaded.')
        setup()
    import socket
    with socket.socket() as k:
        if k.connect_ex(('127.0.0.1',PORT))==0:sys.exit(f'Something is already using port {PORT}, perhaps this trainer in another window. Close it, or choose another one: VOICE_PORT=8766 python3 start.py')
    url=f'http://localhost:{PORT}'
    def show():
        for _ in range(240):
            try:U.urlopen(url+'/health',timeout=2);print(f'\nOpen {url}   (Ctrl+C here closes it)',flush=True);'--no-browser' in sys.argv or webbrowser.open(url);return
            except Exception:time.sleep(.5)
    threading.Thread(target=show,daemon=True).start();env={**os.environ,'VOICE_HOME':str(HOME),'VOICE_MODEL':str(MODEL),'VOICE_CHECKER':str(CHECK),'VOICE_PORT':str(PORT),'HF_HUB_OFFLINE':'1','TOKENIZERS_PARALLELISM':'false','PYTORCH_ENABLE_MPS_FALLBACK':'1'}
    try:sys.exit(sp.run([str(PY),str(HERE/'app.py')],env=env).returncode)
    except KeyboardInterrupt:print('\nClosed.')
