"""Construit les contours des départements utilisés par la carte du tableau de bord.

Entrée : departements-version-simplifiee.geojson du dépôt github.com/gregoiredavid/france-geojson.
Sortie : un fichier JSON avec, pour chaque département, un chemin SVG (coordonnées entières, relatives),
recopié dans la table calculée « carte_departements » du modèle Power BI.

    python powerbi/outils/construire_carte.py departements.geojson carte.json
"""
import json, math, sys

from shapely.geometry import shape, Polygon, MultiPolygon
from shapely.ops import transform
g=json.load(open(sys.argv[1]))
W=440
# projection : équirectangulaire corrigée à 46.5°N
k=math.cos(math.radians(46.5))
feats=[]
for f in g['features']:
    geom=shape(f['geometry']); code=f['properties']['code']
    geom=transform(lambda x,y,z=None:(x*k,-y),geom)
    feats.append((code,geom))
minx=min(gm.bounds[0] for _,gm in feats); maxx=max(gm.bounds[2] for _,gm in feats)
miny=min(gm.bounds[1] for _,gm in feats); maxy=max(gm.bounds[3] for _,gm in feats)
sc=(W-8)/(maxx-minx); H=int((maxy-miny)*sc)+8
out=[]; total=0
for code,gm in feats:
    gm=transform(lambda x,y,z=None:((x-minx)*sc+4,(y-miny)*sc+4),gm).simplify(0.3 if code in ('75','92','93','94') else 1.1,preserve_topology=True)
    polys=list(gm.geoms) if isinstance(gm,MultiPolygon) else [gm]
    d=""
    big=max(polys,key=lambda p:p.area)
    for p in polys:
        if p.area<6 and p is not big: continue
        pts=[(round(x),round(y)) for x,y in p.exterior.coords][:-1]
        clean=[]
        for q in pts:
            if not clean or q!=clean[-1]: clean.append(q)
        if len(clean)<3: continue
        d+=f"M{clean[0][0]} {clean[0][1]}"
        px,py=clean[0]; seg=[]
        for x,y in clean[1:]:
            seg.append(f"{x-px} {y-py}"); px,py=x,y
        d+="l"+" ".join(seg).replace(" -","-")+"z"
    out.append((code,d)); total+=len(d)
print(W,H,len(out),total,file=sys.stderr)
json.dump({"w":W,"h":H,"paths":out},open(sys.argv[2],'w'))
