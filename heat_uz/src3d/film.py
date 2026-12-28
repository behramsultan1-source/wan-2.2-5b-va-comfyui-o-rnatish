import bpy,bmesh,sys,os,math,random,time
import numpy as np
from math import sin,cos,pi
from mathutils import Vector,noise
HERE=os.path.dirname(os.path.abspath(__file__));D=bpy.data
def cl(v,a=0,b=1):return max(a,min(b,v))
def ss(a,b,v):v=cl((v-a)/(b-a));return v*v*(3-2*v)
def lp(a,b,k):return a+(b-a)*k
def back(v):v=cl(v);q=1.5;return 1+(q+1)*(v-1)**3+q*(v-1)**2
def hexc(h):
    c=[int(h[i:i+2],16)/255 for i in(1,3,5)];return tuple(((x+.055)/1.055)**2.4 if x>.04 else x/12.92 for x in c)+(1,)
def mat(name,col,rough=.5,metal=0,coat=0,em=0,emc=None,bump=None,sss=0):
    m=D.materials.new(name);m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links;p=n['Principled BSDF']
    p.inputs['Base Color'].default_value=hexc(col) if isinstance(col,str) else col;p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal;p.inputs['Coat Weight'].default_value=coat;p.inputs['Coat Roughness'].default_value=.08
    if em:p.inputs['Emission Color'].default_value=hexc(emc or col);p.inputs['Emission Strength'].default_value=em
    if sss:p.inputs['Subsurface Weight'].default_value=sss;p.inputs['Subsurface Radius'].default_value=(.05,.05,.06)
    if bump:
        t=n.new('ShaderNodeTexNoise');t.inputs['Scale'].default_value=bump[0];t.inputs['Detail'].default_value=5;b=n.new('ShaderNodeBump');b.inputs['Strength'].default_value=bump[1];b.inputs['Distance'].default_value=.02
        c=n.new('ShaderNodeTexCoord');l.new(c.outputs['Object'],t.inputs['Vector']);l.new(t.outputs['Fac'],b.inputs['Height']);l.new(b.outputs['Normal'],p.inputs['Normal'])
    return m
def add(o,m=None,par=None,smooth=True):
    bpy.context.scene.collection.objects.link(o)
    if m:o.data.materials.append(m)
    if par:o.parent=par
    if smooth and o.type=='MESH':o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons))
    return o
def bmobj(name,fn,m,par=None,loc=(0,0,0),rot=(0,0,0),smooth=True):
    b=bmesh.new();fn(b);me=D.meshes.new(name);b.to_mesh(me);b.free();o=D.objects.new(name,me);o.location=loc;o.rotation_euler=rot;return add(o,m,par,smooth)
def box(name,size,m,loc=(0,0,0),r=.03,par=None,rot=(0,0,0),seg=4):
    def f(b):
        bmesh.ops.create_cube(b,size=1);bmesh.ops.scale(b,vec=size,verts=b.verts)
        if r:bmesh.ops.bevel(b,geom=b.edges[:],offset=min(r,min(size)*.49),segments=seg,profile=.5,affect='EDGES')
    o=bmobj(name,f,m,par,loc,rot)
    if r:
        w=o.modifiers.new('w','WEIGHTED_NORMAL');w.keep_sharp=False
    return o
