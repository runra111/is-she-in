import json,sys,urllib.request,re
sys.stdout.reconfigure(encoding='utf8')
for i in (2667806,7052981,21499431,10359686,24445644,24583512,5106361):
    d=json.load(urllib.request.urlopen(f'https://zenodo.org/api/records/{i}'));m=d['metadata']
    print('=====',i,m['title'],m.get('license'),m['publication_date']);print(re.sub('<[^>]+>',' ',m.get('description',''))[:1800]);print([(f['key'],round(f['size']/1e6,1)) for f in d['files']][:45])
