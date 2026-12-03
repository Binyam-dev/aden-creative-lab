"""Topology checks on indexed meshes and float32 STL-equivalent geometry."""
from collections import Counter
import numpy as np

def validate_mesh(m):
 v=np.asarray(m['v'],dtype=np.float32).astype(np.float64); f=np.asarray(m['f'],dtype=np.int64)
 if v.ndim!=2 or v.shape[1]!=3 or f.ndim!=2 or f.shape[1]!=3 or not len(f) or not np.isfinite(v).all() or f.min()<0 or f.max()>=len(v):raise ValueError('Invalid mesh arrays.')
 # Weld vertices exactly as an STL reader would after float32 conversion.
 v,idx=np.unique(v,axis=0,return_inverse=True); f=idx[f]; t=v[f]
 if np.any(np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)<=1e-12):raise ValueError('Degenerate mesh triangle.')
 edges=Counter(); directed=Counter()
 for a,b,c in f:
  for x,y in ((a,b),(b,c),(c,a)):edges[tuple(sorted((x,y)))]+=1;directed[x,y]+=1
 if any(n!=2 for n in edges.values()) or any(n!=directed[y,x] for (x,y),n in directed.items()):raise ValueError('Mesh is not closed and consistently oriented.')
 volume=float(np.einsum('ij,ij->i',t[:,0],np.cross(t[:,1],t[:,2])).sum()/6)
 if not volume>0:raise ValueError('Mesh volume is not positive.')
 return {'triangles':len(f),'volume_mm3':round(volume,2),'bounds_mm':np.round(v.max(axis=0)-v.min(axis=0),3).tolist(),'closed_edges':True,'consistent_orientation':True}

def report(base,g,b,r,parts,union):
 if not base.is_valid or not g.is_valid or not base.covers(g):raise ValueError('Invalid planar geometry.')
 results=[validate_mesh(x) for x in [union,*parts]]
 expected=base.area*b+g.area*r
 if abs(results[0]['volume_mm3']-expected)>max(.05,expected*.0001):raise ValueError('Mesh volume does not match source geometry.')
 warnings=['Inspect slicer toolpaths, material adhesion, wall thickness and actual filament mapping before printing. Not safety-certified.']
 if not g.buffer(-.2).buffer(.2).covers(g):warnings.append('Relief may include details narrower than a 0.4 mm nozzle; inspect in slicer.')
 return {'passed':True,'union':results[0],'material_bodies':results[1:],'warnings':warnings}
