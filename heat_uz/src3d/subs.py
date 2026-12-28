import sys
from fontTools.ttLib import TTFont
fam=TTFont('baloo.ttf')['name'].getDebugName(1);print('font',fam)
L=[(.9,[("Qorli",0,.4),("kecha.",.48,1.12),("Muzlab",1.36,1.76),("qolgan",1.84,2.24),("bir",2.32,2.48),("uy.",2.56,3.12)],2),
(5.7,[("Ichkarida",0,.64),("atigi",.8,1.2),("besh",1.28,1.52),("daraja.",1.64,2.32),("Hamma",2.4,2.8),("yoq",2.88,3.04),("sovuq...",3.12,3.84)],4),
(10.8,[("Ammo",0,.4),("Heat_uz",.64,1.28),("yetib",1.36,1.6),("keldi!",1.64,2.4),("Uyga",2.44,2.8),("iliqlik",2.88,3.28),("qaytdi.",3.36,4.08)],4),
(16.9,[("Heat_uz.",0,1.04),("Uyingizga",1.08,1.68),("iliqlik!",1.84,2.72)],1)]
T=lambda s:'%d:%02d:%05.2f'%(s//3600,s%3600//60,s%60)
o=f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: S,{fam},92,&H00FFFFFF,&H00FFFFFF,&H00301A10,&H78000000,0,0,0,0,100,100,0,0,1,7,3,5,60,60,0,1
Style: T,{fam},210,&H00FFFFFF,&H00FFFFFF,&H001260E8,&H78000000,0,0,0,0,100,100,0,0,1,13,6,5,40,40,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
for at,W,sp in L:
    for p in(W[:sp],W[sp:]):
        for i,w in enumerate(p):
            a=at+w[1]-(.05 if i==0 else 0);b=at+(p[i+1][1] if i+1<len(p) else w[2]+(.05 if p is not W[sp:] else .3))
            if p is W[:sp]: pass
            tx=' '.join((r'{\c&H2AB4FF&}'+x[0]+r'{\c&HFFFFFF&}') if j==i else x[0] for j,x in enumerate(p))
            fx=r'{\pos(540,1500)'+(r'\fscx88\fscy88\t(0,110,\fscx100\fscy100)' if i==0 else '')+'}'
            o+=f"Dialogue: 0,{T(a)},{T(min(b,19.95))},S,,0,0,0,,{fx}{tx}\n"
o+=f"Dialogue: 1,{T(16.9)},{T(20)},T,,0,0,0,,{{\\pos(540,330)\\fad(120,0)\\fscx60\\fscy60\\t(0,220,\\fscx106\\fscy106)\\t(220,340,\\fscx100\\fscy100)}}Heat_uz\n"
open(sys.argv[1],'w').write(o)
