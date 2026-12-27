"""The page and the local voice service. Only this computer can reach it."""
import datetime,json,os,re,shutil,signal,subprocess as sp,sys,threading,time,uuid
from pathlib import Path
import psutil,uvicorn
from fastapi import FastAPI,HTTPException,Request,Response
from fastapi.concurrency import run_in_threadpool as bg
from fastapi.responses import FileResponse,HTMLResponse,JSONResponse
from pydantic import BaseModel
from starlette.middleware.trustedhost import TrustedHostMiddleware
import sound,speaker
HERE=Path(__file__).resolve().parent;HOME=Path(os.environ['VOICE_HOME'])/'voice';PORT=int(os.environ.get('VOICE_PORT','8765'));READ=json.load(open(HERE/'lines.json',encoding='utf8'));LK=threading.RLock();JOB=[None];TALK=dict(busy=0,done=0,of=0)
(HOME/'lines').mkdir(parents=True,exist_ok=True)
try:os.chmod(HOME,0o700)
except OSError:pass
app=FastAPI(title='Voice trainer',docs_url=None,redoc_url=None,openapi_url=None);app.add_middleware(TrustedHostMiddleware,allowed_hosts=['localhost','127.0.0.1'])
@app.middleware('http')
async def own_page_only(q:Request,go):   # other websites open in the browser must not use this service
    o=q.headers.get('origin')
    return JSONResponse(dict(detail='Not allowed'),403) if o and not re.fullmatch(r'http://(localhost|127\.0\.0\.1)(:\d+)?',o) else await go(q)
def get(n,d):
    try:return json.load(open(HOME/n,encoding='utf8'))
    except (OSError,ValueError):return d
def put(n,v):t=HOME/(n+'.tmp');t.write_text(json.dumps(v,indent=1,ensure_ascii=False),encoding='utf8');os.replace(t,HOME/n)
lines=lambda:get('lines.json',[])
def mine():
    if not get('settings.json',{}).get('own_voice'):raise HTTPException(403,'First confirm that this is your own voice.')
def training():
    p=JOB[0];t=get('training.json',{})
    if p and p.poll() is None:return t if t.get('pid')==p.pid else dict(state='loading',done=0)
    if t.get('state') in('loading','listening','training','saving'):   # it stopped without a message, or belongs to an earlier window
        if psutil.pid_exists(t.get('pid',-1)) and not p:return t
        t=dict(state='failed',why='The training stopped early. This usually means there was not enough memory.')
    return t
def machine():
    import torch
    if torch.cuda.is_available():g=torch.cuda.get_device_properties(0);return dict(name=g.name,memory=round(g.total_memory/2**30),kind='NVIDIA',need=40)
    n=round(psutil.virtual_memory().total/2**30);return dict(name='Apple silicon' if torch.backends.mps.is_available() else 'Processor only',memory=n,kind='Mac' if torch.backends.mps.is_available() else 'CPU',need=64)
MACHINE=machine();CAN=MACHINE['kind']!='CPU' and MACHINE['memory']>=MACHINE['need'] or bool(os.environ.get('VOICE_FORCE'))
def kind():s=get('settings.json',{}).get('use');return 'trained' if s!='copy' and (HOME/'trained/model.safetensors').exists() else 'copy'
def add(a,text,source,line=None):
    with LK:
        L=[l for l in lines() if line is None or l.get('line')!=line];gone=[l for l in lines() if line is not None and l.get('line')==line];f=uuid.uuid4().hex[:10]+'.wav';sound.write(HOME/'lines'/f,sound.even(a));L.append(dict(id=f[:-4],file=f,text=text,seconds=round(len(a)/sound.SR,2),source=source,line=line));put('lines.json',L)
        for l in gone:(HOME/'lines'/l['file']).unlink(missing_ok=True)
        return L[-1]
