"""Audio -> spectrogram for the piping model. app/js/dsp.js mirrors this file; tests/parity.json checks it."""
import numpy as np
SR = 8000; NFFT = 512; HOP = 160; NB = 64; F0 = 150.0; F1 = 2800.0; T = 500    # 500 frames = 10 s
WIN = .5 - .5 * np.cos(2 * np.pi * np.arange(NFFT) / NFFT)
CENT = np.linspace(F0, F1, NB); W = CENT[1] - CENT[0]
BANK = np.maximum(0, 1 - np.abs(np.arange(NFFT // 2 + 1)[None] * SR / NFFT - CENT[:, None]) / W); BANK /= BANK.sum(1, keepdims=True)
def spec(x):
    """mono float 8 kHz -> [frames, 64] in dB; frame k is centred on sample k*HOP + 256"""
    n = max(0, 1 + (len(x) - NFFT) // HOP)
    fr = np.lib.stride_tricks.sliding_window_view(x, NFFT)[::HOP][:n] * WIN
    return 10 * np.log10((np.abs(np.fft.rfft(fr, axis=1)) ** 2) @ BANK.T + 1e-9)
def norm(S):
    """subtract each band's 30th percentile over the 10 s window, so a steady hum disappears"""
    q = np.sort(S, 0)[int(.3 * len(S))]; return np.clip((S - q) / 10, -1, 4)
