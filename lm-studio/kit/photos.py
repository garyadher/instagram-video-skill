"""Real photos of public figures and places from Wikimedia Commons and Flickr, with their licences, cut out and styled for a reel.
find(name) lists them; prepare(ids) downloads a few slowly, removes the background and saves the credit. Only free licences are offered."""
import html,json,re,shutil,subprocess as sp,tempfile,time,unicodedata,urllib.parse
from pathlib import Path
KIT=Path(__file__).resolve().parent;LIB=KIT.parent/'library/photos';API='https://commons.wikimedia.org/w/api.php?';WIDTHS=(960,1280,1920)
FREE=re.compile(r'^(public domain|pd\b|cc0|cc[ -]by([ -]sa)?[ -]\d)',re.I);last=[0.]
class PhotoError(Exception):pass
def get(url,tries=4):
    """one request at a time with a pause between them, and a longer wait when the site says it is busy"""
    for i in range(tries):
        time.sleep(max(0,1.2-(time.time()-last[0])));r=sp.run(['/usr/bin/curl','-sL','--proto','=https','--proto-redir','=https','-m','40','-A','photo-search/1.0','-w','\n%{http_code}','--',url],capture_output=True);last[0]=time.time()
        body,_,code=r.stdout.rpartition(b'\n')
        if code==b'200':return body
        if code not in(b'429',b'503'):break
        time.sleep(4*2**i)
    raise PhotoError('Wikimedia Commons did not answer (busy, or no internet). Wait a minute and try again, or use photos already saved.')
def api(**k):return json.loads(get(API+urllib.parse.urlencode(dict(action='query',format='json',**k))))
index=lambda:json.loads((LIB/'index.json').read_text()) if (LIB/'index.json').exists() else {}
def keep(I):LIB.mkdir(parents=True,exist_ok=True);p=LIB/'index.tmp';p.write_text(json.dumps(I,indent=1,ensure_ascii=False));p.replace(LIB/'index.json')
plain=lambda s:''.join(c for c in unicodedata.normalize('NFD',s.lower()) if not unicodedata.combining(c))   # Éric = Eric
text=lambda s:re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>',' ',s or ''))).strip()
def find(name,word=''):
    """photos filed under the person or place itself (categories), which is far more reliable than a plain search"""
    cats=[c['title'] for c in api(list='search',srsearch='intitle:"'+name.replace('"','')+'"',srnamespace=14,srlimit=20)['query']['search'] if plain(name) in plain(c['title'])]
    w=word.lower().split();cats.sort(key=lambda c:(-sum(z in c.lower() for z in w),len(c)));I=index();seen=[];n=len(I)
    old={v['file']:k for k,v in I.items()}
    for c in cats[:6]:
        for p in api(generator='categorymembers',gcmtitle=c,gcmtype='file',gcmlimit=50,prop='imageinfo',iiprop='url|size|mime|extmetadata',iiurlwidth=1280,iiextmetadatafilter='LicenseShortName|Artist|DateTimeOriginal|ImageDescription').get('query',{}).get('pages',{}).values():
            q=(p.get('imageinfo') or [{}])[0];m={k:text(v.get('value')) for k,v in q.get('extmetadata',{}).items()};f=p['title'][5:];lic=m.get('LicenseShortName','')
            if q.get('mime') not in('image/jpeg','image/png') or not FREE.match(lic) or min(q['width'],q['height'])<450 or f in [s['file'] for s in seen]:continue
            if f not in old:n+=1;old[f]=f'p{n}'
            I[old[f]]={**I.get(old[f],{}),**dict(file=f,subject=name,category=c[9:],by=re.sub(r'^(.+?) \1$',r'\1',re.sub(r'\s*\(talk\).*','',m.get('Artist','')))[:80],lic=lic,date=m.get('DateTimeOriginal','')[:40],about=m.get('ImageDescription','')[:160],w=q['width'],h=q['height'],url=q['url'],thumb=q.get('thumburl') or q['url'],page=q.get('descriptionurl',''))};seen.append(I[old[f]])
    seen+=flickr(name,word,I,seen)
    keep(I);back={v['file']:k for k,v in I.items()};seen.sort(key=lambda s:-sum(z in (s['file']+s['about']+s['category']+s['date']).lower() for z in w))
    return [(back[s['file']],s) for s in seen]