@app.get('/',response_class=HTMLResponse)
def page():return HTMLResponse((HERE/'page.html').read_text(encoding='utf8'),headers={'Content-Security-Policy':"default-src 'self'; script-src 'self' 'unsafe-inline' blob:; worker-src blob:; style-src 'self' 'unsafe-inline'; media-src 'self' blob:; frame-ancestors 'none'"})
@app.get('/health')
def health():return dict(ok=True)
@app.get('/api/state')
def state():
    L=lines();return dict(own_voice=bool(get('settings.json',{}).get('own_voice')),read=READ,lines=L,minutes=round(sum(l['seconds'] for l in L)/60,1),training=training(),machine=MACHINE,can_train=CAN,trained=(HOME/'trained/model.safetensors').exists(),use=kind(),compare=get('compare.json',[]),talk=TALK,folder=str(HOME))
class Yes(BaseModel):yes:bool
@app.post('/api/own-voice')
def own(q:Yes):put('settings.json',{**get('settings.json',{}),'own_voice':q.yes,'confirmed':datetime.date.today().isoformat()});return dict(ok=True)
async def body(q,most):
    n=0;B=[]
    async for c in q.stream():
        n+=len(c);B.append(c)
        if n>most:raise HTTPException(413,'That file is too big. Split it into parts under 1 GB.')
    return b''.join(B)
def decode(b):
    try:a=sound.read(b)
    except Exception:raise HTTPException(400,'This is not a sound file I can read.')
    if len(a)<sound.SR//4:raise HTTPException(400,'There is almost no sound in it.')
    return a
@app.post('/api/line/{n}')
async def line(n:int,q:Request,keep:int=0):
    b=await body(q,60*2**20);mine();busy()
    if not 0<=n<len(READ):raise HTTPException(404,'No such line')
    a=decode(b);ok,why=await bg(sound.judge,a,READ[n]['text'])
    if ok or keep:await bg(add,sound.trim(a),READ[n]['text'],'read',n)
    return dict(ok=ok,saved=bool(ok or keep),advice=why)
@app.post('/api/file')
async def file(q:Request,name:str='recording'):
    b=await body(q,2**30);mine();busy();a=decode(b);R=await bg(sound.cut,a)
    if not R:raise HTTPException(400,'I could not hear any words in this file.')
    n=len({l['source'] for l in lines()})
    for x,t,sure in R:l=add(x,t,f'{Path(name).name[:60]} #{n}');None if sure else edit(l['id'],Edit(text=t,look=True))
    return dict(added=len(R),unsure=sum(not s for *_,s in R),seconds=round(sum(len(x) for x,*_ in R)/sound.SR))
class Edit(BaseModel):text:str;look:bool=False
def busy():
    if training().get('state') in('loading','listening','training','saving'):raise HTTPException(409,'Please wait until the training has finished.')
def one(i):
    l=next((l for l in lines() if l['id']==i),None)
    if not l:raise HTTPException(404,'No such line')
    return l
@app.post('/api/text/{i}')
def edit(i:str,q:Edit):
    busy();one(i)
    if not q.text.strip():raise HTTPException(400,'The words cannot be empty.')
    with LK:put('lines.json',[{**{k:v for k,v in l.items() if k!='look'},'text':' '.join(q.text.split())[:600],**({'look':True} if q.look else {})} if l['id']==i else l for l in lines()])
    return dict(ok=True)
@app.delete('/api/line/{i}')
def drop(i:str):
    busy();l=one(i)
    with LK:put('lines.json',[x for x in lines() if x['id']!=i])
    (HOME/'lines'/l['file']).unlink(missing_ok=True);return dict(ok=True)
@app.get('/api/sound/{i}')
def play(i:str):
    if re.fullmatch(r'cmp-\d-(copy|trained)',i):f=HOME/'compare'/(i+'.wav')
    else:f=HOME/'lines'/one(i)['file']
    if not f.exists():raise HTTPException(404,'No such sound')
    return FileResponse(f,media_type='audio/wav',headers={'Cache-Control':'no-store'})
