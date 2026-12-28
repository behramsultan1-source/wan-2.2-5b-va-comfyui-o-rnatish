import bpy,sys,glob,os,numpy as np
b=[];n=0
for p in sorted(glob.glob(sys.argv[1]+'/0*.jpg')):
    i=bpy.data.images.load(p);a=np.array(i.pixels[:]).reshape(-1,4)[:,:3].max(1);n+=1
    if (a<.03).mean()>.05:b.append(int(os.path.basename(p)[:4]))
    bpy.data.images.remove(i)
print(n,'frames',len(b),'bad',b[:40])
