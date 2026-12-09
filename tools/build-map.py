# Builds map.json for the Fire map tab from Census cartographic boundary files.
# Needs Python with pyshp and shapely (pip install pyshp shapely).
# Download and unzip these into the folder you run this from:
#   https://www2.census.gov/geo/tiger/GENZ2023/shp/cb_2023_36_place_500k.zip
#   https://www2.census.gov/geo/tiger/GENZ2023/shp/cb_2023_36_cousub_500k.zip
# Run from the repo root:  python tools/build-map.py
# Each department gets the Census places (villages and hamlets) named for it, plus those in MAN.
# Places left over go to the nearest department in the same county, except those in SKIP.
import json,re,math,os,shapefile
CB=os.environ.get('CB_DIR','')+('/' if os.environ.get('CB_DIR') else '')
from shapely.geometry import shape
from shapely.ops import unary_union
d=json.load(open('fires.json'))
cs=shapefile.Reader(CB+'cb_2023_36_cousub_500k')
CF={'059':'nassau','103':'suffolk'}
cous={'nassau':[],'suffolk':[]}
for sr in cs.iterShapeRecords():
    c=CF.get(sr.record['COUNTYFP'])
    if c: cous[c].append(shape(sr.shape.__geo_interface__))
land={c:unary_union(v) for c,v in cous.items()}
places={'nassau':{},'suffolk':{}}
for sr in shapefile.Reader(CB+'cb_2023_36_place_500k').iterShapeRecords():
    g=shape(sr.shape.__geo_interface__)
    if not g.is_valid: g=g.buffer(0)
    pt=g.representative_point()
    for c in land:
        if land[c].contains(pt): places[c][sr.record['NAME']]=g
MAN={
 '250':['Point Lookout','Lido Beach'],'320':['Lawrence','Cedarhurst'],
 '630':['Massapequa','Massapequa Park'],'300':['Hewlett','Hewlett Harbor','Hewlett Bay Park'],'530':['Glenwood Landing','Glen Head'],'690':['Wantagh','North Wantagh'],'550':['Oyster Bay','Oyster Bay Cove','Cove Neck','Centre Island'],
 '560':['Roslyn','Roslyn Heights','Roslyn Estates','Roslyn Harbor','Flower Hill','East Hills'],
 '710':['Franklin Square'],
 '820':['Great Neck','Kings Point','Great Neck Gardens','Saddle Rock','Harbor Hills','Kensington','Thomaston'],
 '830':['Great Neck Plaza','Great Neck Estates','Russell Gardens','University Gardens','Saddle Rock Estates'],
 '870':['Manhasset','Manhasset Hills','Lake Success','North New Hyde Park','Munsey Park','North Hills','Plandome Heights','Plandome Manor'],
 '2-4-0':['Huntington Station'],'3-1-0':['Bay Shore','Brightwaters','West Bay Shore','North Bay Shore'],
 '4-3-0':['St. James','Head of the Harbor'],'5-10-0':['East Patchogue'],
 '5A-1-0':['Port Jefferson','Belle Terre'],'5A-2-0':['Setauket','East Setauket','Poquott'],
 '5A-3-0':['Stony Brook','Stony Brook University','Old Field'],'5A-4-0':['Terryville','Port Jefferson Station'],
 '5A-5-0':['Mount Sinai'],'5A-6-0':['Sound Beach'],'5A-7-0':['Rocky Point','Shoreham'],'5A-9-0':['Miller Place'],
 '8-7-0':['Fishers Island'],'6-2-0':['Riverhead','Calverton','Aquebogue','Riverside','Baiting Hollow'],'7-1-0':['Sag Harbor','North Haven','Noyack','Northwest Harbor'],'5-27-0':[],'3-16-0':[],
}
SKIP={'Fire Island','Gilgo','Oak Beach','Captree'}
def norm(s): return re.sub(r'[^a-z]','',s.lower())
out={}; report=[]
for c in ('nassau','suffolk'):
    P=places[c]; PN={norm(k):k for k in P}
    deps=[x['name'] if isinstance(x,dict) else x for x in d['counties'][c]['departments']]; asg={}
    used=set()
    for name in deps:
        code=name.split(' ')[0]
        if code in MAN: lst=[p for p in MAN[code] if p in P]
        else:
            base=re.sub(r'^[\d/A-Z-]+\s+','',name)
            base=re.sub(r'\s+(Fire\b|F\.D\.|Co\.|Company).*','',base).strip(' ./')
            lst=[PN[norm(base)]] if norm(base) in PN else []
        lst=[p for p in lst if p not in used]; used|=set(lst)
        asg[name]=lst
    # leftovers -> nearest dept
    geo={n:unary_union([P[p] for p in l]) for n,l in asg.items() if l}
    for p,g in P.items():
        if p in used or p in SKIP: continue
        best=min(geo,key=lambda n:geo[n].distance(g.centroid))
        asg[best].append(p); report.append(f'{c}: {p} -> {best}')
    lat0=math.cos(math.radians(40.8))
    L=land[c]; minx,miny,maxx,maxy=L.bounds
    k=1000/((maxx-minx)*lat0)
    def proj(g,tol):
        g=g.simplify(tol,preserve_topology=True)
        polys=getattr(g,'geoms',[g]); s=[]
        for pg in polys:
            if pg.area<tol*tol*4: continue
            for ring in [pg.exterior]+list(pg.interiors):
                pts=[(round((x-minx)*lat0*k,1),round((maxy-y)*k,1)) for x,y in ring.coords]
                s.append('M'+'L'.join(f'{x:g} {y:g}' for x,y in pts[:-1])+'Z')
        return ''.join(s)
    tol=(maxx-minx)/1400
    deps_out={}
    for n,l in asg.items():
        if l: deps_out[n]=proj(unary_union([P[p] for p in l]).intersection(L),tol)
    out[c]={'w':1000,'h':round((maxy-miny)*k),'land':proj(L,tol),'deps':deps_out,
            'none':[n for n,l in asg.items() if not l]}
json.dump(out,open('map.json','w'),separators=(',',':'))
print('\n'.join(report))

for c in out: print(c,'h',out[c]['h'],'no shape:',out[c]['none'])
import os; print(os.path.getsize('map.json'))