@app.post('/api/train')
def train():
    mine();busy();L=lines()
    if not CAN:raise HTTPException(400,f"Training needs about {MACHINE['need']} GB of memory. Use the quick copy on this computer.")
    if TALK['busy']:raise HTTPException(409,'Please wait until it has finished speaking.')
    if len(L)<20 or sum(l['seconds'] for l in L)<120:raise HTTPException(400,'Training needs at least 20 lines and 2 minutes. 10 minutes or more is much better.')
    long=[l for l in L if 3<=l['seconds']<=12] or L;held={l['id'] for l in long[4::max(6,len(long)//8)][:8]}
    with LK:put('lines.json',[{**{k:v for k,v in l.items() if k!='held'},**({'held':True} if l['id'] in held else {})} for l in L])
    (HOME/'compare.json').unlink(missing_ok=True);speaker.free();JOB[0]=sp.Popen([sys.executable,str(HERE/'train.py'),str(HOME)],stdout=open(HOME/'training.log','w'),stderr=sp.STDOUT);return dict(ok=True)
@app.post('/api/stop')
def stop():
    if JOB[0] and JOB[0].poll() is None:JOB[0].terminate();JOB[0].wait(20);put('training.json',dict(state='stopped'))
    return dict(ok=True)
@app.post('/api/compare')
async def compare():
    mine();busy();H=[l for l in lines() if l.get('held')][:3]
    if not H or not (HOME/'trained/model.safetensors').exists():raise HTTPException(400,'Train the voice first.')
    (HOME/'compare').mkdir(exist_ok=True)
    for k in('copy','trained'):
        for n,l in enumerate(H):a,*_=await say(k,l['text']);sound.write(HOME/'compare'/f'cmp-{n}-{k}.wav',a)
    put('compare.json',[dict(real=l['id'],text=l['text']) for l in H]);return dict(ok=True)
class Use(BaseModel):use:str
@app.post('/api/use')
def use(q:Use):
    if q.use not in('copy','trained'):raise HTTPException(400,'copy or trained')
    put('settings.json',{**get('settings.json',{}),'use':q.use});return dict(ok=True)
async def say(k,text,speed=1.,seed=1):
    TALK['busy']+=1
    try:return await bg(speaker.speak,HOME,k,text,speed,seed,lambda d,n:TALK.update(done=d,of=n))
    except ValueError as e:raise HTTPException(400,str(e))
    finally:TALK['busy']-=1
class Say(BaseModel):   # the OpenAI speech format, so other programs can use it
    input:str;model:str='my-voice';voice:str|dict='my_voice';response_format:str='mp3';speed:float=1.;seed:int=1
TYPE=dict(wav='audio/wav',mp3='audio/mpeg',flac='audio/flac',opus='audio/ogg',pcm='application/octet-stream')
@app.get('/v1/models')
def models():return dict(object='list',data=[dict(id='my-voice',object='model',owned_by='me')])
@app.post('/v1/audio/speech')
async def speech(q:Say):
    mine();busy()
    if q.response_format not in TYPE:raise HTTPException(400,'response_format must be one of '+', '.join(TYPE))
    if len(q.input)>60000:raise HTTPException(400,'Too long: 60,000 letters or fewer at a time.')
    if not lines():raise HTTPException(400,'Record at least one line first.')
    a,doubt,again=await say(kind(),q.input,q.speed,q.seed);return Response(await bg(sound.encode,a,q.response_format),media_type=TYPE[q.response_format],headers={'X-Retakes':str(again),'X-Check':json.dumps(doubt)[:3000]})
if __name__=='__main__':
    threading.Thread(target=sound.ears,daemon=True).start()
    try:uvicorn.run(app,host='127.0.0.1',port=PORT,log_level='warning')
    finally:
        if JOB[0] and JOB[0].poll() is None:JOB[0].terminate()
