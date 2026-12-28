import numpy as np, wave, sys
sr=44100;N=20*sr;t=np.arange(N)/sr;rg=np.random.default_rng(3);out=np.zeros((N,2))
def ss(a,b,x):
    x=np.clip((x-a)/(b-a),0,1);return x*x*(3-2*x)
def band(n,lo,hi):
    f=np.fft.rfft(rg.standard_normal(n));q=np.fft.rfftfreq(n,1/sr);f*=np.exp(-(np.maximum(lo-q,0)/(lo*.3+1))**2-(np.maximum(q-hi,0)/(hi*.3))**2);y=np.fft.irfft(f,n);return y/np.abs(y).max()
def put(s,at,g,pan=0):
    i=int(at*sr);s=s[:max(0,N-i)];out[i:i+len(s),0]+=s*g*(1-pan*.5);out[i:i+len(s),1]+=s*g*(1+pan*.5)
wind=band(N,150,700)*(.55+.45*np.sin(t*1.1)*np.sin(t*.37+1));env=.30*(1-ss(4.7,5.2,t))+.07*(1-ss(11,13,t))*ss(4.7,5.2,t)
out+=(wind*env)[:,None]
k=0
while True: # footsteps: |sin| touches 0 every pi/7.2 s
    at=k*np.pi/7.0;k+=1
    if at>4.8:break
    if at<.2:continue
    n=int(.16*sr);put(band(n,900,4200)*np.exp(-np.arange(n)/sr*26)*np.minimum(1,np.arange(n)/sr/.012),at,.17,.2*(-1)**k)
fire=band(N,60,350)*.05
for at in rg.uniform(0,20,170):
    n=int(.02*sr);i=int(at*sr);s=(band(n,1500,7000)*np.exp(-np.arange(n)/sr*230))*rg.uniform(.02,.09);fire[i:i+n]+=s[:len(fire[i:i+n])]
out+=(fire*(.7+.9*ss(11,12,t)))[:,None]
n=int(2.2*sr);x=np.arange(n)/sr;put(band(n,200,1800)*np.where(x<.55,(x/.55)**2,np.exp(-(x-.55)*2.6)),10.75,.42)
f=lambda m:440*2**((m-69)/12)
def bell(m,at,g,pan=0,d=2.2):
    n=int(d*sr);x=np.arange(n)/sr;w=2*np.pi*f(m)
    s=(np.sin(w*x)+.35*np.sin(2*w*x)*np.exp(-3*x)+.18*np.sin(4.02*w*x)*np.exp(-7*x))*np.exp(-2.3*x)*np.minimum(1,x/.004)
    put(s,at,g,pan);put(s,at+.27,g*.28,-pan)
def pad(ms,at,d,g):
    n=int(d*sr);x=np.arange(n)/sr;e=np.minimum(1,x/.5)*np.minimum(1,(d-x)/.7)
    for m in ms:
        for c in(-.6,.6):
            w=2*np.pi*f(m)*2**(c/120);put(sum(np.sin(w*h*x+h)/h**1.7 for h in(1,2,3))*e,at,g/len(ms),c)
for i,m in enumerate([69,72,76,74,72,71,69,64]): bell(m,.45+i*.55,.13,.3*(-1)**i)
pad([45,57,60,64],0,5.2,.10)
for i,m in enumerate([76,75,72,68,69]): bell(m,5.4+i*.9,.10,.3*(-1)**i)
pad([41,56,60,65],5,5.4,.10);pad([43,55,59,62],10,1.6,.10)
for i,c in enumerate([[48,60,64,67],[53,60,65,69],[55,62,67,71],[48,60,64,67]]):
    pad(c,11.3+i*2.1,2.6 if i<3 else 2.4,.20)
    n=int(1.2*sr);x=np.arange(n)/sr;put(np.sin(2*np.pi*f(c[0]-12)*x)*np.exp(-2.4*x),11.3+i*2.1,.2)
for i,m in enumerate([72,76,79,84,81,79,77,81,83,86,83,79,84,88,91]): bell(m,11.3+i*.525,.15,.35*(-1)**i)
for i,m in enumerate([84,88,91,96]): bell(m,17.1+i*.09,.11,.2)
out*=(np.minimum(1,t/.3)*(1-ss(19.2,20,t)))[:,None]
out=np.tanh(out/np.abs(out).max()*1.25);out*=.85/np.abs(out).max()
w=wave.open(sys.argv[1],'wb');w.setnchannels(2);w.setsampwidth(2);w.setframerate(sr);w.writeframes((out*32767).astype('<i2').tobytes())