NC=lambda:bool(json.loads((KIT.parent/'rules.json').read_text()).get('photos_noncommercial')) if (KIT.parent/'rules.json').exists() else False
def flickr(name,word,I,seen):
    """photos that Flickr photographers share under open licences, found through Openverse. This is where the match photos are.
    "photos_noncommercial": true in rules.json also offers the NC licences, which are only for channels that earn no money"""
    have={v['file']:k for k,v in I.items()};out=[];last_=plain(name).split()[-1]
    for q in dict.fromkeys([name,f'{name} {word}'.strip()]):
        for pg in(1,2,3):
            try:R=json.loads(get('https://api.openverse.org/v1/images/?'+urllib.parse.urlencode(dict(q=q,page=pg,page_size=20,license_type='modification')))).get('results',[])
            except(PhotoError,ValueError):return out   # this second source is a bonus: carry on without it
            for r in R:
                f=f"{(r.get('title') or 'photo')[:90]} [flickr {r['foreign_landing_url'].rstrip('/').split('/')[-1]}]";w,h=r.get('width') or 0,r.get('height') or 0;L=r['license']
                if r.get('source')!='flickr' or min(w,h)<450 or max(w,h)<900 or 'nd' in L or ('nc' in L and not NC()):continue
                if last_ not in plain(' '.join([r.get('title') or '']+[t['name'] for t in r.get('tags') or []])) or f in [s['file'] for s in seen+out]:continue
                if f not in have:have[f]=f'p{len(I)+1}'
                I[have[f]]={**I.get(have[f],{}),**dict(file=f,subject=name,category='Flickr',by=(r.get('creator') or '')[:80],lic={'pdm':'Public domain','cc0':'CC0'}.get(L,f"CC {L.upper()} {r['license_version']}"),date='',about='',w=w,h=h,url=r['url'],thumb=r['thumbnail'],page=r['foreign_landing_url'])};out.append(I[have[f]])
            if len(R)<20:break
    return out
def look(i):
    """a 64-point fingerprint: nearly equal numbers mean nearly the same picture"""
    import numpy as np;from PIL import Image
    a=np.asarray(Image.open(LIB/f'{i}.jpg').convert('L').resize((9,8),Image.LANCZOS)).astype(int);return (a[:,1:]>a[:,:-1]).ravel()
def twins(ids):
    F={i:look(i) for i in dict.fromkeys(ids) if (LIB/f'{i}.jpg').exists()};K=list(F);return [(a,b) for n,a in enumerate(K) for b in K[n+1:] if (F[a]!=F[b]).sum()<=9]
def prepare(ids,accent='#d8121f'):
    I=index();R=[];todo=[]
    for i in ids:
        if i not in I:R.append((i,False,'no such photo id: copy it from find_photos'));continue
        if (LIB/f'{i}.jpg').exists():continue
        s=I[i];u=s['url'] if s['w']<=1400 else re.sub(r'/\d+px-',f"/{max(w for w in WIDTHS if w<s['w'])}px-",s['thumb'])
        try:b=get(u)
        except PhotoError as e:R.append((i,False,str(e)));continue
        from PIL import Image;import io
        Image.open(io.BytesIO(b)).convert('RGB').save(LIB/f'{i}.jpg',quality=95)
    ids=[i for i in ids if (LIB/f'{i}.jpg').exists()]
    if not (KIT/'cutout').exists():raise PhotoError('The background remover is missing. Run install.py once.')
    with tempfile.TemporaryDirectory() as t:
        a,b=Path(t)/'in',Path(t)/'out';a.mkdir();b.mkdir();[shutil.copy(LIB/f'{i}.jpg',a) for i in ids];N=dict(re.findall(r'^people (\S+) (\d+)$',sp.run([str(KIT/'cutout'),str(a),str(b)],check=True,capture_output=True,text=True).stdout,re.M))
        for i in ids:
            k,w=style(b/f'{i}.png',LIB/f"{i}_{accent.strip('#').lower()}.png",accent) if (b/f'{i}.png').exists() else (False,'no person found: use it only in the place scene')
            R.append((i,k,w+(f', BUT IT MAY SHOW {N[i]} PEOPLE: choose another photo, or ask the user to look' if k and int(N.get(i,1))>1 else '')))
    return R
