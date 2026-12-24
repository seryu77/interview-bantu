# Render ruang interview untuk draf landing. Pakai: uv run --no-project --python 3.12 --with mitsuba python room.py out.png W H SPP
import sys,numpy as np,mitsuba as mi
mi.set_variant("scalar_rgb"); from mitsuba import ScalarTransform4f as X
out,W,H,spp=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4])
rgb=lambda h:{"type":"rgb","value":[((int(h[i:i+2],16)/255+.055)/1.055)**2.4 for i in(0,2,4)]}
dif=lambda h:{"type":"twosided","b":{"type":"diffuse","reflectance":rgb(h)}}
pla=lambda h,a=.25:{"type":"roughplastic","diffuse_reflectance":rgb(h),"alpha":a}
sc={"type":"scene","integrator":{"type":"path","max_depth":7},
"sensor":{"type":"perspective","fov":32,"fov_axis":"x","to_world":X().look_at([-.15,1.9,18.5],[-.15,2.25,0],[0,1,0]),"film":{"type":"hdrfilm","width":W,"height":H,"rfilter":{"type":"gaussian"}},"sampler":{"type":"multijitter","sample_count":spp}},
"sky":{"type":"constant","radiance":{"type":"rgb","value":[.50,.57,.62]}},
"sun":{"type":"directional","direction":[.80,-.52,-.62],"irradiance":{"type":"rgb","value":[7.4,5.7,3.9]}}}
def rbox(n,sz,p,mat,r=.05,T=X(),k=9):
    sz=np.array(sz)/2;V=[];F=[]
    # grid rapat di tepi supaya lengkungnya halus
    u=np.concatenate([np.linspace(-1,-.999,1),-1+np.linspace(0,1,k)*0]);
    for ax in range(3):
        for sg in(-1,1):
            a,b=[i for i in range(3) if i!=ax]
            def line(h): e=h-r;t=np.tan(np.linspace(-np.pi/4,0,k))*r;return np.concatenate([-e+t,(e-t[::-1])])
            A,B=line(sz[a]),line(sz[b]);base=len(V)
            for i in A:
                for j in B:
                    q=np.zeros(3);q[ax]=sg*sz[ax];q[a]=i;q[b]=j
                    c=np.clip(q,-(sz-r),sz-r);d=q-c;V.append(c+d/np.linalg.norm(d)*r)
            m=len(B)
            for i in range(len(A)-1):
                for j in range(m-1):
                    s=base+i*m+j;t=[(s,s+m,s+1),(s+1,s+m,s+m+1)];F+=t if (sg>0)==(ax!=1) else [(x,z,y) for x,y,z in t]
    f=f"/tmp/claude-1000/s/695940600541/scratchpad/{n}.obj"
    with open(f,"w") as o:
        for v in V:o.write("v %f %f %f\n"%tuple(v))
        for q in F:o.write("f %d %d %d\n"%tuple(i+1 for i in q))
    sc[n]={"type":"obj","filename":f,"to_world":T@X().translate(p),"bsdf":{"type":"twosided","b":mat} if mat["type"]!="twosided" else mat}
def box(n,sz,p,mat): sc[n]={"type":"cube","to_world":X().translate(p).scale([i/2 for i in sz]),"bsdf":mat}
def cyl(n,a,b,r,mat): sc[n]={"type":"cylinder","p0":a,"p1":b,"radius":r,"bsdf":{"type":"twosided","b":mat}}
box("wall",[40,14,.2],[0,7,-3],dif("c3c8bd"));box("floor",[40,.2,30],[0,-.1,6],pla("8d8372",.35))
box("skirt",[40,.2,.05],[0,.1,-2.87],dif("d3d6cd"))
black=pla("2a211b",.3)
def chair(n,x,d,col):
    T=X().translate([x,0,0]).scale([d,1,1]);m=dif(col)
    rbox(n+"s",[1.02,.17,.98],[0,.92,0],m,.07,T);rbox(n+"b",[.15,1.02,.98],[0,0,0],m,.07,T@X().translate([-.56,1.56,0]).rotate([0,0,1],8))
    for i,(a,z) in enumerate([(-.42,-.4),(-.42,.4),(.42,-.4),(.42,.4)]): cyl(f"{n}l{i}",[x+d*a*.9,.86,z*.9],[x+d*a*1.12,0,z*1.12],.026,black)
    cyl(n+"p1",[x-d*.46,.9,-.3],[x-d*.55,1.2,-.3],.022,black);cyl(n+"p2",[x-d*.46,.9,.3],[x-d*.55,1.2,.3],.022,black)
chair("c1",-.35,1,"1d3b34");chair("c2",4.15,-1,"6d2a20")
rbox("top",[1.7,.075,1.4],[1.9,1.36,0],pla("6a432b",.2),.03);cyl("leg",[1.9,0,0],[1.9,1.34,0],.05,black);cyl("base",[1.9,0,0],[1.9,.035,0],.46,black);sc["based"]={"type":"disk","to_world":X().translate([1.9,.036,0]).rotate([1,0,0],-90).scale(.46),"bsdf":{"type":"twosided","b":black}}
box("paper",[.46,.012,.64],[1.62,1.405,.1],dif("f4f2ea"));cyl("cup",[2.4,1.4,-.1],[2.4,1.6,-.1],.075,pla("e8ece9",.1))
# dinding berjendela di sisi kiri, di luar bingkai kamera
def pane(n,y0,y1,z0,z1): box(n,[.12,y1-y0,z1-z0],[-8.2,(y0+y1)/2,(z0+z1)/2],dif("b9beb3"))
Z0,Z1,Y0,Y1=2.6,7.6,3.4,8.6
pane("w1",0,Y0,-3,14);pane("w2",Y1,14,-3,14);pane("w3",Y0,Y1,-3,Z0);pane("w4",Y0,Y1,Z1,14)
zm=(Z0+Z1)/2;pane("w5",Y0,Y1,zm-.09,zm+.09);pane("w6",(Y0+Y1)/2+.5,(Y0+Y1)/2+.64,Z0,Z1)
im=mi.render(mi.load_dict(sc));b=mi.Bitmap(im)
a=np.array(im)[...,:3]*1.05;a=(a*(2.51*a+.03))/(a*(2.43*a+.59)+.14)
mi.util.write_bitmap(out,mi.TensorXf(np.clip(a,0,1).astype(np.float32)),write_async=False)
