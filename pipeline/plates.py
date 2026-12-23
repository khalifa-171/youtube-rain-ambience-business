"""Original Blender/Cycles still plates. usage: plates.py city|sill|attic W H out_prefix [samples]"""
import bpy,sys,math,random
kind,W,H,out=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]; S=int(sys.argv[5]) if len(sys.argv)>5 else 96
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; R=random.Random(11)
sc.render.engine='CYCLES'; c=sc.cycles; c.samples=S; c.use_denoising=True; c.max_bounces=6; c.sample_clamp_indirect=4
sc.render.resolution_x=W; sc.render.resolution_y=H; sc.view_settings.view_transform='AgX'; sc.render.image_settings.file_format='PNG'
wd=bpy.data.worlds.new('w'); sc.world=wd; wd.use_nodes=True
def bg(col,s): n=wd.node_tree.nodes['Background']; n.inputs[0].default_value=(*col,1); n.inputs[1].default_value=s
def mat(name,col=(.5,.5,.5),rough=.6,metal=0,emit=None,es=0,trans=0,bump=None,wood=False):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    b.inputs['Transmission Weight'].default_value=trans
    if emit: b.inputs['Emission Color'].default_value=(*emit,1); b.inputs['Emission Strength'].default_value=es
    if wood or bump:
        tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); n=nt.nodes.new('ShaderNodeTexNoise')
        mp.inputs['Scale'].default_value=((22,1.2,22) if wood=='y' else (1.2,22,22)) if wood else (bump,)*3; n.inputs['Detail'].default_value=8; n.inputs['Scale'].default_value=2 if wood else 1
        nt.links.new(tc.outputs['Object'],mp.inputs[0]); nt.links.new(mp.outputs[0],n.inputs['Vector'])
        bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.25; bp.inputs['Distance'].default_value=.01
        nt.links.new(n.outputs[0],bp.inputs['Height']); nt.links.new(bp.outputs[0],b.inputs['Normal'])
        if wood:
            r=nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.3; r.color_ramp.elements[1].position=.72
            r.color_ramp.elements[0].color=(*[x*.35 for x in col],1); r.color_ramp.elements[1].color=(*col,1)
            nt.links.new(n.outputs[0],r.inputs[0]); nt.links.new(r.outputs[0],b.inputs['Base Color'])
    return m
def box(loc,dim,m,bev=.004,rot=(0,0,0)):
    X,Y,Z=[q/2 for q in dim]; v=[(x,y,z) for x in(-X,X) for y in(-Y,Y) for z in(-Z,Z)]
    me=bpy.data.meshes.new('b'); me.from_pydata(v,[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)])
    o=bpy.data.objects.new('b',me); o.location=loc; o.rotation_euler=rot; sc.collection.objects.link(o); me.materials.append(m)
    if bev: x=o.modifiers.new('b','BEVEL'); x.width=bev; x.segments=3
    return o
def lathe(prof,loc,m,seg=72):
    v=[];f=[]
    for r,z in prof:
        for i in range(seg): a=2*math.pi*i/seg; v.append((r*math.cos(a),r*math.sin(a),z))
    for j in range(len(prof)-1):
        for i in range(seg): k=(i+1)%seg; f.append((j*seg+i,j*seg+k,(j+1)*seg+k,(j+1)*seg+i))
    me=bpy.data.meshes.new('l'); me.from_pydata(v,[],f); o=bpy.data.objects.new('l',me); o.location=loc; sc.collection.objects.link(o)
    for p in me.polygons: p.use_smooth=True
    me.materials.append(m); return o
def light(t,loc,e,col,size=.3,rot=(0,0,0)):
    l=bpy.data.lights.new('l',t); l.energy=e; l.color=col
    if t=='AREA': l.size=size
    else: l.shadow_soft_size=size
    o=bpy.data.objects.new('l',l); o.location=loc; o.rotation_euler=rot; sc.collection.objects.link(o)