def style(src,out,accent):
    """black and white paper sticker: only the accent colour (a shirt, a flag, a dress) stays in colour"""
    import colorsys,numpy as np;from PIL import Image,ImageFilter;from scipy import ndimage as nd
    m=np.asarray(Image.open(src).convert('RGBA')).astype(float);al=m[...,3]/255;l,n=nd.label(al>.8)
    if not n:return False,'no person found: use it only in the place scene'
    big=1+int(np.argmax(nd.sum(al>.8,l,range(1,n+1))));area=(l==big).mean()
    if area<.03:return False,'the person is too small in it: use it only in the place scene'
    al=al*nd.gaussian_filter(nd.binary_dilation(l==big,iterations=4).astype(float),1.2);c=m[...,:3]/255
    H,S,_=colorsys.rgb_to_hsv(*[int(accent.strip('#')[k:k+2],16)/255 for k in(0,2,4)]);mx,mn=c.max(-1),c.min(-1);d=mx-mn+1e-6;r,g,b=np.moveaxis(c,-1,0)
    hue=np.where(mx==r,((g-b)/d)%6,np.where(mx==g,(b-r)/d+2,(r-g)/d+4))/6;near=1-np.clip((np.abs((hue-H+.5)%1-.5)-.035)/.03,0,1);sat=d/(mx+.02)
    # red and orange need strong colour, or skin would stay coloured too
    lo=.50 if H<.12 or H>.93 else .30;tint=nd.gaussian_filter(near*np.clip((sat-lo)/.14,0,1)*(mx>.18),1.2)[...,None] if S>.25 else np.zeros(al.shape+(1,))
    y=c@[.299,.587,.114];p,q=np.percentile(y[al>.9],[1,99]);y=np.clip((y-p)/max(.05,q-p),0,1);y=y*y*(3-2*y)*.55+y*.45
    im=Image.fromarray((np.dstack([y[...,None]*(1-tint)+c*tint,al])*255).round().clip(0,255).astype('uint8'),'RGBA');im=im.crop(Image.fromarray(((al>.3)*255).astype('uint8')).getbbox());h0=im.height
    if h0<1500:z=min(2,1500/h0);im=im.resize((int(im.width*z),int(im.height*z)),Image.LANCZOS).filter(ImageFilter.UnsharpMask(2.4,70,2))
    if im.height>1900:im=im.resize((int(im.width*1900/im.height),1900),Image.LANCZOS)
    a=np.pad(np.asarray(im).astype(float)/255,((26,0),(26,26),(0,0)));e=nd.gaussian_filter((nd.distance_transform_edt(a[...,3]<.5)<12).astype(float),1.4);A=a[...,3:]
    Image.fromarray((np.dstack([a[...,:3]*A+np.array([.965,.945,.91])*(1-A),np.maximum(e,a[...,3])])*255).round().astype('uint8'),'RGBA').save(out)
    w='' if h0>=600 else ' (small: soft in close-ups)';return True,'ready'+w+(', wide shape' if im.width>im.height else '')
def credits(ids):
    """the caption line the licences ask for"""
    I=index();G={}
    for i in dict.fromkeys(ids):s=I[i];G.setdefault(s['lic'],[]).append(s['by'] or 'unknown')
    return 'Photos via '+' and '.join([w for w,z in(('Wikimedia Commons',any(I[i].get('category')!='Flickr' for i in ids)),('Flickr',any(I[i].get('category')=='Flickr' for i in ids))) if z])+', edited (backgrounds removed, part black and white): '+'; '.join(', '.join(dict.fromkeys(v))+f' ({k})' for k,v in G.items())+'.'
def sheet(ids,accent,out):
    from PIL import Image,ImageDraw;c=Image.new('RGB',(300*min(6,len(ids)),340*((len(ids)+5)//6)),'#777');d=ImageDraw.Draw(c)
    for n,i in enumerate(ids):
        p=LIB/f"{i}_{accent.strip('#').lower()}.png";m=Image.open(p if p.exists() else LIB/f'{i}.jpg').convert('RGBA');m.thumbnail((290,300));X,Y=300*(n%6),340*(n//6);c.paste(m,(X+5,Y+30),m);d.text((X+8,Y+8),i,fill='#fff')
    c.save(out,quality=88)
