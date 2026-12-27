#!/usr/bin/env python3
"""Checks what is needed and connects Reel Studio to LM Studio. Safe to run again. Your other LM Studio tools and presets are kept."""
import json,os,shutil,subprocess as sp,sys,time
from pathlib import Path
R=Path(__file__).resolve().parent;H=Path.home();LIB=Path(os.environ.get('LIB',H/'lemo-opuscar'));PY=LIB/'.venv/bin/python';LM=H/'.lmstudio';bad=[]
def need(ok,what,fix):
    print(('OK      ' if ok else 'MISSING ')+what)
    if not ok:bad.append(fix)
need(shutil.which('ffmpeg'),'ffmpeg','brew install ffmpeg');need(shutil.which('node'),'Node','install Node 20 or newer from nodejs.org')
need(PY.exists() and (LIB/'core/tts/kokoro-v1.0.onnx').exists(),'video engine and voices in '+str(LIB),f'git clone https://github.com/lemomo-ai/lemo-opuscar {LIB} && sh {LIB}/plugin/skills/lemo-opuscar/scripts/setup.sh deps voice')
if not (R/'kit/cutout').exists() and shutil.which('swiftc'):sp.run(['swiftc','-O',str(R/'kit/cutout.swift'),'-o',str(R/'kit/cutout')])
need((R/'kit/cutout').exists(),'photo background remover','xcode-select --install')
hub=H/'.cache/huggingface/hub';need(all((hub/f'models--Systran--faster-whisper-{m}').exists() for m in('base.en','small.en')),'caption timing models',f"{PY} -c \"from faster_whisper import WhisperModel as W;W('base.en');W('small.en')\"")
need(LM.exists(),'LM Studio','install LM Studio from lmstudio.ai and open it once')
if bad:sys.exit('\nRun these, then run install.py again:\n  '+'\n  '.join(bad))
p=LM/'mcp.json';d=json.loads(p.read_text()) if p.exists() and p.read_text().strip() else {}
new=dict(command=str(PY),args=[str(R/'server.py')],timeout=120000)
if d.get('mcpServers',{}).get('reel-studio')!=new:
    if p.exists():shutil.copy(p,p.with_name(f'mcp.backup-{time.strftime("%Y%m%d-%H%M%S")}.json'))
    d.setdefault('mcpServers',{})['reel-studio']=new;p.write_text(json.dumps(d,indent=2))
print('OK      connected to LM Studio')
if (R/'my-voice.json').exists():
    V=json.loads((R/'my-voice.json').read_text())
    if V.get('service'):print('OK      every reel uses your own voice (service "'+V['service']+'"). Start your voice service before making a reel, unless it starts by itself')
    else:
        gone=[k for k in('python','model','clip') if not V.get(k) or not Path(V[k]).expanduser().exists()]
        print('OK      photo reels use your own voice' if not gone else f'LATER   my-voice.json points to missing files ({", ".join(gone)}): fix them, or delete the file to use a studio voice')
f=lambda k,v:dict(key='llm.prediction.'+k,value=v)
q=LM/'config-presets/Reel Studio.preset.json';q.parent.mkdir(exist_ok=True)
q.write_text(json.dumps(dict(identifier='@local:reel-studio',name='Reel Studio',changed=False,operation=dict(fields=[f('systemPrompt',(R/'SYSTEM_PROMPT.md').read_text()),f('temperature',.6)]),load=dict(fields=[])),indent=2,ensure_ascii=False));print('OK      preset "Reel Studio" added')
sys.path.insert(0,str(R));import server
try:server.search_facts('Jules Verne');print('OK      book catalogue saved for offline search')
except Exception as e:print('LATER   book catalogue will download on first search:',e)
print('\nReady. In LM Studio: choose the Reel Studio preset, switch on reel-studio under tools, and ask for a reel.')
