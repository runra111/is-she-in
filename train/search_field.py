"""Run the detector over every downloaded recording and list what scores highest. usage: search_field.py MODEL.pt"""
import sys, os, glob; sys.path.insert(0, 'train')
import torch, numpy as np; from pipe_model import Net; from collect_io import load; import pipe_eval as E
torch.set_num_threads(2); n = Net(); n.load_state_dict(torch.load(sys.argv[1], weights_only=True)); n.eval(); o = []
for f in sorted(glob.glob('data/urban/wav/*.wav') + glob.glob('data/urban/long/*.wav') + glob.glob('data/nuhive/*.wav') + glob.glob('data/nuhive/*.mp3')):
    if os.path.getsize(f) < 1e5: continue
    x = load(f, t=900); s = E.score(E.run(n, x)); o.append((float(s.max()), int(s.max(1).argmax()) * .16, 'tq'[int(s.max(0).argmax())], float((s.max(1) > .6).mean()), f))
o.sort(reverse=True)
for r in o[:22]: print('%.2f @%.0fs %s share %.3f %s' % (*r[:4], r[4].split('/')[-1].split('\\')[-1]))
