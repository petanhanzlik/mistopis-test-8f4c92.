import json, urllib.request, subprocess, unicodedata, re
from pathlib import Path
import osmium
from shapely.geometry import shape, LineString
from shapely import wkb
url='https://download.geofabrik.de/europe/czech-republic/olomoucky-latest.osm.pbf'
req=urllib.request.Request(url,headers={'User-Agent':'Prerov-Mistopis-data-build/1.0'})
with urllib.request.urlopen(req,timeout=180) as src, open('/tmp/prerov-region.osm.pbf','wb') as dst:
    import shutil
    shutil.copyfileobj(src,dst)
class Boundary(osmium.SimpleHandler):
    def __init__(self): super().__init__(); self.geom=None; self.factory=osmium.geom.WKBFactory()
    def area(self,a):
        if a.from_way() or a.orig_id()!=433498: return
        if a.tags.get('name')!='Přerov' or a.tags.get('boundary')!='administrative' or a.tags.get('admin_level')!='8': return
        self.geom=wkb.loads(self.factory.create_multipolygon(a),hex=True)
b=Boundary(); b.apply_file('/tmp/prerov-region.osm.pbf',locations=True)
if b.geom is None or not b.geom.is_valid: raise RuntimeError('Municipality boundary not verified')
class Roads(osmium.SimpleHandler):
    def __init__(self): super().__init__(); self.ways=[]
    def way(self,w):
        if not w.tags.get('highway') or not w.tags.get('name'): return
        if len(w.nodes)<2 or not all(n.location.valid() for n in w.nodes): return
        coords=[(n.lon,n.lat) for n in w.nodes]
        if not b.geom.intersects(LineString(coords)): return
        g=b.geom.intersection(LineString(coords))
        segments=[g] if g.geom_type=='LineString' else list(g.geoms) if hasattr(g,'geoms') else []
        for seg in segments:
            if seg.geom_type!='LineString' or len(seg.coords)<2: continue
            self.ways.append({'type':'way','id':w.id,'tags':{'name':w.tags['name'],'highway':w.tags['highway']},'geometry':[{'lon':round(x,7),'lat':round(y,7)} for x,y in seg.coords]})
r=Roads();r.apply_file('/tmp/prerov-region.osm.pbf',locations=True)
def key(s):
    s=''.join(c for c in unicodedata.normalize('NFD',s.lower()) if not unicodedata.combining(c))
    for a,z in [('nabr','nabrezi'),('nam','namesti'),('tr','trida'),('gen','generala'),('bri','bratri')]:
        s=re.sub(r'\b'+a+r'\.?\s*',z+' ',s)
    return re.sub('[^a-z0-9]','',s)
catalog=json.loads(Path('streets.json').read_text())
names={key(w['tags']['name']) for w in r.ways}
missing=[{'area':i,'name':n} for i,a in enumerate(catalog['areas']) for n in a if key(n) not in names]
total=sum(map(len,catalog['areas']))
report={'source':url,'boundary_relation':433498,'ways':len(r.ways),'total':total,'matched':total-len(missing),'missing':missing,'attribution':'© OpenStreetMap contributors, ODbL'}
print(json.dumps(report,ensure_ascii=False))
if len(r.ways)<200 or report['matched']<200: raise RuntimeError('Insufficient coverage: refusing to publish')
Path('street-geometry.json').write_text(json.dumps({'elements':r.ways,'attribution':report['attribution']},ensure_ascii=False,separators=(',',':')),encoding='utf-8')
Path('street-audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
