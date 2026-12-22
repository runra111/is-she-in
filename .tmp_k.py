import pandas as pd
x=pd.read_excel('data/mspb/d56/D5_D6/D5_D6_phenotypic_data.xlsx',sheet_name='Colonies inspection',header=None)
import collections
c=collections.Counter()
for i in range(3,len(x)):
    for a in x.iloc[i,8:22]: c[str(a)]+=1
print(c)
print(x.iloc[3:,4].notna().sum(), x.iloc[3:,1].value_counts().to_dict())
y=pd.read_excel('data/mspb/d34/D3_D4/D3/D3_phenotypic_data.xlsx',sheet_name='Raw Data')
print(y[['Hive','Apiary','Brood chamber','Super #1']].head(4).to_dict('records'), y['Apiary'].value_counts().to_dict())
c=collections.Counter()
for k in y.columns:
    if 'eggs' in k: print(k, y[k].astype(str).str[:45].value_counts().to_dict())
for k in ('comments August 23rd','comments September 14th','comments September 30th','comments October 6th'): print(k,[ (h,v[:80]) for h,v in zip(y['Hive'],y[k].astype(str)) if any(q in v.lower() for q in('queen','egg','lay'))])
s=pd.read_csv('data/mspb/d34/D3_D4/D3/D3_sensor_data.csv');print(s.published_at.min(),s.published_at.max(),s.tag_number.nunique()); b=set(y['Brood chamber'].dropna().astype(str));print(len(b),len(b&set(s.tag_number.astype(str))))
t=pd.read_pickle('data/mspb/d56/clean.pkl');print(t.index[:2],t.index.max(),t.tag_number.nunique());b=set(x.iloc[3:,4].dropna().astype(str).str.lstrip('0'));print(len(b),len(b&set(t.tag_number.astype(str))))
g=t[t.tag_number.astype(str).isin(b)];print(len(g),g.groupby('tag_number').size().describe().to_dict())
