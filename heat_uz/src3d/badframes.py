import sys,subprocess,numpy as np
d=sys.argv[1];W,H=72,128
r=subprocess.run(['ffmpeg','-v','error','-framerate','24','-i',d+'/%04d.jpg','-vf',f'scale={W}:{H}','-f','rawvideo','-pix_fmt','gray','-'],capture_output=True).stdout
a=np.frombuffer(r,np.uint8).reshape(-1,H,W);f=(a[:,:70]<6).mean((1,2))
b=[i for i in range(120,len(a)) if f[i]>.05];print(len(b),'bad of',len(a));print(b)
print('max dark share among good',max([f[i] for i in range(120,len(a)) if i not in b],default=0).round(3))
