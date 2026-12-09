"""Images for the portfolio: flat board views, a 3D view and the full-chart split map."""
from pathlib import Path
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from shapely import affinity
import fidel

def _fill(ax, g, c, bg):
    for p in (g.geoms if hasattr(g, 'geoms') else [g]):
        if p.is_empty or p.geom_type != 'Polygon': continue
        ax.fill(*p.exterior.xy, color=c, lw=0)
        for i in p.interiors: ax.fill(*i.xy, color=bg, lw=0)

def flat(b, path, colors=fidel.DEFAULT_COLORS):
    W, H = b['size_mm']
    fig, ax = plt.subplots(figsize=(W / 25.4, H / 25.4)); ax.set_aspect('equal'); ax.axis('off')
    for n, c in zip(fidel.BODIES, colors):
        _fill(ax, b[n], c, colors[0] if n != 'plate' else 'white')
    fig.savefig(path, dpi=120, bbox_inches='tight', facecolor='white'); plt.close(fig)

def view3d(ms, path, colors=fidel.DEFAULT_COLORS, zx=4.0):
    """Shaded oblique view. Heights are exaggerated `zx` times so the 1.6 mm relief reads."""
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    from matplotlib.colors import to_rgb
    import numpy as np
    tris, cols = [], []
    light = np.array([-0.4, -0.5, 0.75]); light /= np.linalg.norm(light)
    for n, c in zip(fidel.BODIES, colors):
        v = np.array(ms[n]['v'], dtype=float); v[:, 2] *= zx; t = v[np.array(ms[n]['f'])]
        nrm = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); nrm /= np.linalg.norm(nrm, axis=1)[:, None] + 1e-12
        shade = 0.55 + 0.45 * np.clip(nrm @ light, 0, 1)
        tris.append(t); cols.append(np.clip(np.array(to_rgb(c))[None, :] * shade[:, None], 0, 1))
    fig = plt.figure(figsize=(9, 7)); ax = fig.add_subplot(projection='3d'); ax.computed_zorder = False
    # plate first, then all relief bodies in one depth-sorted collection on top of it
    ax.add_collection3d(Poly3DCollection(tris[0], facecolors=cols[0], edgecolors='none', zorder=1))
    ax.add_collection3d(Poly3DCollection(np.concatenate(tris[1:]), facecolors=np.concatenate(cols[1:]), edgecolors='none', zorder=2))
    tris = np.concatenate(tris)
    x0, y0 = tris[..., 0].min(), tris[..., 1].min(); x1, y1 = tris[..., 0].max(), tris[..., 1].max(); z1 = tris[..., 2].max()
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_zlim(0, z1); ax.set_box_aspect((x1 - x0, y1 - y0, z1))
    ax.view_init(elev=42, azim=-70); ax.axis('off')
    fig.savefig(path, dpi=110, bbox_inches='tight', facecolor='white'); plt.close(fig)

def chart(path):
    font = fidel.Font(fidel._first(fidel.ETHIOPIC_CANDIDATES, 'Noto Sans Ethiopic')); scale = 22.0 / font.upm * 1.4
    cols = 3; per = (len(fidel.ROWS) + cols - 1) // cols
    fig, ax = plt.subplots(figsize=(18, 9)); ax.set_aspect('equal'); ax.axis('off')
    for ri, (base, _) in enumerate(fidel.ROWS):
        block, r = divmod(ri, per)
        for k in range(7):
            s = fidel.split_vowel(font, chr(base), chr(base + k), k + 1, scale)
            g = s.body if s.mark is None else s.body.union(s.mark)
            x0, y0, x1, y1 = g.bounds; k2 = min(1.0, 30 / max(1e-6, x1 - x0))
            dx, dy = block * 7 * 40 + block * 40 + k * 40, -r * 34
            t = lambda q: affinity.translate(affinity.scale(q, k2, k2, origin=(x0, y0)), dx - x0, dy - y0)
            _fill(ax, t(s.body), '#173F67' if (s.clean or k == 0) else '#9AA6B4', 'white')
            if s.mark is not None: _fill(ax, t(s.mark), '#E0A526', 'white')
    fig.savefig(path, dpi=90, bbox_inches='tight', facecolor='white'); plt.close(fig)
