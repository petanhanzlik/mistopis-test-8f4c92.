import json, urllib.request, urllib.parse, time
from pathlib import Path
q='[out:json][timeout:90];relation(433498);map_to_area->.a;way(area.a)["highway"]["name"];out geom;'
for server in ['https://overpass-api.de/api/interpreter','https://overpass.kumi.systems/api/interpreter','https://overpass.private.coffee/api/interpreter']:
    try:
        req=urllib.request.Request(server,data=urllib.parse.urlencode({'data':q}).encode(),headers={'User-Agent':'Prerov-Mistopis-data-build/1.0'})
        with urllib.request.urlopen(req,timeout=120) as r: data=json.load(r)
        ways=[e for e in data['elements'] if e.get('type')=='way' and e.get('tags',{}).get('name') and len(e.get('geometry',[]))>1]
        if len(ways)<200: raise ValueError('Too few ways: '+str(len(ways)))
        Path('street-geometry.json').write_text(json.dumps({'elements':ways},ensure_ascii=False,separators=(',',':')),encoding='utf-8')
        print('Downloaded',len(ways),'named ways')
        break
    except Exception as e: print(server,e)
else: raise SystemExit('No valid map data; existing file preserved')
