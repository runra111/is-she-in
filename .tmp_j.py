import sys;sys.path.insert(0,'train')
import pandas as pd
from safe_pickle import load
f='data/mspb/d56/D5_D6/D5_D6_'
s=load(f+'sensor_data.pkl');print(s.shape,list(s.columns));print(s.iloc[1].to_dict())
s.to_pickle('data/mspb/d56/clean.pkl')
x=pd.read_excel(f+'phenotypic_data.xlsx',sheet_name='Colonies inspection',header=None)
for i in range(0,3):print([str(a)[:40] for a in x.iloc[i]])
for i in range(3,len(x)):
    r=[str(a)[:22] for a in x.iloc[i]]
    if i<6 or 'no' in ' '.join(r[8:22]).lower().split():print(r[:1]+r[3:22],r[-2:])
x=pd.read_excel(f+'phenotypic_data.xlsx',sheet_name='Read me',header=None)
for r in x.values:
    t=' | '.join(str(a) for a in r if str(a)!='nan')
    if any(k in t.lower() for k in('queen','egg','inspect')):print(t[:400])
