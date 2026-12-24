import sys,os,re,uuid,hashlib,io,threading,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parent

from export import *
from PIL import ImageOps
DB=BASE/'projects'; AS=BASE/'assets'; VIDEOS=BASE.parent/'我的动态谱'
for folder in [DB,AS,VIDEOS]:folder.mkdir(exist_ok=True)
def uid():return uuid.uuid4().hex
def asset(im):
    raw=io.BytesIO();im.save(raw,'PNG')
    data=raw.getvalue();key=hashlib.sha256(data).hexdigest()[:32]
    file=AS/(key+'.png')
    if not file.exists():file.write_bytes(data)
    return key
def safe(key):
    if not re.fullmatch('[a-z0-9]{1,40}',key):raise ValueError('编号错误')
    return key
def save(p):
    path=DB/(safe(p['id'])+'.json')
    temp=DB/(uid()+'.tmp')
    temp.write_text(json.dumps(p,ensure_ascii=False),encoding='utf8');temp.replace(path)
def groups(idx,sep):
    if len(idx)==0:return []
    return [part for part in np.split(idx,np.where(np.diff(idx)>sep)[0]+1) if len(part)]
def detect(a):
    h,w=a.shape
    mass=(a<218).sum(axis=1)
    peaks=np.where((mass>=np.roll(mass,1))&(mass>np.roll(mass,-1))&(mass>w*.17))[0]
    found=[]
    for start in peaks:
        for end in peaks[(peaks>=start+10)&(peaks<=start+w*.1)]:
            d=(end-start)/4
            scores=[mass[max(0,round(start+i*d)-1):round(start+i*d)+2].max() for i in range(5)]
            if sorted(scores)[1]<w*.24 or np.mean(scores)<w*.37:continue
            found.append((sum(scores)+2*min(scores)+mass[start]+mass[end],int(start),int(end),float(d)))
    result=[]
    for score,y,z,d in sorted(found,reverse=True):
        if any(y<b+d and z>a-d for a,b,_ in result):continue
        result.append((y,z,d))
    if result:
        typical=result[0][2]
        result=[r for r in result if .65*typical<r[2]<1.45*typical]
    return sorted(result)
