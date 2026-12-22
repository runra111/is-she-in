"""Audio -> log-mel, mirrored in app/js/dsp.js (tests/parity.json holds shared vectors)."""
import numpy as np
SR = 16000; NFFT = 1024; HOP = 512; NMEL = 40; FMIN = 60; FMAX = 4000
def hz2mel(f): return 2595 * np.log10(1 + np.asarray(f) / 700)
def mel2hz(m): return 700 * (10 ** (np.asarray(m) / 2595) - 1)
EDGES = mel2hz(np.linspace(hz2mel(FMIN), hz2mel(FMAX), NMEL + 2))
def bank():
    f = np.arange(NFFT // 2 + 1) * SR / NFFT; B = np.zeros((NMEL, len(f)))
    for i in range(NMEL):
        a, b, c = EDGES[i:i + 3]; B[i] = np.maximum(0, np.minimum((f - a) / (b - a), (c - f) / (c - b)))
        if B[i].sum() < 1e-6: B[i, np.argmin(abs(f - b))] = 1
        B[i] /= B[i].sum()
    return B
BANK = bank(); WIN = .5 - .5 * np.cos(2 * np.pi * np.arange(NFFT) / NFFT)
def logmel(x):
    """x: mono float at 16 kHz -> [frames, NMEL] in dB"""
    n = 1 + (len(x) - NFFT) // HOP
    fr = np.lib.stride_tricks.sliding_window_view(x, NFFT)[::HOP][:n] * WIN
    P = np.abs(np.fft.rfft(fr, axis=1)) ** 2 / (WIN ** 2).sum()
    return 10 * np.log10(P @ BANK.T + 1e-10)
