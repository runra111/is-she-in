"""Fold batch-norm into the convolutions and write int16 weights + a JSON header; also parity vectors for the JS engine."""
import sys, os, json, numpy as np, torch; sys.path.insert(0, 'train')
from pipe_model import Net; from pipe_features import *; from collect_io import load
n = Net(); n.load_state_dict(torch.load(sys.argv[1], weights_only=True)); n.eval(); L = []; blob = []; off = 0
def put(name, w, b, **k):
    global off
    e = dict(name=name, shape=list(w.shape), **k); s = float(np.abs(w).max() / 32767); q = np.round(w / s).astype('<i2'); e.update(scale=s, off=off, bias=[round(float(x), 6) for x in b]); off += q.size; blob.append(q.ravel()); L.append(e)
def fold(c, b):
    g = (b.weight / torch.sqrt(b.running_var + b.eps)).detach(); w = c.weight.detach() * g.view(-1, *[1] * (c.weight.dim() - 1)); return w.numpy(), ((c.bias.detach() - b.running_mean) * g + b.bias.detach()).numpy()
for i, (c, b) in enumerate(zip(n.c, n.b)): put(f'c{i}', *fold(c, b), kind='conv2d', stride=list(c.stride))
put('d1', *fold(n.d1, n.n1), kind='conv1d'); put('d2', *fold(n.d2, n.n2), kind='conv1d'); put('o', n.o.weight.detach().numpy(), n.o.bias.detach().numpy(), kind='conv1d', last=True)
np.concatenate(blob).tofile('app/model/piping.bin'); json.dump(dict(format='int16 weights, batch-norm folded', layers=L), open('app/model/piping.json', 'w'))
x = load('data/commons/QueenBeePiping2017.wav')[:SR * 10]; x = np.r_[x, np.zeros(max(0, SR * 10 + 352 - len(x)), np.float32)]; S = spec(x)[:T]; X = norm(S).astype(np.float32)
with torch.no_grad(): y = torch.sigmoid(n(torch.from_numpy(X)[None, None]))[0].numpy()
np.round(x * 32768).clip(-32768, 32767).astype('<i2').tofile('tests/toot.i16'); json.dump(dict(spec=np.round(spec(x[:8000]), 3).tolist(), probs=np.round(y, 4).tolist()), open('tests/parity.json', 'w')); print('params', off, 'kB', off * 2 // 1024, 'max toot, quack', y.max(0))
