import numpy as np, re
from scipy.signal import lfilter
SR=44100; HOP=220
rng=np.random.default_rng(11)
V={'a':(700,1220,2600),'e':(530,1840,2480),'ı':(340,1350,2200),'i':(290,2200,2900),
   'o':(460,850,2800),'ö':(400,1550,2300),'u':(330,850,2500),'ü':(300,1700,2100)}
FRONT=set('eiöü')
NAS={'m':(.07,(260,1000,2200)),'n':(.065,(260,1500,2500)),'l':(.065,(360,1100,2700)),
     'r':(.04,(400,1300,1700)),'y':(.06,(280,2200,2900))}
LOC={'p':(250,900,2100),'b':(250,900,2100),'t':(250,1800,2700),'d':(250,1800,2700),
     'k':(250,1500,2500),'g':(250,1500,2500),'c':(250,2000,2600),'ç':(250,2000,2600)}

def seg(d,F=None,v=0.0,asp=0.0,ev=None,acc=False,kind='n'):
    return dict(d=d,F=F,v=v,asp=asp,ev=ev or [],acc=acc,kind=kind)

def word_segs(w):
    out=[]; n=len(w)
    def nextv(i):
        for j in range(i+1,n):
            if w[j] in V: return w[j]
        for j in range(i-1,-1,-1):
            if w[j] in V: return w[j]
        return 'a'
    for i,ch in enumerate(w):
        if ch in V:
            d=0.10+(0.07 if i+1<n and w[i+1]=='ğ' else 0)
            out.append(seg(d,V[ch],1.0,kind='V'))
        elif ch in NAS:
            d,F=NAS[ch]; out.append(seg(d,F,0.7 if ch!='r' else 0.4))
        elif ch=='v': out.append(seg(.06,(300,1000,2300),0.7,ev=[(0,.06,3500,4000,.06)]))
        elif ch=='z': out.append(seg(.085,None,0.4,ev=[(0,.085,6000,2500,.25)]))
        elif ch=='j': out.append(seg(.09,None,0.4,ev=[(0,.09,3200,1800,.3)]))
        elif ch=='s': out.append(seg(.095,None,0.0,ev=[(0,.095,6500,2500,.5)]))
        elif ch=='ş': out.append(seg(.10,None,0.0,ev=[(0,.10,3300,1800,.55)]))
        elif ch=='f': out.append(seg(.09,None,0.0,ev=[(0,.09,4500,6000,.2)]))
        elif ch=='h': out.append(seg(.07,None,0.0,asp=0.5))
        elif ch in 'pbtdkgcç':
            F=LOC[ch]; voiced=ch in 'bdgc'
            if ch in 'kg':
                F=(250,2300 if nextv(i) in FRONT else 1300,2600)
            out.append(seg(.055,F,0.12 if voiced else 0.0))
            if ch=='ç': out.append(seg(.06,F,0,ev=[(0,.06,3300,1800,.55)],kind='B'))
            elif ch=='c': out.append(seg(.05,F,0.3,ev=[(0,.05,3300,1800,.4)],kind='B'))
            else:
                fc,bw,am={'p':(1200,1800,.35),'b':(1200,1800,.3),'t':(4500,2500,.5),'d':(4500,2500,.4),
                          'k':(2800 if nextv(i) in FRONT else 1500,1500,.5),'g':(2800 if nextv(i) in FRONT else 1500,1500,.4)}[ch]
                out.append(seg(.015,F,0.3 if voiced else 0,ev=[(0,.015,fc,bw,am)],kind='B'))
                if not voiced: out.append(seg(.02,None,0,asp=0.4))
    vi=[k for k,s in enumerate(out) if s['kind']=='V']
    if vi: out[vi[-1]]['acc']=True
    return out

def build(text,scale_to=None):
    t=text.replace('İ','i').replace('I','ı').lower().replace('’','').replace("'",'')
    toks=re.findall(r"[^\W\d_]+|[,.!?:;]",t)
    segs=[]; wordidx=[]
    last_word=max([i for i,k in enumerate(toks) if k[0].isalpha()],default=-1)
    q=toks and toks[-1]=='?'; ex=toks and toks[-1]=='!'
    for i,k in enumerate(toks):
        if k[0].isalpha():
            ws=word_segs(k)
            if i==last_word:
                for s in ws[::-1]:
                    if s['kind']=='V': s['final']=True; break
            segs+=ws
            if i+1<len(toks) and toks[i+1][0].isalpha(): segs.append(seg(.03,None,0))
        elif k in ',:;': segs.append(seg(.15,None,0))
        elif i!=len(toks)-1: segs.append(seg(.22,None,0))
    nat=sum(s['d'] for s in segs if s['kind']!='B')
    return segs,nat,bool(q),bool(ex)

