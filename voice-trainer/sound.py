"""Sound files, the word checker, and cutting long recordings into lines."""
import difflib,io,json,os,re,threading,numpy as np,soundfile as sf
from pathlib import Path
SR=24000;_w=_n=None;_l=threading.Lock()
def ears():
    global _w,_n
    with _l:
        if _w is None:
            from faster_whisper import WhisperModel
            from transformers.models.whisper.english_normalizer import EnglishTextNormalizer
            _n=EnglishTextNormalizer({});_w=WhisperModel(os.environ['VOICE_CHECKER'],device='cpu',compute_type='int8',cpu_threads=min(8,os.cpu_count() or 4))
    return _w
def read(data):
    """bytes of any common sound file -> mono sound at 24000 Hz"""
    from faster_whisper.audio import decode_audio
    return decode_audio(io.BytesIO(data),sampling_rate=SR)
def heard(a):
    x=np.interp(np.arange(0,len(a),1.5),np.arange(len(a)),a).astype(np.float32);s,_=ears().transcribe(x,beam_size=3,word_timestamps=True,condition_on_previous_text=False);return [w for g in s for w in g.words]
def levels(a):n=240;return 20*np.log10(np.sqrt((a[:len(a)//n*n].reshape(-1,n)**2).mean(1))+1e-6)
def wrong(text,a,W=None):
    """(badness, reason). 0 = every word right and nothing extra at the end"""
    n=len(re.findall(r'\w+',text));d=len(a)/SR
    if d<.15*n or np.abs(a).max()<.02:return 9,'too short or silent'
    W=heard(a) if W is None else W;A=_n(text).split();B=_n(' '.join(w.word for w in W)).split()
    if not B:return (9,'no words were understood') if n>2 else (.05,'')
    bad=0;why=[]
    for o,i,j,k,l in difflib.SequenceMatcher(None,A,B,False).get_opcodes():
        if o=='equal':continue
        x,y=''.join(A[i:j]),''.join(B[k:l]);sim=difflib.SequenceMatcher(None,x,y).ratio() if x and y else 0
        c=0 if x==y else .1 if x and re.search(r'\d',x+y) else max(j-i,l-k)*(1-sim)*(.35 if x and any(q[:1].isupper() for q in text.split() if x[:4] in q.lower()) else 1);bad+=c
        if c>.15:why.append(f'"{" ".join(A[i:j])}" sounded like "{" ".join(B[k:l])}"' if x and y else f'"{" ".join(A[i:j])}" is missing' if x else f'extra words: "{" ".join(B[k:l])}"')
        if i>=len(A) and l-k>1:bad+=5
    k=np.where(np.abs(a)>.02)[0]
    if k[-1]/SR-W[-1].end>1.2:bad+=5;why.append('extra sounds at the end')
    return bad,'; '.join(why)
def even(a,to=-20):
    """same loudness for every line; soft limit instead of hard clipping"""
    e=levels(a);a=a*10**((to-np.percentile(e,90))/20);return np.where(np.abs(a)>.8,np.sign(a)*(.8+.18*np.tanh((np.abs(a)-.8)/.18)),a).astype(np.float32)
def trim(a,pad=(.1,.18)):
    e=levels(a);k=np.where(e>np.percentile(e,95)-32)[0]
    if not len(k):return a
    a=a[max(0,k[0]*240-int(pad[0]*SR)):(k[-1]+1)*240+int(pad[1]*SR)].copy();h=240;a[:h]*=np.linspace(0,1,h);a[-h:]*=np.linspace(1,0,h);return a
def judge(a,text):
    """-> (ok, advice) for one line somebody has just read"""
    if len(a)<SR*.6:return False,'That was too short. Try again.'
    e=levels(a);voice=np.percentile(e,95);room=np.percentile(e,5)
    if voice<-45:return False,'Almost nothing was recorded. Is the right microphone chosen?'
    if (np.abs(a)>.995).sum()>30:return False,'Too loud: the sound is distorted. Move back a little or lower the microphone volume.'
    b,why=wrong(text,a)
    if b>.6:return False,'Check the words: '+why
    if voice-room<22:return True,'Good, but there is background noise. A quieter room gives a better voice.'
    if voice<-36:return True,'Good, but quiet. Come a little closer to the microphone.'
    return True,'Good.'
def cut(a):
    """a long recording -> [(sound, words)] : lines of about 3 to 12 seconds, cut at real silences"""
    W=heard(a);e=levels(a);q=e<np.percentile(e,95)-30;R=[];i=0
    while i<len(q):
        if q[i]:
            j=i
            while j<len(q) and q[j]:j+=1
            if j-i>=16:R.append((i*.01,j*.01))
            i=j
        else:i+=1
    out=[];s=0;st=0.
    for i,w in enumerate(W):
        last=i==len(W)-1;d=w.end-W[s].start;g=None
        if not last:
            c=[r for r in R if r[1]>w.end-.35 and r[0]<W[i+1].start+.45];g=max(c,key=lambda r:r[1]-r[0]) if c else None
        end=w.word.strip()[-1:] in '.?!'
        if last or (g and ((end and d>=3) or d>=9)):
            t=' '.join(x.word.strip() for x in W[s:i+1]);x=a[int(max(0,st)*SR):int((g[0]+.15 if g else len(a)/SR)*SR)];sure=min(x_.probability for x_ in W[s:i+1])
            if 1.5<len(x)/SR<16:out.append((trim(x),t,sure>.25))
            s=i+1;st=(g[1]-.12) if g else 0
    return out
def write(path,a):sf.write(str(path),a,SR,subtype='PCM_16')
def encode(a,f):
    b=io.BytesIO()
    if f=='pcm':return (np.clip(a,-1,1)*32767).astype('<i2').tobytes()
    if f=='opus':sf.write(b,a,SR,format='OGG',subtype='OPUS')
    else:sf.write(b,a,SR,format=f.upper(),**({} if f=='mp3' else {'subtype':'PCM_16'}))
    return b.getvalue()
