from score import *
import av,subprocess,time, wave
from PIL import ImageChops
from fractions import Fraction
from functools import lru_cache
FONT=Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'
BG='#112335'
WHITE='#ffffff'
OFF='#f8fbfc'
MINT='#66efd5'
TEAL='#067667'
LT='#d1f6ec'
RULE='#dce5ea'
TEXT='#111921'
GREY='#97a9b6'
AUX='#bbcdd8'
ORANGE='#f04a27'
@lru_cache(None)
def font(name,size):
    fname={'bold':'msyhbd.ttc','cjk':'msyh.ttc','jp':'YuGothB.ttc','num':'segoeuib.ttf','regular':'segoeui.ttf','light':'segoeuisl.ttf'}[name]
    for file in (fname,'msyh.ttc','msjh.ttc','YuGothM.ttc','simsun.ttc','segoeui.ttf'):
        if (FONT/file).exists():return ImageFont.truetype(str(FONT/file),size)
    raise ValueError('未找到系统字体')
def tx(d,pos,text,kind='num',size=32,color=WHITE,anchor='mm'):
    f=font(kind,size)
    x,y=pos
    a,b,c,e=d.textbbox((0,0),text,font=f,anchor='lt')
    x=round(x-(c+a)/2 if anchor=='mm' else x-c if anchor=='rm' else x-a)
    y=round(y-(e+b)/2)
    d.text((x,y),text,font=f,fill=color,anchor='lt')
    return x+c
def mark():
    z=4
    im=Image.new('RGB',(90*z,90*z),BG)
    d=ImageDraw.Draw(im)
    def seg(x,y,u,v,w,color=MINT):
        d.line((x*z,y*z,u*z,v*z),width=round(w*z),fill=color)
        for xx,yy in ((x,y),(u,v)):
            r=w/2
            d.ellipse(((xx-r)*z,(yy-r)*z,(xx+r)*z,(yy+r)*z),fill=color)
    # Side view of a snare, its snares and sticks.
    seg(11,37,78,37,6)
    seg(11,74,78,74,6)
    seg(15,45,15,66,4,WHITE)
    seg(74,45,74,66,4,WHITE)
    for a in (23,52):
        seg(a,46,a+12,65,3.5,WHITE)
        seg(a,65,a+12,46,3.5,WHITE)
    seg(10,8,41,26,4.5)
    seg(79,8,49,26,4.5)
    seg(39,25,42,27,6)
    seg(50,26,53,24,6)
    return im.resize((78,78),Image.Resampling.LANCZOS)
def circle(r,color):
    im=Image.new('RGB',(4*r*2,4*r*2),BG)
    ImageDraw.Draw(im).ellipse((0,0,8*r-1,8*r-1),color)
    return im.resize((2*r,2*r),Image.Resampling.LANCZOS)
def yuv(img):
    return av.VideoFrame.from_image(img).reformat(format='yuv420p').to_ndarray()