def res(f,bw):
    C=-np.exp(-2*np.pi*bw/SR); B=2*np.exp(-np.pi*bw/SR)*np.cos(2*np.pi*f/SR)
    return [1-B-C],[1,-B,-C]

def synth(text,maxdur=None,smin=0.6,smax=1.1,base=128):
    segs,nat,q,ex=build(text)
    sc=1.0
    if maxdur: sc=min(smax,max(smin,maxdur/nat))
    for s in segs:
        if s['kind']!='B': s['d']*=sc
    # resolve formants
    for i,s in enumerate(segs):
        if s['F'] is None:
            for j in range(i+1,len(segs)):
                if segs[j]['F'] is not None and segs[j]['kind']=='V': s['F']=segs[j]['F']; break
            if s['F'] is None:
                for j in range(i-1,-1,-1):
                    if segs[j]['F'] is not None: s['F']=segs[j]['F']; break
            if s['F'] is None: s['F']=(500,1500,2500)
    t=0.0; kT=[];kF=[];kV=[];kA=[];kP=[];events=[]
    total=sum(s['d'] for s in segs)+0.05
    for s in segs:
        s['t0']=t; d=s['d']; ta=t+0.2*d; tb=t+0.8*d
        prog=t/total
        f0=base*(1.10-0.22*prog)
        if s['acc']: f0*=1.10
        if s.get('final'):
            f0*=1.35 if q else (1.12 if ex else 0.92)
        for tt in (ta,tb):
            kT.append(tt);kF.append(s['F']);kV.append(s['v']);kA.append(s['asp']);kP.append(f0)
        for (off,dd,fc,bw,am) in s['ev']: events.append((t+off*sc,dd,fc,bw,am))
        t+=d
    n=int((total+0.1)*SR)
    kT=np.array(kT); kF=np.array(kF,float)
    bt=np.arange(0,n,HOP)/SR
    F=np.stack([np.interp(bt,kT,kF[:,c]) for c in range(3)],1)
    Vb=np.interp(bt,kT,kV); Ab=np.interp(bt,kT,kA); Pb=np.interp(bt,kT,kP)
    st=np.arange(n)/SR
    f0s=np.interp(st,bt,Pb); vs=np.interp(st,bt,Vb); asps=np.interp(st,bt,Ab)
    f0s=f0s*(1+0.012*np.sin(2*np.pi*5*st))
    ph=np.cumsum(f0s/SR); pulses=np.zeros(n); pulses[1:]=(np.floor(ph[1:])>np.floor(ph[:-1]))
    ex_=pulses*vs*(1.0)
    for _ in range(2): ex_=lfilter([1],[1,-0.9],ex_)
    ex_=ex_*18
    ex_+= rng.standard_normal(n)*(asps*0.5+vs*0.01)
    y=np.zeros(n); zis=[np.zeros(2) for _ in range(3)]
    bws=(80,100,140)
    for b in range(0,n,HOP):
        e=ex_[b:b+HOP]; k=b//HOP
        for c in range(3):
            bb,aa=res(F[k,c],bws[c]); e,zis[c]=lfilter(bb,aa,e,zi=zis[c])
        y[b:b+HOP]=e
    for f,bw in ((3500,200),(4500,300)):
        bb,aa=res(f,bw); y=lfilter(bb,aa,y)
    y=np.diff(y,prepend=0)
    pk=np.abs(y).max() or 1; y=y/pk*0.55
    # fricative / burst noise (post)
    for (t0,dd,fc,bw,am) in events:
        m=int(dd*SR); x=rng.standard_normal(m)
        bb,aa=res(fc,bw); x=lfilter(bb,aa,x); x=np.diff(x,prepend=0)
        x=x/(np.abs(x).max() or 1)
        env=np.minimum(np.arange(m)/(0.004*SR),1)*np.minimum((m-np.arange(m))/(0.006*SR),1)
        i=int(t0*SR); x=x*env*am*0.32
        y[i:i+m]+=x[:max(0,min(m,n-i))]
    y=np.tanh(y*1.2)
    idx=np.nonzero(np.abs(y)>0.02)[0]
    y=y[:idx[-1]+int(0.03*SR)] if len(idx) else y
    return y,sc,nat
if __name__=="__main__":
    y,sc,nat=synth("Hazır mısın?",1.8)
    print(len(y)/SR,sc,nat)
    np.save('t.npy',y)
