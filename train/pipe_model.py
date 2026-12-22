import torch, torch.nn as nn, torch.nn.functional as F
class Net(nn.Module):
    """10 s spectrogram [B, 1, 500, 64] -> [B, 63, 2]: toot and quack scores every 160 ms"""
    def __init__(s):
        super().__init__()
        ch = (1, 12, 24, 32, 40); st = ((1, 2), (2, 2), (2, 2), (2, 2))
        s.c = nn.ModuleList(nn.Conv2d(a, b, 3, stride=t, padding=1) for a, b, t in zip(ch, ch[1:], st)); s.b = nn.ModuleList(nn.BatchNorm2d(b) for b in ch[1:])
        s.d1 = nn.Conv1d(40 * 4, 48, 5, padding=2); s.n1 = nn.BatchNorm1d(48); s.d2 = nn.Conv1d(48, 48, 5, padding=2); s.n2 = nn.BatchNorm1d(48); s.o = nn.Conv1d(48, 2, 1); s.drop = nn.Dropout(.2)
    def forward(s, x):
        for c, b in zip(s.c, s.b): x = F.relu(b(c(x)))
        x = x.permute(0, 1, 3, 2).flatten(1, 2)                      # [B, 40*4, 63]
        x = F.relu(s.n1(s.d1(s.drop(x)))); x = F.relu(s.n2(s.d2(s.drop(x)))); return s.o(x).transpose(1, 2)
