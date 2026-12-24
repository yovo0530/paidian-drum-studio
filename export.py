from film import *
def click():
    n=round(SR*.085)
    t=np.arange(n,dtype='float64')/SR
    rng=np.random.default_rng(34325)
    a=rng.normal(0,.10,n)
    x=0.82*np.sin(2*np.pi*1060*t)*np.exp(-t*98)
    x+=0.52*np.sin(2*np.pi*1860*t)*np.exp(-t*139)
    x+=0.28*np.sin(2*np.pi*2790*t)*np.exp(-t*223)
    x+=0.19*np.sin(2*np.pi*682*t)*np.exp(-t*119)
    x+=a*np.exp(-t*600)
    x*=1-np.exp(-t*4000)
    x[-200:]*=np.linspace(1,0,200)
    return x/np.max(np.abs(x))*.76
def render(key,limit=None,chart=None,progress=None):
    c=chart
    disp=Display(c)
    sample=(click()*.999*c.volume).astype('float32')
    dest=BASE/f'{key}.finished.mp4'
    with av.open(str(dest),mode='w',format='mp4',options={'movflags':'+faststart'}) as out:
        out.metadata['title']=f'{c.name} · {c.bpm} BPM'
        out.metadata['comment']=f'{c.artist} {c.credit} / 预备 {c.prep} 小节'
        stream=out.add_stream('libx264',rate=FPS)
        stream.width=W;stream.height=H
        stream.pix_fmt='yuv420p'
        stream.codec_context.thread_count=5
        stream.options={'crf':'15','preset':'veryfast','tune':'animation','g':'180','bf':'2','profile':'high','x264-params':'keyint=180:min-keyint=30:scenecut=20:aq-mode=1:aq-strength=0.7:ref=2'}
        audio=out.add_stream('aac',rate=SR)
        audio.layout='mono';audio.bit_rate=192000
        for f in range(c.nframes):
            if progress and f%45==0:progress(f/c.nframes)
            vf=disp.get(f);vf.pts=f;vf.time_base=Fraction(1,FPS)
            for pkt in stream.encode(vf):out.mux(pkt)
            if f%FPS==0:
                offset=(f//FPS)*SR
                size=min(SR,c.nsamples-offset)
                if c.nframes-f<=FPS:size=c.nsamples-offset
                data=np.zeros((1,size),dtype='float32')
                for i in range(max(0,int(offset*c.bpm/(SR*60))-1),min(c.beatcount,int((offset+size)*c.bpm/(SR*60))+2)):
                    start=round(i*60*SR/c.bpm)-offset
                    a=max(0,start);b=min(size,start+len(sample))
                    if b>a:data[0,a:b]=sample[a-start:b-start]*(.55 if c.accent and i%4 else 1.)
                frame=av.AudioFrame.from_ndarray(data,format='fltp',layout='mono')
                frame.sample_rate=SR;frame.pts=offset;frame.time_base=Fraction(1,SR)
                for pkt in audio.encode(frame):out.mux(pkt)
        for s in [stream,audio]:
            for pkt in s.encode(None):out.mux(pkt)