def cam(loc,look,lens,fst=None,foc=None):
    d=bpy.data.cameras.new('c'); o=bpy.data.objects.new('c',d); sc.collection.objects.link(o); sc.camera=o; o.location=loc
    from mathutils import Vector
    o.rotation_euler=(Vector(look)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); d.lens=lens; d.sensor_fit='VERTICAL' if H>W else 'HORIZONTAL'; d.sensor_height=36; d.sensor_width=36
    if fst: d.dof.use_dof=True; d.dof.aperture_fstop=fst; d.dof.focus_distance=foc
def render(p): sc.render.filepath=p; bpy.ops.render.render(write_still=True)
if kind=='city':
    bg((.012,.018,.035),1)
    pal=[(1,.62,.28),(1,.75,.45),(.75,.85,1),(1,.5,.2)]; dim=1 if H>W else .24 # widescreen is for long night videos: softer, richer lights
    if H<=W: pal=[(1,.40,.11),(1,.52,.20),(.26,.48,1),(1,.28,.07)]
    def shop(col,es): # brighter towards the ceiling, like a lit room behind glass
        m=mat('s',(0,0,0),1,emit=col,es=es)
        if H<=W:
            nt=m.node_tree; tc=nt.nodes.new('ShaderNodeTexCoord'); sp=nt.nodes.new('ShaderNodeSeparateXYZ'); mr=nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value=es*.35; mr.inputs['To Max'].default_value=es*1.5
            nt.links.new(tc.outputs['Generated'],sp.inputs[0]); nt.links.new(sp.outputs['Z'],mr.inputs['Value']); nt.links.new(mr.outputs[0],nt.nodes['Principled BSDF'].inputs['Emission Strength'])
        return m
    walls=[mat('w%d'%i,(.03+.02*i,.03+.018*i,.04+.018*i),.8,bump=9) for i in range(3)]
    lit=[mat('L%d'%i,(0,0,0),1,emit=p,es=(1.6+i*.5)*dim) for i,p in enumerate(pal)]; dark=mat('dk',(.01,.012,.02),.15)
    for side in (-1,1):
        y=2
        while y<120:
            d=R.uniform(6,11); h=R.uniform(9,24); setb=R.uniform(0,.9); x=side*(4.6+setb+3)
            box((x,y+d/2,h/2),(6,d-.25,h),R.choice(walls),.05)
            fx=side*(4.6+setb)-side*.02
            zz=4.2
            while zz<h-1.4:
                yy=y+1.1
                while yy<y+d-1:
                    box((fx,yy,zz),(.1,.95,1.5),R.choice(lit) if R.random()<.33 else dark,.02); box((fx-side*.08,yy,zz-.82),(.2,1.1,.09),walls[2],0)
                    yy+=1.75
                zz+=2.7
            # shopfront + awning
            if R.random()<.8: box((fx,y+d/2,1.45),(.08,d-2,2.1),shop(R.choice(pal),R.uniform(1.5,4)*dim),.02)
            for k in range(3): box((fx-side*.05,y+1+(d-2)*(k+.5)/3,1.45),(.12,.09,2.2),walls[0],0)
            box((fx-side*.55,y+d/2,2.85),(1.2,d-1.6,.08),mat('a',(.12,.02,.03),.7),.02,(0,side*.25,0))
            # vertical neon blade signs (abstract bars, no lettering)
            if R.random()<.75:
                nc=R.choice([(1,.05,.25),(.05,.7,1),(1,.15,.6),(.1,1,.6),(1,.4,.05)]); zc=R.uniform(4.5,8); yy=y+R.uniform(1,d-1)
                box((fx-side*.75,yy,zc),(1.0,.16,R.uniform(2,3.6)),walls[0],.03); nm=mat('n',(0,0,0),1,emit=nc,es=11)
                for k in range(3): box((fx-side*(.45+.3*k),yy-.1,zc),(.07,.05,1.7-.3*k),nm,.01)
            y+=d
    pole=mat('p',(.02,.02,.022),.4,.8); lamp=mat('lm',(0,0,0),1,emit=(1,.7,.38),es=45)
    for i,y in enumerate(range(9,110,13)):
        s=-1 if i%2 else 1; box((s*3.7,y,2.6),(.1,.1,5.2),pole,.01); box((s*3.2,y,5.2),(1.1,.08,.08),pole,.01); box((s*2.7,y,5.1),(.5,.24,.07),lamp,.02)
        light('POINT',(s*2.7,y,4.8),260,(1,.68,.36),.2)
    fl=mat('floor',(.004,.005,.007),.03); fl.node_tree.nodes['Principled BSDF'].inputs['IOR'].default_value=2.4
    box((0,60,-.05),(60,160,.1),fl,0)
    cam((.5,-5,1.15),(.1,30,3.4 if H>W else 2.6),24 if H>W else 26); render(out+'.png')
    # depth pass -> fog in post (fast), mirrored for the wet road
    for m in bpy.data.materials:
        nt=m.node_tree; nt.nodes.clear(); cd=nt.nodes.new('ShaderNodeCameraData'); mu=nt.nodes.new('ShaderNodeMath'); mu.operation='MULTIPLY'; mu.inputs[1].default_value=1/120
        e=nt.nodes.new('ShaderNodeEmission'); o=nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(cd.outputs['View Distance'],mu.inputs[0]); nt.links.new(mu.outputs[0],e.inputs[0]); nt.links.new(e.outputs[0],o.inputs[0])
        if m==fl: # road keeps blue=1 so it can be separated from walls
            cc=nt.nodes.new('ShaderNodeCombineColor'); cc.inputs[2].default_value=1; nt.links.new(mu.outputs[0],cc.inputs[0]); nt.links.new(mu.outputs[0],cc.inputs[1]); nt.links.new(cc.outputs[0],e.inputs[0])
    for o in list(bpy.data.objects):
        if o.type=='LIGHT': bpy.data.objects.remove(o)
    bg((1,1,1),1); sc.view_settings.view_transform='Raw'; c.samples=16; c.use_denoising=False; render(out+'_z.png')
    import cv2,numpy as np
    im=cv2.imread(out+'.png').astype(np.float32)/255; zz=cv2.imread(out+'_z.png').astype(np.float32)/255; cv2.imwrite(out+'_floor.png',np.clip((zz[...,0]-zz[...,2])*20*255,0,255).astype(np.uint8)); z=zz[...,2]*120; hr=int(H*(.5+(3.4-1.15 if H>W else 2.6-1.15)/35*(24/36 if H>W else 26/36*W/H)))
    k=H-hr; up=z[:hr][::-1]; up=np.concatenate([up,up[-1:].repeat(max(0,k-hr),0)])[:k]; z[hr:]=up; f=1-np.exp(-np.maximum(z-6,0)*.024)
    y=np.abs(np.arange(H)-hr)[:,None]/H; glow=np.exp(-(y/.13)**1.3); col=np.array((.135,.095,.085),np.float32)*(.55+.5*glow[...,None])+np.array((.10,.17,.24),np.float32)*glow[...,None]*.9
    halo=cv2.GaussianBlur(cv2.resize(np.clip(im-.45,0,1),(W//4,H//4)),(0,0),W/4*.03); halo=cv2.resize(halo,(W,H)); im=im*(1-f[...,None]*.82)+col*f[...,None]*.82+halo*.55
    cv2.imwrite(out+'.png',np.clip(im*255,0,255).astype(np.uint8))
elif kind=='attic': # lying in bed under a 45 degree roof, skylight above; pane black, mask and pane corners saved separately
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view
    V=H>W; A=math.sqrt(.5); bg((.02,.035,.07),.35); D0=3.45; th=-math.pi/4   # roof plane: y+z=D0
    P=lambda x,s_,n=0:(x,1.42-s_*A+n*A,D0-1.42+s_*A+n*A)                      # x across, s_ up the slope, n outwards
    def sb(x,s_,n,dx,ds,dn,m,bev=.004): return box(P(x,s_,n),(dx,ds,dn),m,bev,(th,0,0))
    pine=[mat('pine%d'%i,(.36*k,.20*k,.10*k),.55,wood=True) for i,k in enumerate((1,.88,.76))]; beam=mat('beam',(.17,.085,.042),.6,wood=True); frame=mat('fr',(.42,.27,.15),.45,wood=True); fry=mat('fry',(.42,.27,.15),.45,wood='y'); beam2=mat('beam2',(.17,.085,.042),.6,wood='y')
    wall=mat('wall',(.33,.27,.21),.9,bump=60); pane=mat('pane',(0,0,0),1); dark=mat('dk',(.02,.02,.022),.5)
    pw,ph,ps=(1.34,1.86,.30) if V else (2.5,1.42,.12); bw=.145; s0=-1.18; i=0; hx=2.9
    while s0+i*bw<3.2: # tongue and groove boards, cut round the opening
        s_=s0+i*bw+bw/2; m=pine[R.randrange(3)]; e=pw/2+.05
        lo,hi=ps-ph/2-.05,ps+ph/2+.05; a,b=s_-bw/2,s_+bw/2
        for u,v in ((a,min(b,lo)),(max(a,hi),b)): # part of a board that runs past the opening edge
            if .004<v-u<bw-.004: sb(0,(u+v)/2,.01,2*e,v-u,.02,m,0)
        if a<hi and b>lo: [sb(k*(e+(hx-e)/2),s_,.01,hx-e,bw-.004,.02,m,.004) for k in(-1,1)]
        else: sb(0,s_,.01,2*hx,bw-.004,.02,m,.004)
        i+=1
    d=.20 # deep reveal, then sash and pane
    for k in(-1,1): sb(k*(pw/2+.035),ps,d/2-.01,.07,ph+.14,d,fry,.006); sb(0,ps+k*(ph/2+.035),d/2-.01,pw,.07,d,frame,.006)
    for k in(-1,1): sb(k*(pw/2+.05),ps,-.012,.13,ph+.26,.024,fry,.006); sb(0,ps+k*(ph/2+.05),-.012,pw,.13,.024,frame,.006)
    for k in(-1,1): sb(k*(pw/2-.02),ps,d-.035,.045,ph,.04,dark,.004); sb(0,ps+k*(ph/2-.02),d-.035,pw,.045,.04,dark,.004)
    if not V: sb(0,ps,d/2+.02,.075,ph,d-.02,fry,.006)
    sb(0,ps,d,pw,ph,.006,pane,0)
    for x in ((-1.02,1.02,-2.1,2.1) if V else (-1.62,1.62,-2.5,2.5)): sb(x,1,-.06,.11,5,.13,beam2,.008)
    kz=1.25; ky=D0-kz; box((0,ky+.05,kz/2),(2*hx,.1,kz+.1),wall,0); box((0,ky-.03,kz-.03),(2*hx,.06,.09),beam,.006)
    for k in(-1,1): box((k*hx,.5,1.8),(.1,5,4),wall,0)
    sz=.80 if V else .92; box((0,ky-.13,sz-.02),(2*hx,.26,.04),frame,.008)             # shelf along the low wall
    lx=.40 if V else 1.15; shade=mat('sh',(.9,.7,.45),.8,emit=(1,.50,.18),es=1.25); cer=mat('cer',(.30,.36,.36),.35)
    lathe([(0,0),(.05,0),(.062,.02),(.055,.07),(.02,.105),(.012,.13)],(lx,ky-.13,sz),cer); lathe([(.088,.115),(.062,.25)],(lx,ky-.13,sz),shade)
    light('POINT',(lx,ky-.13,sz+.19),7,(1,.55,.24),.05)
    x=-.52 if V else -1.25
    for q in range(8 if V else 13): # books, one leaning
        w=R.uniform(.02,.042); hh=R.uniform(.15,.225); cl=R.choice([(.20,.055,.04),(.05,.11,.13),(.36,.26,.13),(.09,.10,.06),(.30,.13,.05),(.45,.40,.32)]); box((x+w/2,ky-.12,sz+hh/2),(w,.15,hh),mat('bk%d'%q,cl,.7,bump=90),.003); x+=w+.002
    box((x+.045,ky-.12,sz+.096),(.026,.15,.20),mat('bkl',(.16,.07,.05),.7),.003,(0,.30,0))
    pot=mat('pot',(.40,.19,.10),.8); leaf=mat('leaf',(.05,.13,.05),.5); px=.02 if V else .55; lathe([(0,0),(.042,0),(.055,.085),(.05,.085),(.046,.07),(0,.07)],(px,ky-.13,sz),pot)
    for q in range(34): # small leafy plant
        a=R.uniform(0,6.28); r=R.uniform(.02,.085); zz=sz+.09+R.uniform(0,.10)-r*.25; o=box((px+r*math.cos(a),ky-.13+r*math.sin(a)*.8,zz),(.052,.026,.002),leaf,0,(R.uniform(-.5,.5),R.uniform(-.7,.5),a))
    bulb=mat('bulb',(1,.7,.4),.4,emit=(1,.56,.20),es=26); wire=mat('wire',(.03,.03,.025),.6); xs=(-1.02,-.0,1.02) if V else (-1.62,-.54,.54,1.62); sl=ps-ph/2-.20
    for a,b in zip(xs[:-1],xs[1:]): # fairy lights draped below the skylight
        pr=None
        for q in range(25):
            u=q/24; pt=Vector(P(a+(b-a)*u,sl-.0,-.05)); pt.z-=.16*4*u*(1-u); pt.y-=.02
            if pr is not None: dd=pt-pr; o=box(tuple((pt+pr)/2),(.0035,.0035,dd.length),wire,0); o.rotation_euler=dd.to_track_quat('Z','Y').to_euler()
            if q%4==2: bpy.ops.mesh.primitive_uv_sphere_add(radius=.0095,location=(pt.x,pt.y,pt.z-.012),segments=16,ring_count=8); bpy.context.object.data.materials.append(bulb)
            pr=pt
    light('AREA',P(0,ps,.1),7,(.42,.60,1),1.1,(math.radians(-45)+0,0,0)); light('AREA',(-1.2,-.8,1.2),9,(1,.58,.30),1.0,(math.radians(125),0,0))
    el=math.radians(39 if V else 35); cam((0,0,.6),(0,math.cos(el),.6+math.sin(el)),24 if V else 20)
    bpy.context.view_layer.update(); co=[]
    for a,b in((-1,1),(1,1),(1,-1),(-1,-1)): q=world_to_camera_view(sc,sc.camera,Vector(P(a*pw/2,ps+b*ph/2,d))); co.append([q.x,1-q.y])
    import json; json.dump({'corners':co,'aspect':pw/ph},open(out+'.json','w')); print('corners',co)
    render(out+'.png')
    for m in bpy.data.materials:
        if not m.use_nodes: continue
        m.node_tree.nodes.clear(); e=m.node_tree.nodes.new('ShaderNodeEmission'); o=m.node_tree.nodes.new('ShaderNodeOutputMaterial'); v=1 if m==pane else 0
        e.inputs[0].default_value=(v,v,v,1); m.node_tree.links.new(e.outputs[0],o.inputs[0])
    for o in list(bpy.data.objects):
        if o.type=='LIGHT': bpy.data.objects.remove(o)
    bg((0,0,0),0); sc.view_settings.view_transform='Raw'; c.samples=48; c.use_denoising=False; render(out+'_mask.png')
else: # windowsill, warm interior; pane is pure black here, mask rendered separately
    bg((.02,.03,.05),.5); wood=mat('wood',(.30,.15,.07),.38,wood=True); frame=mat('fr',(.20,.105,.055),.42,wood=True); wall=mat('wall',(.23,.17,.13),.9,bump=60)
    pane=mat('pane',(0,0,0),1); pw=1.7 if H>W else 3.0; ph=2.3 if H>W else 1.75
    P=box((0,.06,ph/2),(pw,.01,ph),pane,0)
    box((0,-.13,-.04),(pw+1.4,.52,.07),wood,.012); t=.075
    for s in (-1,1): box((s*(pw/2+t/2),0,ph/2),(t,.16,ph),frame,.008); box((s*(pw/2+t+.5),0,ph/2),(1,.1,ph+1.5),wall,0)
    box((0,0,ph+t/2),(pw+.2,.16,t),frame,.008); box((0,0,t/2-.01),(pw,.13,t),frame,.008); box((0,0,ph+1),(pw+3,.1,1.85),wall,0); box((0,0,-.7),(pw+3,.1,1.25),wall,0)
    n=1 if H>W else 2
    for k in range(n): box((-pw/2+pw*(k+1)/(n+1),.01,ph/2),(.045,.06,ph),frame,.006)
    box((0,.01,ph*.62),(pw,.06,.04),frame,.006)
    cer=mat('cer',(.62,.55,.46),.32); cof=mat('cof',(.035,.014,.006),.08)
    mx=-.30 if H>W else -.62; my=-.2
    lathe([(0,0),(.04,0),(.046,.004),(.05,.05),(.05,.112),(.0485,.115),(.046,.112),(.045,.02),(0,.016)],(mx,my,-.004),cer); lathe([(0,.094),(.0455,.094)],(mx,my,-.004),cof)
    bpy.ops.mesh.primitive_torus_add(major_radius=.03,minor_radius=.0075,location=(mx+.062,my,.056),rotation=(math.pi/2,0,.3),major_segments=48); h=bpy.context.object; h.data.materials.append(cer); bpy.ops.object.shade_smooth()
    z=0; bx=.36 if H>W else .75
    for i,(w,d,hh,col) in enumerate([(.30,.21,.042,(.10,.035,.03)),(.27,.19,.034,(.05,.09,.10)),(.25,.175,.028,(.33,.22,.10))]):
        ro=(0,0,R.uniform(-.2,.2)); box((bx,-.19,z+hh/2-.004),(w,d,hh),mat('bk',col,.65,bump=90),.004,ro); box((bx+.003,-.193,z+hh/2-.004),(w-.004,d+.001,hh-.01),mat('pg',(.62,.54,.42),.9),0,ro); z+=hh
    wax=mat('wax',(.85,.72,.52),.5,emit=(1,.42,.12),es=.22); cx=bx-.02
    lathe([(0,0),(.034,0),(.035,.075),(.031,.079),(.02,.073),(0,.072)],(cx,-.2,z-.004),wax); box((cx,-.2,z+.078),(.0018,.0018,.016),cof,0)
    fl=mat('fl',(0,0,0),1,emit=(1,.55,.17),es=42); lathe([(0,0),(.004,.004),(.0058,.012),(.004,.024),(.0014,.034),(0,.038)],(cx,-.2,z+.082),fl)
    light('POINT',(cx,-.2,z+.12),2.4,(1,.5,.18),.012); light('AREA',(-1.5,-1.7,1.7),15,(1,.62,.32),.7,(math.radians(60),0,math.radians(-42))); light('AREA',(0,.0,1.2),1.4,(.45,.62,1),1.2,(math.radians(-110),0,0))
    cam((.02,-2.05,.62) if H>W else (0,-2.3,.55),(.02,0,.60) if H>W else (0,0,.52),44 if H>W else 34,2.2,1.86)
    render(out+'.png')
    for m in bpy.data.materials:
        m.node_tree.nodes.clear(); e=m.node_tree.nodes.new('ShaderNodeEmission'); o=m.node_tree.nodes.new('ShaderNodeOutputMaterial'); v=1 if m==pane else 0
        e.inputs[0].default_value=(v,v,v,1); m.node_tree.links.new(e.outputs[0],o.inputs[0])
    for o in list(bpy.data.objects):
        if o.type=='LIGHT': bpy.data.objects.remove(o)
    bg((0,0,0),0); sc.view_settings.view_transform='Raw'; c.samples=48; c.use_denoising=False; render(out+'_mask.png')