def yuvplanes(nd):
    h=nd.shape[0]*2//3; w=nd.shape[1]
    uv=nd[h:].reshape(h,w//2)
    return nd[:h],uv[:h//2],uv[h//2:]
def blit(nd,part,x,y):
    assert x%2==0 and y%2==0
    for i,(screen,block) in enumerate(zip(yuvplanes(nd),yuvplanes(part))):
        h,w=block.shape
        u=x if i==0 else x//2; v=y if i==0 else y//2
        screen[v:v+h,u:u+w]=block
def yuvcolor(rgb):
    return [int(p[0,0]) for p in yuvplanes(yuv(Image.new('RGB',(16,16),rgb)))]
def tickstrip(active,prep=False):
    im=Image.new('RGB',(404,TOP),BG)
    d=ImageDraw.Draw(im)
    for i in range(4):
        x=48+i*102
        lit=i==active
        color=('#ffcd81' if prep else MINT) if lit else '#2a4054'
        r=39 if lit else 34
        im.paste(circle(r,color),(x-r,TOP//2-r))
        tx(d,(x,57),str(i+1),'num',43 if lit else 36,BG if lit else '#d2e1eb')
    return yuv(im)
def timefmt(n):
    return '%d:%02d'%divmod(n,60)
def clocktile(n):
    im=Image.new('RGB',(106,TOP),BG)
    tx(ImageDraw.Draw(im),(52,58),timefmt(n),'num',33,AUX)
    return yuv(im)
def header(c):
    im=Image.new('RGB',(W,TOP),BG)
    d=ImageDraw.Draw(im)
    im.paste(mark(),(32,19))
    tx(d,(136,40),c.name,'bold',min(43,int(520/max(1,len(c.name)))),WHITE,'lm')
    subtitle=c.artist
    end=tx(d,(138,88),subtitle,'cjk',min(22,int(288/max(1,len(subtitle)))),AUX,'lm')
    # retain the credit on the supplied sheets
    if c.artist and c.credit:d.line((end+18,78,end+18,98),fill='#5b7183',width=2)
    tx(d,(end+34,88),c.credit,'cjk',min(21,int(201/max(1,len(c.credit)))),AUX,'lm')
    for x in (805,1016,1148,1460):
        d.line((x,32,x,84),fill='#415665',width=2)
    tx(d,(854,58),str(c.bpm),'num',43,WHITE,'lm')
    tx(d,(970,65),'BPM','num',22,MINT)
    tx(d,(1082,58),'4/4','num',38,WHITE)
    return im
# Independent YUV channels let the cursor tint the paper without covering the printed notes.
def cursorpalette():
    im=Image.new('L',(48*4,212*4))
    d=ImageDraw.Draw(im)
    d.rectangle((12*4,14*4,36*4-1,198*4-1),fill=24)
    d.rectangle((21*4,11*4,27*4-1,202*4),fill=178)
    d.polygon([(8*4,0),(40*4,0),(24*4,19*4)],fill=255)
    d.rounded_rectangle((16*4,199*4,32*4,211*4),radius=5*4,fill=235)
    mask=im.resize((48,212),Image.Resampling.LANCZOS)
    a=np.array(mask,dtype=np.uint16)
    au=np.array(mask.resize((24,106),Image.Resampling.BOX),dtype=np.uint16)
    rgb=yuvcolor(ORANGE)
    return [(255-k,k*val+127) for val,k in zip(rgb,(a,au,au))]
class Display:
    def __init__(self,c):
        self.c=c
        self.head=header(c)
        self.dots={(b,p):tickstrip(b,p) for b in range(4) for p in (True,False)}
        self.clocks={i:clocktile(i) for i in range(math.ceil(c.duration)+1)}
        self.needle=cursorpalette()
        self.track_color=yuvcolor(TEAL)
        self.base=Image.new('RGB',(W,H),WHITE)
        self.base.paste(self.head)
        d=ImageDraw.Draw(self.base)
        for i in range(1,4):
            y=TOP+i*RH
            d.line((22,y,W-22,y),fill=RULE,width=2)
        d.rectangle((0,1068,W-1,H-1),fill='#dae5e9')
        self.labels=[]
        for ni,(start,mask) in enumerate(c.rows):
            self.labels.append([self.staff(ni,state) for state in ('normal','old')])
        self.clear()
    def clear(self):
        self.bar=None; self.lastsec=-1; self.tick=-1; self.frame=None
    def staff(self,idx,state='normal',bar=None):
        start,mask=self.c.rows[idx]
        im=Image.new('RGB',(W,RH),WHITE)
        d=ImageDraw.Draw(im)
        d.rectangle((0,0,W-1,RH-1),fill=WHITE)
        d.line((24,0,W-24,0),fill=RULE,width=2)
        active=state=='active'
        old=state=='old'
        cy=RH//2+10
        if active:
            d.rounded_rectangle((bar.l,8,bar.r,RH-9),radius=10,fill=LT)
            d.rounded_rectangle((5,22,13,RH-22),4,fill=TEAL)
        if start:tx(d,(60,cy),str(start),'num',32 if start<100 else 30,TEAL if active else '#a0aeb9' if old else '#5a7082')
        title=getattr(self.c,'cues',{}).get(start)
        if title:tx(d,(60,cy-44),title,'bold',20,TEAL if active else '#a0aeb9' if old else '#5a7082')
        im.paste('#768795' if old else TEXT,(0,0,W,RH),mask)
        if active and bar.restcount:
            cx=(bar.l+bar.r)//2
            tx(d,(cx,193),f'连休   {bar.restindex} / {bar.restcount}','bold',29,TEAL)
        return im
    def sheet(self,m):
        c=self.c
        screen=self.base.copy()
        d=ImageDraw.Draw(screen)
        if m>0:
            tx(d,(1197,60),'小节','bold',27,AUX)
            tx(d,(1290,57),str(m),'num',53,MINT)
            tx(d,(1358,59),'/','regular',35,'#708398')
            tx(d,(1406,60),str(c.n),'num',33,'#cfdeea')
        else:
            tx(d,(1228,58),'预备拍','bold',32,'#ffcd81')
            tx(d,(1326,57),str(c.prep+m),'num',52,'#ffcd81')
            tx(d,(1369,59),'/','regular',35,'#b19876')
            tx(d,(1410,59),str(c.prep),'num',38,'#ffdcaa')
        order=c.screen(m)
        k=c.map[max(1,m)].row
        for j,i in enumerate(order):
            if k==i and m>0:
                s=self.staff(i,'active',c.map[m])
            else:
                s=self.labels[i][int(i<k)]
            screen.paste(s,(0,TOP+j*RH))
        self.bar=m; self.lastsec=-1;self.tick=-1
        self.cursor_y=TOP+order.index(k)*RH+12
        self.frame=yuv(screen)
        self.strip=None
        self.offset=0
        if c.enters_row(m):
            # The completed row and four consecutive new rows form one strip.
            # Pan just the notation area, leaving the transport and time fixed.
            prior=yuvplanes(yuv(self.labels[k-1][1]))
            self.strip=[]
            for p,plane in enumerate(yuvplanes(self.frame)):
                z=1 if p==0 else 2
                body=plane[TOP//z:(TOP+4*RH)//z]
                self.strip.append((body,np.vstack((prior[p],body)),z))
    def pan(self,offset):
        if offset==self.offset:return
        for body,strip,z in self.strip:
            top=(RH-offset)//z
            body[:]=strip[top:top+body.shape[0]]
        self.offset=offset
    def get(self,f):
        c=self.c
        # Synchronize every beat directly to the same rational grid as the audio.
        absolute=((f+0.5)*c.bpm)/(60*FPS)
        # Count-in bars run from 1-prep through 0. The score always starts at 1.
        m=int(absolute//4)+1-c.prep
        pos=absolute%4
        tick=int(pos)
        if m!=self.bar:self.sheet(m)
        if self.strip is not None:self.pan(c.row_offset(m,pos))
        if tick!=self.tick:
            blit(self.frame,self.dots[tick,m<=0],1486,0)
            self.tick=tick
        sec=f//FPS
        if sec!=self.lastsec:
            blit(self.frame,self.clocks[sec],690,0)
            self.lastsec=sec
        done=round(W*(f+1)/c.nframes)
        planes=yuvplanes(self.frame)
        for p,val in enumerate(self.track_color):
            z=1 if p==0 else 2
            planes[p][1068//z:,:done//z]=val
        if m<=0:
            return av.VideoFrame.from_ndarray(self.frame,format='yuv420p')
        x=c.map[m].x(pos)-24
        y=self.cursor_y+self.offset
        # Apply the playhead on a temp copy. Aligned chroma planes keep text and stems crisp.
        frame=av.VideoFrame.from_ndarray(self.frame,format='yuv420p')
        for p,(a,b) in enumerate(self.needle):
            plane=frame.planes[p]
            src=np.frombuffer(plane,dtype=np.uint8).reshape((-1,plane.line_size))
            z=1 if p==0 else 2
            if c.map[m].restcount:
                a=a[:151//z]
                b=b[:151//z]
            dy,dx=a.shape
            frag=src[y//z:y//z+dy,x//z:x//z+dx]
            frag[:]=((frag*a+b)//255).astype('uint8')
        return frame

