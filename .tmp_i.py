import pandas as pd,glob
for f in glob.glob('data/mspb/d56/**/*',recursive=True):
    print(f[-60:])
    if f.endswith('pkl'):
        s=pd.read_pickle(f);print(type(s),getattr(s,'shape',None),list(s.columns)[:60]);print(s.iloc[1].to_dict())
        for c in s.columns:
            if s[c].dtype==object and 'ime' not in c: print(c,s[c].astype(str).nunique())
    if f.endswith('xlsx'):
        for k,v in pd.read_excel(f,sheet_name=None).items():print(k,v.shape,[str(c)[:45] for c in v.columns][:90])
