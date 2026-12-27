"""Speaks any text in the trained voice or in a quick copy, checks every piece and records it again when something is wrong."""
import gc,json,os,re,threading,numpy as np
from pathlib import Path
import sound
SR=sound.SR;TRIES=5;_m=None;_kind=None;LOCK=threading.RLock()
def device():
    import torch
    return 'cuda:0' if torch.cuda.is_available() else 'mps' if torch.backends.mps.is_available() else 'cpu'
def free():
    global _m,_kind
    with LOCK:
        _m=_kind=None;gc.collect();import torch
        if torch.cuda.is_available():torch.cuda.empty_cache()
        elif torch.backends.mps.is_available():torch.mps.empty_cache()
def load(home,kind):
    global _m,_kind
    if _kind==kind:return
    free();import torch
    from qwen_tts import Qwen3TTSModel
    d=device();_m=Qwen3TTSModel.from_pretrained(str(home/'trained' if kind=='trained' else os.environ['VOICE_MODEL']),torch_dtype=torch.float32 if d=='cpu' else torch.bfloat16,attn_implementation='sdpa',device_map=d);_kind=kind
def sample(home):
    """the quick copy listens to about 20 seconds of good lines"""
    L=json.load(open(home/'lines.json'));L=[l for l in L if not l.get('held')] or L;L=sorted(L,key=lambda l:abs(l['seconds']-7))[:4];A=[];T=[];d=0
    for l in L:
        if d>20:break
        A+=[sound.sf.read(home/'lines'/l['file'],dtype='float32')[0],np.zeros(3600,np.float32)];T.append(l['text']);d+=l['seconds']
    return np.concatenate(A),' '.join(T)
def pieces(text,most=230):
    out=[]
    for par in [' '.join(p.split()) for p in text.split('\n') if p.strip()]:
        M=[]
        for s in [q for q in re.split(r'(?:(?<=[.!?…])|(?<=[.!?…]["\')]))\s+(?=["(]*[A-Z0-9])',par) if q]:
            if M and re.search(r'\b(Mr|Mrs|Ms|Dr|St|Prof|vs|No|[A-Z])\.$',M[-1]):M[-1]+=' '+s
            else:M.append(s)
        P=[]
        for s in M:
            while len(s)>most:
                k=max(s.rfind(c,60,most) for c in(', ','; ',': ',' - ',' — '));k=k+1 if k>0 else s.rfind(' ',0,most);k=k if k>0 else most;P.append([s[:k].strip(),.12]);s=s[k:].strip()
            if s:P.append([s,.32])
        G=[]
        for s,g in P:
            if G and G[-1][1]>.2 and len(G[-1][0])+len(s)<most:G[-1]=[G[-1][0]+' '+s,g]
            else:G.append([s,g])
        out+=G[:-1]+[[G[-1][0],.6]]
    return out
def take(home,kind,text,seed,ref):
    import torch
    torch.manual_seed(seed);n=len(re.findall(r'\w+',text))+2*len(re.findall(r'\d',text));cap=int(12.5*(n*.75+2.5));kw=dict(text=text,language='auto',max_new_tokens=cap)
    w,sr=_m.generate_custom_voice(speaker='my_voice',**kw) if kind=='trained' else _m.generate_voice_clone(voice_clone_prompt=ref,**kw);return np.asarray(w[0],np.float32)
def tidy(a):
    a=sound.trim(a,(.04,.1));r=np.sqrt((a[np.abs(a)>.02]**2).mean()) if (np.abs(a)>.02).any() else .09;return a*min(.09/r,.97/np.abs(a).max())
def speak(home,kind,text,speed=1.,seed=1,tell=lambda d,n:None):
    """-> (sound, [pieces it is still unsure about], number of retakes)"""
    for a,b in(('’',"'"),('‘',"'"),('“','"'),('”','"')):text=text.replace(a,b)
    if not re.search(r'\w',text):raise ValueError('There are no words to say.')
    with LOCK:
        load(home,kind);ref=None
        if kind!='trained':a,t=sample(home);ref=_m.create_voice_clone_prompt(ref_audio=(a,SR),ref_text=t)
        P=pieces(text);out=[];doubt=[];again=0
        for i,(s,gap) in enumerate(P):
            tell(i,len(P));best=None
            for k in range(TRIES):
                a=take(home,kind,s,seed+k*101+i,ref);b,why=sound.wrong(s,a)
                if best is None or b<best[0]:best=(b,why,a)
                if b<=.3:break
                again+=1
            if best[0]>.3:doubt.append(dict(piece=i+1,text=s[:80],why=best[1][:160]))
            out.append(tidy(best[2]));out.append(np.zeros(int(gap*SR) if i<len(P)-1 else 0,np.float32))
    a=np.concatenate(out).astype(np.float32)
    if abs(speed-1)>.01:import librosa;a=librosa.effects.time_stretch(a,rate=min(1.6,max(.7,speed)))
    return a,doubt,again
