"""One narrator from the first line to the last, in your own recorded voice. Everything stays on this Mac.
myvoice.py say <project> <seeds> [ids]   makes takes (run with the voice model's Python)
myvoice.py pick <project>                keeps, for every line, the clear take that sounds most like the opening line; prints 'AGAIN ids' for lines with none"""
import json,re,subprocess as sp,sys
from pathlib import Path
import numpy as np,soundfile as sf
P=Path(sys.argv[2]);C=json.load(open(Path(__file__).resolve().parent.parent/'my-voice.json'));J=json.load(open(P/'story.json'));T=P/'takes';T.mkdir(exist_ok=True);x=lambda p:str(Path(p).expanduser())
if sys.argv[1]=='say':
    import mlx.core as mx
    from mlx_audio.tts.utils import load_model
    m=load_model(Path(x(C['model'])));ids=sys.argv[4].split(',') if len(sys.argv)>4 else None
    for l in J['lines']:
        if ids and l['id'] not in ids:continue
        for s in sys.argv[3].split(','):
            mx.random.seed(int(s));a=np.concatenate([np.array(q.audio).ravel() for q in m.generate(text=l.get('speak') or l['say'],lang_code='english',max_tokens=200,ref_audio=x(C['clip']),ref_text=C['clip_words'])]);sf.write(T/f"{l['id']}_{s}.wav",a,24000)
    sys.exit()
import parselmouth as pm
from faster_whisper import WhisperModel
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parent));SR=48000;W=WhisperModel('small.en',compute_type='int8',cpu_threads=3,num_workers=4);n=lambda s:re.sub(r'[^a-z0-9]','',s.lower());L={l['id']:l for l in J['lines']}
def pitch(f):p=pm.Sound(str(f)).to_pitch(pitch_floor=65,pitch_ceiling=450).selected_array['frequency'];return float(np.median(p[p>0])) if (p>0).any() else 0
def hear(f):
    l=L[f.stem.rsplit('_',1)[0]];say=l['say'].split();w=[]
    for q in [q for s in W.transcribe(str(f),word_timestamps=True,initial_prompt=l['say'])[0] for q in s.words]:   # '-trick' belongs to 'hat'
        t=q.word.strip()
        if w and (t.startswith('-') or (len(w)<=len(say) and n(w[-1][2]+t)==n(say[len(w)-1]))):w[-1]=[w[-1][0],q.end,w[-1][2]+t,min(w[-1][3],q.probability)]
        else:w.append([q.start,q.end,t,q.probability])
    good=len(w)==len(say);same=sum(n(a[2])==n(b) for a,b in zip(w,say))/len(say) if good else 0;p=pitch(f);pace=len(say)/max(.3,w[-1][1]-w[0][0]) if w else 0;return dict(f=f,id=l['id'],ok=good and same>=.8,same=same,w=w,p=p,pace=pace,conf=min((q[3] for q in w),default=0))
with ThreadPoolExecutor(4) as e:R=list(e.map(hear,sorted(T.glob('*.wav'))))
g=pitch(x(C['clip']));far=lambda r,p,v:1.5*abs(12*np.log2(max(1,r['p'])/p))+5*abs(np.log2(max(.1,r['pace'])/v))+4*(1-r['same'])+(1-r['conf'])
S={};A=[r for r in R if r['ok']];v=min(3.8,max(3.2,float(np.median([r['pace'] for r in A])))) if A else 3.5
for i,l in enumerate(J['lines']):
    c=[r for r in A if r['id']==l['id'] and abs(12*np.log2(max(1,r['p'])/(S['_'][0] if '_' in S else g)))<4.5]
    if not c:continue
    b=min(c,key=lambda r:far(r,*(S['_'] if '_' in S else (g,v))));S[l['id']]=b
    if '_' not in S:S['_']=(b['p'],v)
no=[k for k in L if k not in S]
if no:print('AGAIN',','.join(no));sys.exit()
(P/'vo').mkdir(exist_ok=True);t=.1;out=[]
for l in J['lines']:
    r=S[l['id']];k=max(.84,min(1,4.1/r['pace']));o=P/'vo'/f"{l['id']}_d.wav";sp.run(['ffmpeg','-v','error','-y','-i',str(r['f']),'-ac','1','-af',f'highpass=f=75,loudnorm=I=-18:TP=-2,atempo={k:.3f},aresample={SR}',str(o)],check=True);y=sf.read(o)[0]
    q0=np.where(np.abs(y)>.02)[0];a=max(0,q0[0]-int(.03*SR));y=y[a:min(len(y),q0[-1]+int(.10*SR))].copy();f=int(.008*SR);y[:f]*=np.linspace(0,1,f);y[-f:]*=np.linspace(1,0,f);sf.write(o,y,SR);d=len(y)/SR
    out.append({**l,'at':round(t,3),'end':round(t+d,3),'words':[(s,round(t+max(0,q[0]/k-a/SR),2),round(t+min(d,q[1]/k-a/SR),2)) for s,q in zip(l['say'].split(),r['w'])]});print(l['id'],r['f'].stem,f"{r['p']:.0f} Hz {r['pace']*k:.1f} words/s");t+=d+l.get('gap',.15)
json.dump(out,open(P/'vo/words.json','w'),indent=1,ensure_ascii=False)
q=[S[k]['p'] for k in L];print(f'ONE VOICE: {min(q):.0f}-{max(q):.0f} Hz, {12*np.log2(max(q)/min(q)):.1f} semitones apart')
