import subprocess, numpy as np, imageio_ffmpeg
FF = imageio_ffmpeg.get_ffmpeg_exe()
def load(path, sr=8000, ss=0, t=None):
    b = subprocess.run([FF, '-v', 'error', '-ss', str(ss)] + (['-t', str(t)] if t else []) + ['-i', path, '-ac', '1', '-ar', str(sr), '-f', 's16le', '-'], capture_output=True).stdout
    return np.frombuffer(b[:len(b) // 2 * 2], '<i2').astype(np.float32) / 32768
