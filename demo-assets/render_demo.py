"""Render actual generated geometry into a silent demo reel using Pillow and ffmpeg."""
import json,subprocess,sys,math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root));import studio,library
out=root/'demo-assets';frames=out/'frames';frames.mkdir(exist_ok=True)
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'; f=lambda n,b=False:ImageFont.truetype(bold if b else font,n)
for idx,(key,(name,text)) in enumerate(library.TEMPLATES.items()):
 parts,union,colors,report=studio.checked_model(dict(template=key,text=text,width=160,height=90,base=3,**{'raise':1.5}));im=Image.new('RGB',(1280,720),'#f5f4ef');d=ImageDraw.Draw(im);d.text((68,55),'ADEN / CREATIVE LAB',font=f(22,True),fill='#14675c');d.text((68,104),name,font=f(38,True),fill='#182c3a');d.text((68,164),'Actual generated mesh  |  160 x 90 mm  |  Two material bodies',font=f(21),fill='#475b64');d.rounded_rectangle((65,215,1215,592),radius=24,fill='#dbe5dd');tris=[]
 for m,c in zip(parts,colors):
  v=np.array(m['v']);x=v[:,0]-80;y=v[:,1]-45;z=v[:,2];cy=math.cos(-.23);sy=math.sin(-.23);a=x*cy-y*sy;b=x*sy+y*cy;cp=.76;sp=math.sqrt(1-cp*cp);p=np.stack([640+a*5,410-(b*cp+z*sp)*3.9,b*sp-z*cp],axis=1);rgb=tuple(bytes.fromhex(c[1:]))
  for face in m['f']:
   q=p[face];cross=np.cross(q[1,:2]-q[0,:2],q[2,:2]-q[0,:2]);
   if cross>=0:continue
   vv=v[face];n=np.cross(vv[1]-vv[0],vv[2]-vv[0]);k=.65+.35*max(0,n[2]/(np.linalg.norm(n) or 1));tris.append((q[:,2].mean(),[tuple(t) for t in q[:,:2]],tuple(int(k*i) for i in rgb)))
 for _,q,c in sorted(tris,key=lambda t:-t[0]):d.polygon(q,fill=c,outline=c)
 d.text((68,626),f"{report['union']['triangles']:,} triangles  •  Closed mesh and consistent orientation verified",font=f(23),fill='#182c3a');d.text((68,667),'Digital prototype only; physical printing and toy safety not validated.',font=f(17),fill='#475b64');im.save(frames/f'{idx:02}.png')
subprocess.run(['ffmpeg','-y','-framerate','1/4','-i',str(frames/'%02d.png'),'-c:v','libx264','-vf','fps=24,format=yuv420p','-movflags','+faststart',str(out/'model-showcase.mp4')],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