def ball(name,s,m,loc=(0,0,0),par=None,seg=32):
    def f(b):bmesh.ops.create_uvsphere(b,u_segments=seg,v_segments=seg//2,radius=1)
    o=bmobj(name,f,m,par,loc);o.scale=s if hasattr(s,'__len__') else(s,)*3;return o
def cyl(name,r1,r2,h,m,loc=(0,0,0),par=None,rot=(0,0,0),seg=48,bev=0):
    def f(b):
        bmesh.ops.create_cone(b,cap_ends=True,segments=seg,radius1=r1,radius2=r2,depth=h)
        if bev:bmesh.ops.bevel(b,geom=[e for e in b.edges if abs(e.verts[0].co.z-e.verts[1].co.z)<1e-5],offset=bev,segments=3,affect='EDGES')
    return bmobj(name,f,m,par,loc,rot)
def tube(name,n,r,m,par=None,rad=None):
    c=D.curves.new(name,'CURVE');c.dimensions='3D';c.bevel_depth=r;c.bevel_resolution=6;c.resolution_u=10;c.use_fill_caps=True
    s=c.splines.new('NURBS');s.points.add(n-1);s.order_u=min(n,4) if n>3 else 3;s.use_endpoint_u=True
    return add(D.objects.new(name,c),m,par)
def pts(o,P):
    s=o.data.splines[0]
    for q,p in zip(s.points,P):q.co=(*p,1)
    o.data.update_tag()
def text(name,body,size,m,loc,par,ex=.004,bev=0):
    c=D.curves.new(name,'FONT');c.body=body;c.font=FONT;c.size=size;c.align_x='CENTER';c.align_y='CENTER';c.extrude=ex;c.bevel_depth=bev;c.resolution_u=6
    o=add(D.objects.new(name,c),m,par);o.location=loc;o.rotation_euler=(pi/2,0,0);return o
def light(kind,name,e,col,loc,size=.2,rot=None):
    d=D.lights.new(name,kind);d.energy=e;d.color=col
    if kind=='AREA':d.shape='RECTANGLE';d.size,d.size_y=size if hasattr(size,'__len__') else(size,size)
    elif kind=='SUN':d.angle=size
    else:d.shadow_soft_size=size
    o=D.objects.new(name,d);bpy.context.scene.collection.objects.link(o);o.location=loc
    if rot:o.rotation_euler=rot
    return o

class Flame:
    A,Bn=22,20
    def __init__(s,par):
        s.sh=[];cfg=[(1,1,'#ff6a00',11),(.74,.8,'#ffa200',22),(.5,.58,'#ffd21a',45),(.3,.34,'#fff0a0',90)]
        s.t=[(0,0,1,1,0),(-.13,.02,.62,.56,2.1),(.14,.01,.6,.5,4.3),(.02,-.1,.55,.42,1.2)]
        faces=[(j*s.A+i,j*s.A+(i+1)%s.A,(j+1)*s.A+(i+1)%s.A,(j+1)*s.A+i) for j in range(s.Bn-1) for i in range(s.A)]+[tuple(range(s.A-1,-1,-1)),tuple(range((s.Bn-1)*s.A,s.Bn*s.A))]
        for k,(w,h,c,e) in enumerate(cfg):
            m=D.materials.new('fl%d'%k);m.use_nodes=True;n=m.node_tree.nodes;n.clear();ou=n.new('ShaderNodeOutputMaterial');em=n.new('ShaderNodeEmission');em.inputs[0].default_value=hexc(c);em.inputs[1].default_value=e;ab=n.new('ShaderNodeVolumeAbsorption');ab.inputs[0].default_value=(.1,.1,.1,1);ab.inputs[1].default_value=(11,10,8,6)[k];ad=n.new('ShaderNodeAddShader');m.node_tree.links.new(em.outputs[0],ad.inputs[0]);m.node_tree.links.new(ab.outputs[0],ad.inputs[1]);m.node_tree.links.new(ad.outputs[0],ou.inputs['Volume'])
            for j,t in enumerate(s.t):
                if k==3 and j>0:continue
                me=D.meshes.new('f');me.from_pydata([(0,0,0)]*(s.A*s.Bn),[],faces);o=add(D.objects.new('flame',me),m,par);o.visible_shadow=False;s.sh.append((o,w,h,t,k))
    def pose(s,t,size,lean=0):
        H=.78*size;R=.2*math.sqrt(size)
        for o,w,h,(x,y,tw,th,ph),k in s.sh:
            V=[]
            for j in range(s.Bn):
                u=j/(s.Bn-1);pr=(1-u)**.8*(.62+1.5*u)*(.35+.65*ss(0,.12,u))
                ox=(sin(t*5.2+ph-u*4)*.30+sin(t*9.1+ph*2-u*7)*.13)*u**1.3*R*tw+lean*u*u*H;oy=(sin(t*4.7+ph*1.7-u*4.4)*.26)*u**1.3*R*tw
                for i in range(s.A):
                    a=2*pi*i/s.A;nz=1+.22*u**.5*noise.noise((cos(a)*1.4+ph*5,sin(a)*1.4,u*3.2-t*2.6))*1.6
                    r=max(.0006,R*w*tw*pr*nz);V+=[x*size**.5+ox+cos(a)*r,y+oy+sin(a)*r,u*H*h*th]
            o.data.vertices.foreach_set('co',V);o.data.update()

class Hero:
    def __init__(s):
        s.root=D.objects.new('hero',None);bpy.context.scene.collection.objects.link(s.root)
        s.b=D.objects.new('body',None);bpy.context.scene.collection.objects.link(s.b);s.b.parent=s.root
        white=mat('enamel','#f4f5f7',.22,coat=.6);n=white.node_tree.nodes;l=white.node_tree.links
        tc=n.new('ShaderNodeTexCoord');sp=n.new('ShaderNodeSeparateXYZ');rp=n.new('ShaderNodeValToRGB');rp.color_ramp.interpolation='CONSTANT'
        rp.color_ramp.elements[0].color=hexc('#f06a12');e=rp.color_ramp.elements[1];e.position=.5;e.color=hexc('#f4f5f7')
        mp=n.new('ShaderNodeMath');mp.operation='ADD';mp.inputs[1].default_value=.62  # split z=-.12 local
        l.new(tc.outputs['Object'],sp.inputs[0]);l.new(sp.outputs['Z'],mp.inputs[0]);l.new(mp.outputs[0],rp.inputs[0]);l.new(rp.outputs[0],n['Principled BSDF'].inputs['Base Color'])
        steel=mat('steel','#c9ccd2',.22,1);rub=mat('rubber','#e9ecf0',.42);org=mat('orange','#f2741a',.35,coat=.4,sss=.1);dark=mat('dark','#10141f',.12,coat=1)
        lab=mat('lab','#ffffff',.35,em=.12)
        box('shell',(.92,.62,1.1),white,(0,0,.72),.15,s.b,seg=10)
        box('trim',(.925,.625,.014),steel,(0,0,.60),.006,s.b,seg=2).scale=(.985,.985,1)
        for x in(-.36,.36):
            for z in(1.13,):cyl('screw',.017,.017,.012,steel,(x,-.309,z),s.b,(pi/2,0,0),24,.003)
        cyl('collar',.27,.25,.07,steel,(0,0,1.295),s.b,bev=.015);cyl('ring',.22,.24,.06,steel,(0,0,1.35),s.b,bev=.012)
        cyl('burn',.205,.205,.01,mat('burn','#2a1710',.6,em=2.5,emc='#ff5a10'),(0,0,1.382),s.b)
        for x in(-.25,-.08,.09,.26):cyl('pipe',.026,.026,.12,mat('cu','#c8743f',.25,1),(x,.05,.15),s.b)
        s.f=D.objects.new('flameroot',None);bpy.context.scene.collection.objects.link(s.f);s.f.parent=s.b;s.f.location=(0,0,1.375);s.fl=Flame(s.f)
        text('name','Heat_uz',.215,lab,(0,-.315,.465),s.b)
        box('disp',(.36,.03,.15),dark,(0,-.312,.30),.03,s.b)
        s.dm=mat('digit','#000000',.4,em=5,emc='#ffb14a');s.dt=text('temp','5°C',.118,s.dm,(0,-.331,.297),s.b,.001,0)
        # face
        ew=mat('eyew','#ffffff',.08,coat=1);ib=mat('iris','#5b3013',.15,coat=1);pb=mat('pupil','#080506',.05,coat=1);hl=mat('hl','#ffffff',.3,em=3.5);s.ink=mat('ink','#1d2233',.35)
        s.eyes=[]
        for q in(-1,1):
            r=D.objects.new('eye',None);bpy.context.scene.collection.objects.link(r);r.parent=s.b;r.location=(q*.185,-.300,.94)
            ball('rim',(.137,.034,.147),mat('rim','#c3c9d4',.4),(0,0,0),r);ball('ew',(.126,.05,.136),ew,(0,-.004,0),r)
            i=D.objects.new('iris',None);bpy.context.scene.collection.objects.link(i);i.parent=r
            ball('ib',(.083,.03,.09),ib,(0,-.036,0),i);ball('pu',(.055,.024,.06),pb,(0,-.049,0),i);ball('h1',(.021,.008,.022),hl,(-.03,-.069,.034),i);ball('h2',(.010,.005,.010),hl,(.026,-.069,-.032),i)
            ar=tube('arc',5,.013,s.ink,s.b);br=tube('brow',3,.014,mat('brow','#4a4f5e',.5),s.b)
            ck=ball('cheek',(.07,.012,.042),mat('cheek','#ff9d8c',.5),(q*.33,-.306,.775),s.b)
            s.eyes.append((q,r,i,ar,br))
        s.mt=tube('mouth',5,.0125,s.ink,s.b);s.mlip=tube('lip',9,.012,s.ink,s.b)
        N=24;me=D.meshes.new('mo');me.from_pydata([(0,0,0)]*(2*N),[],[tuple(range(2*N))]);s.mo=add(D.objects.new('mo',me),mat('mouthin','#5a1014',.5),s.b,False);s.N=N
        s.tg=ball('tongue',(.06,.012,.035),mat('tongue','#ff6f66',.35,coat=.5),(0,-.315,.66),s.b)
        s.arm=[tube('arm',4,.052,rub,s.b) for _ in'ab'];s.hand=[]
        for q in(-1,1):
            h=D.objects.new('hand',None);bpy.context.scene.collection.objects.link(h);h.parent=s.b
            ball('palm',(.098,.085,.098),org,(0,0,0),h);ball('thumb',(.036,.036,.055),org,(-q*.075,-.03,.05),h).rotation_euler=(0,q*.7,0);cyl('cuff',.062,.066,.04,steel,(0,0,0),None);D.objects.remove(D.objects['cuff'])
            s.hand.append(h)
            box('shoulder',(.05,.17,.17),steel,(q*.462,0,.88),.024,s.b)
        s.leg=[tube('leg',3,.058,rub,s.root) for _ in'ab'];s.boot=[box('boot',(.25,.34,.155),org,(0,0,0),.07,s.root,seg=6) for _ in'ab']
        s.L=light('POINT','fire',60,(1,.42,.12),(0,-.02,.30),.11);s.L.parent=s.f
        s.LF=light('POINT','fire2',10,(1,.45,.15),(0,-.55,.25),.2);s.LF.parent=s.f
    def pose(s,t,loc=(0,0,0),yaw=0,walk=None,hands=None,elb=None,flame=1,fire=60,temp=5,look=(0,0),mouth=.4,sad=0,happy=False,blink=None,tilt=0,shiver=0,lean=0,pitch=0):
        s.root.location=loc;s.root.rotation_euler=(0,0,yaw)
        w=walk;bob=abs(sin(w))*.045 if w is not None else sin(t*2.4)*.008;st=[0,0]
        roll=(sin(w)*.04 if w is not None else sin(t*1.7)*.008)+tilt+shiver*sin(t*47)*.006
        s.b.location=(shiver*sin(t*53)*.004,0,bob);s.b.rotation_euler=(pitch,roll,0)
        for i,q in enumerate((-1,1)):
            sw=sin(w)*q if w is not None else 0;lift=max(0,cos(w)*q)*.10 if w is not None else 0;x=q*.2;y=-sw*.17
            pts(s.leg[i],[(q*.19,0,.24+bob),(x,y*.4-.02,.17+bob*.5+lift*.5),(x,y,.09+lift)]);s.boot[i].location=(x,y-.04,.078+lift);s.boot[i].rotation_euler=(-lift*2.2,0,0)
            h=(hands or{}).get(q) or(q*.66,(sin(w)*q*.22 if w is not None else -.04),.50)
            S=Vector((q*.485,0,.88));H=Vector(h);e=(elb or{}).get(q);M=Vector(e) if e else(S+H)/2+Vector((q*.10,.05,-.03))
            pts(s.arm[i],[S,S.lerp(M,.8),M.lerp(H,.25),H]);s.hand[i].location=H;s.hand[i].rotation_euler=(0,(H-M).x*.5,0)
        bl=blink if blink is not None else(1 if t%2.9>2.78 else 0)
        Y=-.318
        for q,r,i,ar,br in s.eyes:
            sh=bl or happy;hide(r,sh);ar.hide_render=not sh;ex=q*.185
            up=1 if happy else -1
            pts(ar,[(ex+.1*k,Y,.94+up*(.055*(1-k*k)-.02)) for k in(-1,-.55,0,.55,1)])
            i.location=(look[0]*.03,0,look[1]*.03)
            z=1.135;pts(br,[(ex-.075,Y+.004,z+(-.035 if q<0 else .03)*sad),(ex,Y-.004,z+.028),(ex+.075,Y+.004,z+(.03 if q<0 else -.035)*sad)])
        op=mouth>.55;s.mt.hide_render=op;s.mlip.hide_render=s.mo.hide_render=s.tg.hide_render=not op
        if op:
            d=.17*mouth;N=s.N;top=lambda k:(.125*k,.755-.02*(1-k*k));bot=lambda k:(.125*k,.755-d*(1-abs(k)**2.6))
            V=[(top(-1+2*j/(N-1))[0],Y+.002,top(-1+2*j/(N-1))[1]) for j in range(N)]+[(bot(1-2*j/(N-1))[0],Y+.002,bot(1-2*j/(N-1))[1]-1e-4) for j in range(N)]
            s.mo.data.vertices.foreach_set('co',[c for v in V for c in v]);s.mo.data.update()
            pts(s.mlip,[(-.125,Y,.755),(-.06,Y,.738),(0,Y,.732),(.06,Y,.738),(.128,Y,.757),(.118,Y,.755-d*.95),(0,Y,.755-d*1.28),(-.118,Y,.755-d*.95),(-.125,Y,.755)])
            s.tg.location=(0,Y+.004,.755-d*.78);s.tg.scale=(.062,.006,.026*mouth)
        else:pts(s.mt,[(.085*k,Y,.735-mouth*.075*(1-k*k)) for k in(-1,-.5,0,.5,1)])
        b='%d°C'%round(temp)
        if s.dt.data.body!=b:s.dt.data.body=b
        s.dm.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value=hexc('#58c0ff' if temp<14 else'#ffd24a' if temp<20 else'#ff9a2e')
        fk=1+.07*sin(t*13)+.05*sin(t*23.7);s.fl.pose(t,flame,lean);s.L.data.energy=fire*fk;s.LF.data.energy=fire*.13*fk;s.L.location=(0,-.02,.32*flame)
def hide(o,h):
    o.hide_render=h
    for c in o.children:hide(c,h)

class Snow:
    def __init__(s,n,r,lo,hi,sp,seed,m):
        s.rg=np.random.default_rng(seed);s.n=n;s.lo=np.array(lo,float);s.d=np.array(hi,float)-s.lo;s.p=s.rg.random((n,3));s.v=sp*(.7+.6*s.rg.random(n));s.ph=s.rg.random(n)*6.3
        me=D.meshes.new('sn');me.from_pydata([(0,0,0)]*n,[],[]);s.o=add(D.objects.new('snow',me),None,None,False);s.o.instance_type='VERTS'
        def f(b):bmesh.ops.create_icosphere(b,subdivisions=1,radius=r)
        bmobj('flake',f,m,s.o)
    def pose(s,t,off=(0,0,0)):
        q=s.p*s.d;q[:,2]=(q[:,2]-t*s.v)%s.d[2];q[:,0]=(q[:,0]+.18*np.sin(t*.9+s.ph)-t*.25)%s.d[0];s.o.data.vertices.foreach_set('co',(q+s.lo).ravel());s.o.data.update();s.o.location=off
def spruce(loc,h,seed,ms,mg):
    random.seed(seed);V=[];F=[];T=8;A=44
    for k in range(T):
        u=k/T;z0=h*(.10+.86*u);r=h*.27*(1-u)**.85+.04;b=len(V);V.append((0,0,z0+h*.21*(1-u*.4)))
        for ring,(rr,dz) in enumerate(((.45,.10),(1,0),(.55,-.012))):
            for i in range(A):
                a=2*pi*(i+k*.37)/A;j=(1+.17*(1 if i%2 else -1)*(ring==1)+random.uniform(-.07,.07));V.append((cos(a)*r*rr*j,sin(a)*r*rr*j,z0+h*dz+(-.035*h*(i%2)*(1-u)-random.uniform(0,.018)*h if ring==1 else 0)))
        for i in range(A):
            n=(i+1)%A;F.append((b,b+1+i,b+1+n));F.append((b+1+i,b+1+A+i,b+1+A+n,b+1+n));F.append((b+1+A+i,b+1+2*A+i,b+1+2*A+n,b+1+A+n))
    me=D.meshes.new('sp');me.from_pydata(V,[],F);o=add(D.objects.new('spruce',me),mg);o.location=loc;cyl('trunk',.05*h/2,.04*h/2,h*.25,D.materials['bark'],(loc[0],loc[1],loc[2]+h*.08));return o
def snowtop(name,base):
    m=mat(name,base,.8);n=m.node_tree.nodes;l=m.node_tree.links;g=n.new('ShaderNodeNewGeometry');s=n.new('ShaderNodeSeparateXYZ');r=n.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.30;r.color_ramp.elements[0].color=hexc(base);r.color_ramp.elements[1].position=.52;r.color_ramp.elements[1].color=hexc('#eef4ff')
    t=n.new('ShaderNodeTexNoise');t.inputs['Scale'].default_value=9;a=n.new('ShaderNodeMath');a.operation='MULTIPLY_ADD';a.inputs[1].default_value=.35;l.new(g.outputs['Normal'],s.inputs[0]);l.new(t.outputs['Fac'],a.inputs[0]);l.new(s.outputs['Z'],a.inputs[2]);l.new(a.outputs[0],r.inputs[0]);r.color_ramp.elements[0].position=.62;r.color_ramp.elements[1].position=.78;l.new(r.outputs[0],n['Principled BSDF'].inputs['Base Color']);return m
def wood(name,c1,c2,sc=(1,1,1),rough=.4,planks=None,coat=0):
    m=mat(name,c1,rough,coat=coat);n=m.node_tree.nodes;l=m.node_tree.links;tc=n.new('ShaderNodeTexCoord');mp=n.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=sc;t=n.new('ShaderNodeTexNoise');t.inputs['Scale'].default_value=4;t.inputs['Detail'].default_value=8;t.inputs['Distortion'].default_value=1.2
    r=n.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.3;r.color_ramp.elements[1].position=.7;r.color_ramp.elements[0].color=hexc(c1);r.color_ramp.elements[1].color=hexc(c2);l.new(tc.outputs['Object'],mp.inputs[0]);l.new(mp.outputs[0],t.inputs['Vector']);l.new(t.outputs['Fac'],r.inputs[0]);out=r.outputs[0];p=n['Principled BSDF']
    if planks:
        b=n.new('ShaderNodeTexBrick');b.inputs['Scale'].default_value=1;b.inputs['Brick Width'].default_value=planks[1];b.inputs['Row Height'].default_value=planks[0];b.inputs['Mortar Size'].default_value=.006;b.inputs['Color1'].default_value=(1,1,1,1);b.inputs['Color2'].default_value=(.62,.58,.55,1);b.inputs['Mortar'].default_value=(.08,.05,.03,1);rm=n.new('ShaderNodeMapping');rm.inputs['Rotation'].default_value=(0,0,pi/2);l.new(tc.outputs['Object'],rm.inputs[0]);l.new(rm.outputs[0],b.inputs['Vector'])
        x=n.new('ShaderNodeMix');x.data_type='RGBA';x.blend_type='MULTIPLY';x.inputs['Factor'].default_value=1;l.new(out,x.inputs[6]);l.new(b.outputs['Color'],x.inputs[7]);out=x.outputs[2]
    l.new(out,p.inputs['Base Color']);bu=n.new('ShaderNodeBump');bu.inputs['Strength'].default_value=.15;bu.inputs['Distance'].default_value=.01;l.new(t.outputs['Fac'],bu.inputs['Height']);l.new(bu.outputs['Normal'],p.inputs['Normal']);return m
def world(top,bot,strength,stars=False):
    w=bpy.context.scene.world or D.worlds.new('w');bpy.context.scene.world=w;w.use_nodes=True;n=w.node_tree.nodes;l=w.node_tree.links;n.clear();o=n.new('ShaderNodeOutputWorld');b=n.new('ShaderNodeBackground');b.inputs[1].default_value=strength;tc=n.new('ShaderNodeTexCoord');s=n.new('ShaderNodeSeparateXYZ');r=n.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=0;r.color_ramp.elements[0].color=hexc(bot);r.color_ramp.elements[1].position=.55;r.color_ramp.elements[1].color=hexc(top)
    l.new(tc.outputs['Generated'],s.inputs[0]);l.new(s.outputs['Z'],r.inputs[0]);l.new(r.outputs[0],b.inputs[0]);l.new(b.outputs[0],o.inputs[0]);return b
def look_at(c,loc,tgt):
    c.location=loc;c.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler()

def init():
    global FONT,SC,CAM
    bpy.ops.wm.read_factory_settings(use_empty=True);SC=bpy.context.scene;FONT=D.fonts.load(HERE+'/baloo.ttf');s=SC
    s.render.engine='CYCLES';c=s.cycles;c.device='CPU';c.samples=int(os.environ.get('SPP',24));c.use_adaptive_sampling=True;c.adaptive_threshold=.05;c.use_denoising=True;c.denoiser='OPENIMAGEDENOISE';c.denoising_input_passes='RGB_ALBEDO_NORMAL';c.denoising_prefilter='FAST'
    c.max_bounces=3;c.diffuse_bounces=2;c.glossy_bounces=2;c.transmission_bounces=2;c.volume_bounces=0;c.transparent_max_bounces=12;c.caustics_reflective=c.caustics_refractive=False;c.sample_clamp_indirect=3;c.sample_clamp_direct=12;c.seed=1;s.render.use_persistent_data=False
    s.render.resolution_x,s.render.resolution_y=[int(v) for v in os.environ.get('RES','720x1280').split('x')];s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=96
    s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
    d=D.cameras.new('c');d.sensor_fit='HORIZONTAL';CAM=D.objects.new('c',d);s.collection.objects.link(CAM);s.camera=CAM;d.dof.use_dof=True;d.dof.aperture_fstop=2.0
    mat('bark','#4a3020',.9)

class Outside:
    def __init__(s):
        s.h=Hero();world('#0a1a4a','#3b5fae',.55)
        sn=mat('snowm','#eef3fb',.55,sss=.25,bump=(38,.35));pn=snowtop('pine','#1c3b2c')
        def gz(x,y):return .16*noise.noise((x*.35,y*.35,0))+.05*noise.noise((x*1.3,y*1.3,3))+max(0,(y-4)*.10)
        s.gz=gz;NX,NY=190,170;V=[(-9+22*i/(NX-1),-6+24*j/(NY-1)) for j in range(NY) for i in range(NX)]
        V=[(x,y,gz(x,y)*ss(.35,1.6,abs(y-PATH(x)))+.0) for x,y in V]
        W=[]
        for x,y,z in V:
            for k in range(34):
                fx=-6+k*.30;q=1 if k%2 else -1;fy=PATH(fx)+q*.17
                if fx<9 and abs(x-fx)<.3 and abs(y-fy)<.3:z-=0
            W.append((x,y,z))
        me=D.meshes.new('gr');me.from_pydata(W,[],[(j*NX+i,j*NX+i+1,(j+1)*NX+i+1,(j+1)*NX+i) for j in range(NY-1) for i in range(NX-1)]);add(D.objects.new('ground',me),sn)
        random.seed(5)
        for i in range(26):
            x=-8+i*.72+random.uniform(-.3,.3);y=random.uniform(6,12);spruce((x,y,gz(x,y)-.1),random.uniform(2.6,4.6),i,None,pn)
        for x,y,h in((-3.3,3.2,3.3),(-1.5,4.6,3.6),(.2,5.4,3.1)):spruce((x,y,gz(x,y)-.1),h,int(x*10)+99,None,pn)
        s.house((3.0,4.9,.22),sn)
        mo=ball('moon',.62,mat('moon','#000000',1,em=5,emc='#fff6da'),(1.2,17,8.3));mo.visible_diffuse=False
        light('SUN','moonl',2.6,(.55,.68,1),(0,0,5),.03,(math.radians(48),math.radians(14),math.radians(-28)))
        light('SUN','rim',.8,(.5,.65,1),(0,0,5),.1,(math.radians(-62),0,math.radians(12)))
        fm=mat('flakem','#ffffff',.6,em=.35);s.s1=Snow(1500,.011,(-5,-3.5,0),(8,6,6),.75,1,fm);s.s2=Snow(500,.022,(-6,4,0),(9,12,9),.75,2,fm)
    def house(s,L,sn):
        R=D.objects.new('house',None);SC.collection.objects.link(R);R.location=L;R.rotation_euler=(0,0,math.radians(-14))
        lg=wood('log','#5a3219','#8d5830',(1,6,6),.6);dk=wood('dk','#3c2012','#5f3820',(6,1,1),.6);fr=mat('fr','#d9cbb2',.5);ice=mat('ice','#cfeaff',.08,coat=1,sss=.4);gl=mat('hgl','#0b1530',.05,coat=1)
        for k in range(11):
            cyl('l',.125,.125,3.3,lg,(0,-1.1,.1+k*.215),R,(0,pi/2,0),20,.02);cyl('l2',.125,.125,2.4,lg,(-1.55,0,.2+k*.215),R,(pi/2,0,0),16,.02)
        box('wall',(3,2.1,2.4),dk,(0,0,1.2),0,R)
        def gab(b):
            v=[b.verts.new(p) for p in((-1.6,-1.12,2.35),(1.6,-1.12,2.35),(0,-1.12,3.7))];b.faces.new(v)
        bmobj('gab',gab,dk,R,smooth=False)
        a=math.atan2(1.4,1.75);ln=2.35
        for q in(-1,1):
            box('roof',(ln,2.9,.10),dk,(q*.92,-.05,3.02),.02,R,(0,q*a,0));o=box('rs',(ln+.12,3.05,.26),sn,(q*.93,-.05,3.2),.12,R,(0,q*a,0),6)
        box('ch',(.42,.42,1.2),mat('brick','#7c4434',.8,bump=(20,.6)),(.85,.2,3.7),.03,R);box('chs',(.52,.52,.16),sn,(.85,.2,4.33),.07,R)
        random.seed(2)
        for q in(-1,1):
            for i in range(11):
                u=(i+.5)/11;x=q*(.05+u*1.86);z=3.72-u*1.5-.12;h=random.uniform(.12,.42);cyl('ic',.0,.0,h,ice) if 0 else cyl('ic',.004,.028,h,ice,(x,-1.5,z-h/2),R,seg=10)
        for q in(-1,1):
            box('wf',(.72,.10,.78),fr,(q*.95,-1.23,1.45),.02,R);box('wg',(.58,.04,.64),gl,(q*.95,-1.275,1.45),.005,R);box('m1',(.035,.05,.64),fr,(q*.95,-1.29,1.45),.005,R);box('m2',(.58,.05,.035),fr,(q*.95,-1.29,1.45),.005,R);box('ws',(.82,.24,.12),sn,(q*.95,-1.30,1.09),.055,R)
        box('door',(.72,.12,1.55),wood('dr','#6d3018','#93481f',(6,6,1),.45),(0,-1.22,.8),.03,R);ball('kn',.035,mat('brass','#d8a03a',.25,1),(.26,-1.31,.8),R);box('step',(1.1,.7,.14),sn,(0,-1.5,.03),.06,R)
    def pose(s,t):
        x=-1.1+t*.42;y=PATH(x);yaw=math.radians(52)
        s.h.pose(t,(x,y,.02),yaw,walk=t*7.0,flame=1,fire=75,temp=-10,look=(.25,0),mouth=.55*.9,lean=-.12,pitch=-.03)
        k=ss(0,5,t);look_at(CAM,(x+lp(.25,.55,k),-5.9+.35*k,lp(1.35,1.15,k)),(x+lp(.42,.62,k),y,1.55));CAM.data.lens=62;CAM.data.dof.focus_distance=(Vector((x,y,.9))-CAM.location).length;CAM.data.dof.aperture_fstop=1.4
        s.s1.pose(t);s.s2.pose(t)
def PATH(x):return 0.0

class Room:
    def __init__(s):
        s.h=Hero();s.bg=world('#8fa6d8','#8fa6d8',.05)
        wall=mat('plaster','#e9d3b1',.85,bump=(60,.12));trim=mat('trim','#f3ede1',.35);fl=wood('floor','#6b3d1e','#a56a38',(7,.7,1),.3,(.16,1.5),.25);wd=wood('walnut','#5a2d15','#8a4d26',(7,7,1),.38)
        def pl(b,p):b.faces.new([b.verts.new(v) for v in p])
        WX,WZ,WW,WH=.75,2.55,1.5,1.75  # window
        Y=2.1
        for x0,x1,z0,z1 in((-2.6,WX-WW/2,0,4.6),(WX+WW/2,3.2,0,4.6),(WX-WW/2,WX+WW/2,0,WZ-WH/2),(WX-WW/2,WX+WW/2,WZ+WH/2,4.6)):bmobj('w',lambda b:pl(b,((x0,Y,z0),(x1,Y,z0),(x1,Y,z1),(x0,Y,z1))),wall,smooth=False)
        bmobj('wl',lambda b:pl(b,((-2.6,-6,0),(-2.6,Y,0),(-2.6,Y,4.6),(-2.6,-6,4.6))),wall,smooth=False);bmobj('wr',lambda b:pl(b,((3.2,Y,0),(3.2,-6,0),(3.2,-6,4.6),(3.2,Y,4.6))),wall,smooth=False)
        bmobj('fl',lambda b:pl(b,((-2.6,-6,0),(3.2,-6,0),(3.2,Y,0),(-2.6,Y,0))),fl,smooth=False);bmobj('ce',lambda b:pl(b,((-2.6,Y,4.6),(3.2,Y,4.6),(3.2,-6,4.6),(-2.6,-6,4.6))),trim,smooth=False)
        box('base',(5.8,.05,.18),trim,(.3,Y-.03,.09),.012)
        # window
        for x,z,w,h in((WX,WZ+WH/2+.03,WW+.24,.12),(WX,WZ-WH/2-.03,WW+.24,.12),(WX-WW/2-.05,WZ,.12,WH),(WX+WW/2+.05,WZ,.12,WH),(WX,WZ,.07,WH),(WX,WZ+.3,WW,.06)):box('wf',(w,.14,h),trim,(x,Y,z),.015)
        box('sill',(WW+.5,.34,.07),trim,(WX,Y-.12,WZ-WH/2-.11),.02)
        # frost glass
        m=D.materials.new('frost');m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links;n.clear();o=n.new('ShaderNodeOutputMaterial');mx=n.new('ShaderNodeMixShader');tr=n.new('ShaderNodeBsdfTransparent');df=n.new('ShaderNodeBsdfPrincipled');df.inputs['Base Color'].default_value=(.8,.9,1,1);df.inputs['Roughness'].default_value=.6;df.inputs['Emission Color'].default_value=(.5,.7,1,1);df.inputs['Emission Strength'].default_value=.10
        tc=n.new('ShaderNodeTexCoord');v=n.new('ShaderNodeTexNoise');v.inputs['Scale'].default_value=7;v.inputs['Detail'].default_value=12;v.inputs['Roughness'].default_value=.72;v.inputs['Distortion'].default_value=2.2;gr=n.new('ShaderNodeTexGradient');gr.gradient_type='SPHERICAL'
        mpg=n.new('ShaderNodeMapping');mpg.inputs['Scale'].default_value=(1.05,1.05,.95);l.new(tc.outputs['Object'],mpg.inputs[0]);l.new(mpg.outputs[0],gr.inputs[0]);l.new(tc.outputs['Object'],v.inputs['Vector']);ma=n.new('ShaderNodeMath');ma.operation='SUBTRACT';l.new(v.outputs['Fac'],ma.inputs[0]);l.new(gr.outputs['Fac'],ma.inputs[1]);r=n.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.12;r.color_ramp.elements[1].position=.5;l.new(ma.outputs[0],r.inputs[0])
        s.fr=n.new('ShaderNodeMath');s.fr.operation='MULTIPLY';l.new(r.outputs[0],s.fr.inputs[0]);l.new(s.fr.outputs[0],mx.inputs[0]);l.new(tr.outputs[0],mx.inputs[1]);l.new(df.outputs[0],mx.inputs[2]);l.new(mx.outputs[0],o.inputs[0])
        bmobj('glass',lambda b:pl(b,((-WW/2,0,-WH/2),(WW/2,0,-WH/2),(WW/2,0,WH/2),(-WW/2,0,WH/2))),m,None,(WX,Y+.02,WZ),smooth=False)
        # outdoors
        m=D.materials.new('sky');m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links;n.clear();o=n.new('ShaderNodeOutputMaterial');e=n.new('ShaderNodeEmission');e.inputs[1].default_value=.55;tc=n.new('ShaderNodeTexCoord');sp=n.new('ShaderNodeSeparateXYZ');r=n.new('ShaderNodeValToRGB');r.color_ramp.elements[0].color=hexc('#6f92d8');r.color_ramp.elements[1].color=hexc('#0b1c50');l.new(tc.outputs['Generated'],sp.inputs[0]);l.new(sp.outputs['Z'],r.inputs[0]);l.new(r.outputs[0],e.inputs[0]);l.new(e.outputs[0],o.inputs[0])
        bmobj('skyp',lambda b:pl(b,((-7,9,-1),(9,9,-1),(9,9,9),(-7,9,9))),m,smooth=False)
        pn=snowtop('pine2','#1c3b2c')
        for x,y,h in((.1,5.4,3.6),(1.5,6.4,3.5),(2.5,5.6,3.4),(-1.2,6.6,3.6),(.9,7.6,3.6)):spruce((x,y,.2),h,int(y*10),None,pn)
        box('og',(14,8,.2),mat('osn','#eef3fb',.6),(1,6.6,1.0),.05);light('AREA','outl',260,(.55,.7,1),(.8,3.4,6.0),(5,3),(math.radians(-25),0,0))
        s.sn=Snow(420,.014,(-1,2.5,1),(3.2,6,5),.6,4,mat('fk2','#ffffff',.6,em=.5))
        # curtains
        cur=mat('curt','#b3402c',.75,sss=.15);s.cur=[]
        for q in(-1,1):
            NX,NZ=60,24;V=[]
            for j in range(NZ):
                u=j/(NZ-1);sq=lp(1,.62,math.exp(-((u-.42)/.22)**2)) 
                for i in range(NX):
                    k=i/(NX-1);x=WX+q*(WW/2+.42-k*.62*sq);V.append((x,Y-.17+.045*sin(k*34)*(1-.3*u)+.015*sin(k*61+u*3),3.75-u*3.35 if 0 else 3.72-u*2.35))
            me=D.meshes.new('cu');me.from_pydata(V,[],[(j*NX+i,j*NX+i+1,(j+1)*NX+i+1,(j+1)*NX+i) for j in range(NZ-1) for i in range(NX-1)]);add(D.objects.new('curtain',me),cur)
        br=mat('brass2','#c9963f',.25,1);cyl('rod',.025,.025,2.75,br,(WX,Y-.17,3.76),None,(0,pi/2,0),24)
        for q in(-1,1):ball('rb',.055,br,(WX+q*1.4,Y-.17,3.76))
        # radiator
        s.rm=mat('rad','#f2f2ef',.28,coat=.4)
        for i in range(11):box('rib',(.105,.13,.92),s.rm,(WX-.62+i*.124,Y-.17,.72),.045,seg=5)
        for z in(.33,1.11):cyl('rp',.03,.03,1.4,s.rm,(WX,Y-.17,z),None,(0,pi/2,0),16)
        cyl('rv',.02,.02,.5,mat('cu2','#c8743f',.25,1),(WX-.78,Y-.17,.12),None,(0,0,0),16)
        # door + picture
        box('df',(1.25,.10,2.65),trim,(-1.42,Y-.02,1.32),.02);box('d',(1.03,.12,2.5),wd,(-1.42,Y-.04,1.25),.015)
        for z,h in((.62,.85),(1.75,1.1)):box('dp',(.74,.05,h),wd,(-1.42,Y-.105,z),.022)
        ball('kn',.045,br,(-1.0,Y-.17,1.15));box('pf',(.8,.05,.62),wd,(-1.42,Y-.04,3.25),.015);box('pp',(.64,.03,.46),mat('pp','#d8e4d8',.6),(-1.42,Y-.06,3.25),.002);ball('ps',(.05,.01,.05),mat('ps','#f0a83a',.6),(-1.27,Y-.078,3.35));ball('ph',(.26,.01,.13),mat('ph','#6b9a63',.7),(-1.5,Y-.077,3.08))
        # rug
        rg_=mat('rug','#b23a2a',.95,bump=(160,.9));cr=mat('rugc','#ecd9b4',.95,bump=(160,.9))
        for r,z,m in((1.75,.012,rg_),(1.55,.018,cr),(1.42,.024,rg_)):
            o=cyl('rug',r,r,.02,m,(0,-.05,z),None,seg=96,bev=.006);o.scale=(1,.82,1)
        # armchair
        ch=mat('sofa','#3f6b66',.8,bump=(140,.35));A=D.objects.new('ch',None);SC.collection.objects.link(A);A.location=(2.05,.75,0);A.rotation_euler=(0,0,math.radians(-38))
        box('seat',(.85,.8,.26),ch,(0,-.03,.42),.09,A,seg=6);box('bk',(1.0,.26,1.0),ch,(0,.42,.72),.12,A,(math.radians(-8),0,0),6)
        for q in(-1,1):box('ar',(.22,.86,.62),ch,(q*.51,0,.42),.10,A,seg=6);[cyl('lg',.025,.035,.16,wd,(q*.45,y,.07),A,seg=12) for y in(-.35,.4)]
        box('cus',(.5,.16,.42),mat('cus','#e0a23c',.85,bump=(150,.4)),(0,.2,.74),.075,A,(math.radians(-16),0,.1),6)
        # plant
        P=D.objects.new('pl',None);SC.collection.objects.link(P);P.location=(-1.02,.55,0);cyl('pot',.15,.21,.36,mat('pot','#c9653a',.6,bump=(40,.2)),(0,0,.18),P,bev=.015);cyl('soil',.19,.19,.02,mat('soil','#2a1a10',1),(0,0,.355),P)
        s.lv=[];lm=mat('leaf','#2f7a3c',.35,coat=.3,sss=.1);random.seed(7)
        for i in range(17):
            K=11;me=D.meshes.new('lf');me.from_pydata([(0,0,0)]*(3*K),[],[(3*j+a,3*j+a+1,3*j+a+4,3*j+a+3) for j in range(K-1) for a in(0,1)]);s.lv.append((add(D.objects.new('leaf',me),lm,P),i*2.4,random.uniform(.55,.95),random.uniform(.25,.6)))
        # pendant
        cyl('cord',.008,.008,.7,mat('cord','#222222',.5),(-.35,.5,4.25),seg=8);cyl('shade',.34,.12,.30,mat('shade','#d9622a',.45,coat=.3),(-.35,.5,3.78));s.bulb=mat('bulb','#ffffff',.4,em=.01,emc='#ffd9a0');ball('bulb',.10,s.bulb,(-.35,.5,3.66))
        # lights
        s.moon=light('AREA','moonin',0,(.45,.62,1),(WX,1.75,WZ),(1.4,1.6),(math.radians(-62),0,0));s.moon.visible_camera=False
        s.fill=light('AREA','fill',0,(.4,.55,1),(-1.6,-4.6,3.4),(3,3));look_at(s.fill,(-1.6,-4.6,3.4),(0,0,1))
        s.wk=light('AREA','warmkey',0,(1,.82,.60),(1.7,-3.4,3.9),(2.2,2.2));look_at(s.wk,(1.7,-3.4,3.9),(0,0,.8))
        s.wc=light('AREA','warmceil',0,(1,.85,.66),(.2,.0,4.4),(3.4,3.4));s.pn=light('POINT','pend',0,(1,.72,.42),(-.35,.4,3.45),.12)
        # floating dust/snow specks
    def warm(s,t,w):
        s.fr.inputs[1].default_value=1-w;s.moon.data.energy=lp(150,12,w);s.fill.data.energy=lp(75,8,w);s.wk.data.energy=150*w;s.wc.data.energy=95*w;s.pn.data.energy=38*w
        s.bulb.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=.02+9*w
        p=s.rm.node_tree.nodes['Principled BSDF'].inputs;p['Emission Color'].default_value=(1,.25,.05,1);p['Emission Strength'].default_value=.10*w
        for o,a,L,le in s.lv:
            V=[];K=11;dr=1-ss(.2,1,w)
            for j in range(K):
                u=j/(K-1);out=(.10+.42*le+.25*dr)*u**1.2*L*1.3;z=.34+L*(u-u*u*(.42+.85*dr))+.004*sin(t*2+a);wd=.034*sin(pi*min(1,u*.93+.07))**.7+.001
                for q in(-1,0,1):V+=[cos(a)*out-sin(a)*wd*q,sin(a)*out+cos(a)*wd*q,z+(.012 if q else 0)]
            o.data.vertices.foreach_set('co',V);o.data.update()
        s.sn.pose(t)
    def pose2(s,t):
        s.warm(t+5,0);k=ss(0,5,t);lx=sin(ss(.4,1.4,t)*pi/2)-2*ss(2,2.9,t)+ss(3.5,4.3,t)
        s.h.pose(t,(-.45,.1,.035),.10+lx*.10,hands={q:(q*.23,-.42,.66) for q in(-1,1)},elb={q:(q*.74,-.16,.60) for q in(-1,1)},flame=.72,fire=26,temp=5,look=(lx,.35),mouth=-.5,sad=1,shiver=1)
        look_at(CAM,(lp(.25,-.25,k),lp(-7.0,-4.9,k),lp(1.6,1.45,k)),(lp(-.20,-.42,k),.1,lp(1.22,1.02,k)));s.cam()
    def cam(s,f=2.4):CAM.data.lens=76;CAM.data.dof.focus_distance=(Vector(s.h.root.location)+Vector((0,-.3,.9))-CAM.location).length;CAM.data.dof.aperture_fstop=f
    def pose3(s,t):
        w=ss(1.2,3.6,t);s.warm(t+10,w);op=back((t-1)/.55) if t>1 else 0;an=ss(.3,.9,t)*(1-ss(.95,1.15,t));a=lp(-.42,.42,ss(0,5,t))
        q0=lambda q:(lp(q*.23,q*.98,op),lp(-.42,-.20,op),lp(.66,1.12,op)+.02*sin(t*5+q));e0=lambda q:(lp(q*.74,q*.76,op),lp(-.16,-.05,op),lp(.60,.86,op))
        s.h.pose(t,(0,0,.035-an*0),a*.35,hands={q:q0(q) for q in(-1,1)},elb={q:e0(q) for q in(-1,1)},flame=lp(.72-.18*an,1.5,op)-.35*ss(3.4,4.8,t)*(op>0),fire=26+110*max(0,op)-70*ss(2,4.4,t),temp=lp(5,24,w),look=(0,.1),mouth=lp(.1,1,op),sad=1-ss(1,1.3,t),shiver=1-ss(.3,1,t),blink=1 if .45<t<1.05 else None)
        look_at(CAM,(sin(a)*6.0,-cos(a)*6.0,1.55),(0,0,1.22));s.cam()
    def pose4(s,t):
        s.warm(t+15,1);k=ss(0,4.7,t);hop=.12*sin((t-.2)/.7*pi) if .2<t<.9 else 0;wv=sin(t*8.5)
        s.h.pose(t,(0,0,.035+hop),0,hands={1:(.86+.13*wv,-.22,1.34),-1:(-.64,-.10,.52)},elb={1:(.80,-.08,.98),-1:(-.70,.02,.68)},flame=1.05,fire=50,temp=24,look=(0,.1),mouth=1,happy=1.1<t<3.0,tilt=.02+.02*sin(t*4.2))
        look_at(CAM,(lp(.30,.05,k),lp(-4.6,-7.0,k),lp(1.25,1.65,k)),(0,0,lp(1.0,1.42,k)));s.cam()
if __name__=='__main__':
    out=sys.argv[1];FPS=24;fr=[int(round(float(v)*FPS)) for v in sys.argv[2].split(',')] if sys.argv[2]!='all' else None
    order=[(0,Outside,['pose']),(1,Room,['pose2','pose3','pose4'])]
    for g,cls,ps in order:
        base=0 if g==0 else 120;F=[f for f in(fr if fr else range(base,base+120*len(ps))) if base<=f<base+120*len(ps) and(fr or not os.path.exists(f'{out}/{f:04d}.jpg'))]
        if not F:continue
        init();S=cls()
        for f in F:
            t0=time.time();getattr(S,ps[(f-base)//120])((f-base)%120/FPS);tp=time.time()-t0;SC.render.filepath=f'{out}/tmp_{g}.jpg';bpy.ops.render.render(write_still=True);os.replace(f'{out}/tmp_{g}.jpg',f'{out}/{f:04d}.jpg');print('FRAME',f,round(time.time()-t0,1),round(tp,2),flush=True)
