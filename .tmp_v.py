import sys;sys.path.insert(0,'train')
from collect_io import load
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fs=sys.argv[2:]
fig,ax=plt.subplots(len(fs),1,figsize=(14,3*len(fs)),squeeze=False)
for a,f in zip(ax.ravel(),fs):
    f,*t=f.split('@'); s,d=(map(float,t[0].split('+')) if t else (0,None))
    x=load(f,ss=s,t=d); a.specgram(x+1e-7*np.random.randn(len(x)),NFFT=512,noverlap=400,Fs=8000,cmap='magma'); a.set_ylim(0,2800); a.set_title(f[-50:])
plt.tight_layout(); plt.savefig(sys.argv[1],dpi=65)