def make(a,top,bottom,y,z,d):
    h,w=a.shape
    y0=max(0,y);y1=min(h,z+1)
    profile=(a[y0:y1]<210).sum(axis=0)
    xs=np.where(profile>=3)[0]
    # Follow the continuous staff, ignoring page borders after a blank gutter.
    runs=groups(xs,max(4,round(2.6*d)))
    # Reject only narrow isolated marks, never a separate substantial staff section.
    spans=[g for g in runs if len(g)>=max(5,round(1.5*d))]
    left,right=(int(spans[0][0]),int(spans[-1][-1])) if spans else (0,w-1)
    if right-left<w*.18:left,right=0,w-1
    scale=min(1768/(right-left+1),209/(bottom-top),15.8/d)
    arr=a[top:bottom,left:right+1]
    im=Image.fromarray(np.clip((230-arr.astype(float))*1.23,0,255).astype('uint8'))
    im=im.resize(tuple(max(1,round(x*scale)) for x in im.size),Image.Resampling.LANCZOS)
    mask=Image.new('L',(W,RH));mask.paste(im,(112,(RH-im.height)//2))
    def tx(x):return round(112+(x-left)*scale)
    region=a[y0:y1]<202
    strong=np.zeros_like(region)
    for shift in [-1,0,1]:strong|=np.roll(region,shift,axis=1)
    cols=np.where((strong.mean(axis=0)>.94)&(region.mean(axis=0)>.68))[0]
    ext=np.vstack([a[max(0,y0-round(d)):y0],a[y1:y1+round(d)]])
    if len(ext):cols=cols[(ext[:,cols]<183).mean(axis=0)<.32]
    candidates=[int(g[region[:,g].sum(axis=0).argmax()]) for g in groups(cols,max(2,d*.62))]
    cuts=[int(min(left+4*d,left+(right-left)*.1))]
    for x in candidates:
        band=region[:,max(0,x-round(d*.85)):x+round(d*.85)+1]
        if (band.mean(axis=1)>.51).sum()>.46*len(band):continue
        if x-cuts[-1]>max(7*d,.063*w) and right-x>5*d:cuts.append(x)
    cuts.append(right)
    bars=[]
    for i,(l,r) in enumerate(zip(cuts,cuts[1:])):
        first=min(l+d*1.75,l+(r-l)*.16)
        points=[]
        base=(a[max(0,y-round(2*d)):min(h,z+round(d))]<100).sum(axis=0).astype(float)
        power=np.convolve(base,np.ones(max(1,int(.8*d))),mode='same')
        for k in range(4):
            u=first+(r-first)*k/4
            radius=max(1,int((r-first)*.048))
            loc=np.arange(max(l+2,int(u-radius)),min(r-1,int(u+radius+1)))
            if len(loc):u=loc[np.argmax(power[loc]/(1+abs(loc-u)/radius*.65))]
            points.append(tx(u))
        bars.append(dict(l=tx(l),r=tx(r),x=points+[tx(r)],rest=0))
    return dict(img=asset(mask),bars=bars,cue='')
def importpic(data,manual=False):
    im=ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert('RGB')
    im.thumbnail((2600,6500))
    a=np.array(im).min(axis=2);h,w=a.shape
    if min(h,w)<35:raise ValueError('选区太小')
    st=detect(a)
    if manual:
        y,z,d=st[0] if st else (int(h*.35),int(h*.65),h*.075)
        return [make(a,0,h,y,z,d)]
    rows=[]
    for i,(y,z,d) in enumerate(st):
        def split(t,b):
            mid=(t+b)//2
            v=np.arange(max(t+1,mid-round(2*d)),min(b,mid+round(2*d)+1))
            return int(v[np.argmin((a[v]<165).sum(axis=1)+abs(v-mid)*.5)]) if len(v) else mid
        t=max(0,round(y-7*d),split(st[i-1][1],y) if i else 0)
        b=min(h,round(z+6*d),split(z,st[i+1][0]) if i<len(st)-1 else h)
        rows.append(make(a,t,b,y,z,d))
    return rows
class Project(Chart):
    def __init__(self,p):
        self.slug='job'+uid()
        self.name=p['name'][:30];self.artist=p['artist'][:42];self.credit=p['credit'][:32]
        self.bpm=int(p['bpm']);self.prep=int(p['prep']);self.volume=float(p['volume'])/100
        self.accent=p['accent'];self.span=float(p['scroll'])
        assert 30<=self.bpm<=300 and 0<=self.prep<=8 and 0<=self.volume<=1 and .5<=self.span<=4
        self.map={};self.rows=[];self.cues={};m=1
        for i,row in enumerate(p['rows']):
            mask=Image.open(AS/(safe(row['img'])+'.png')).convert('L')
            self.rows.append((m,mask));self.cues[m]=row.get('cue','')[:3]
            for b in row['bars']:
                x=b['x'];n=int(b['rest'])
                assert 0<=n<=99 and len(x)==5 and 30<=min(x)<max(x)<=1890
                for k in range(n or 1):
                    beats=[round(x[0]+(x[4]-x[0])*(k+j/4)/n) for j in range(5)] if n else list(map(round,x))
                    self.map[m]=Measure(m,i,round(b['l']),round(b['r']),beats,k+1 if n else 0,n);m+=1
        self.n=m-1
        if not 0<self.n<=1500:raise ValueError('曲目需有 1 至 1500 小节')
        while len(self.rows)<4:self.rows.append((0,Image.new('L',(W,RH))))
        self.beatcount=(self.n+self.prep)*4;self.duration=self.beatcount*60/self.bpm
        self.nsamples=round(self.duration*SR);self.nframes=round(self.duration*FPS)
    def row_offset(self,m,beat):
        if not self.enters_row(m):return 0
        t=min(1,beat/self.span);return round(RH*(1-t*t*(3-2*t)))
job={'state':'idle'}
def encode(p):
    global job
    c=None
    try:
        c=Project(p)
        def update(t):
            if job.get('cancel'):raise InterruptedError()
            job['percent']=int(98*t)
        render(c.slug,chart=c,progress=update)
        src=BASE/(c.slug+'.finished.mp4')
        with av.open(str(src)) as vid:
            assert vid.streams.video[0].frames==c.nframes and len(vid.streams.audio)==1
        name=re.sub(r'[\\/:*?"<>|\x00-\x1f]','_',c.name).strip(' .') or '鼓谱'
        path=VIDEOS/f'{name} · {c.bpm} BPM.mp4'
        idx=2
        while path.exists():
            path=VIDEOS/f'{name} · {c.bpm} BPM ({idx}).mp4';idx+=1
        src.rename(path)
        job=dict(state='done',file=path.name,percent=100)
    except InterruptedError:job={'state':'idle'}
    except Exception as e:
        traceback.print_exc();job=dict(state='error',error=str(e) or '参数错误')
    finally:
        if c:
            for ext in ['.video.mp4','.wav','.finished.mp4']:(BASE/(c.slug+ext)).unlink(missing_ok=True)
