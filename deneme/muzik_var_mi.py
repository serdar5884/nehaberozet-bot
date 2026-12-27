import subprocess, numpy as np, imageio_ffmpeg
F = imageio_ffmpeg.get_ffmpeg_exe()
def pcm(yol, sn=None):
    c = [F, "-loglevel", "error", "-i", yol] + (["-t", str(sn)] if sn else []) + ["-ac", "1", "-ar", "8000", "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(c, capture_output=True, check=True).stdout, dtype="f4")
v = pcm("_reel.mp4"); sn = len(v) / 8000
print(f"[deneme] video sesi {sn:.1f} sn, seviye {np.sqrt((v**2).mean()):.4f}")
for ad in ("flas", "ozet"):
    m = pcm(f"ses/{ad}.mp3", sn); n = min(len(v), len(m)); N = 2 * n
    c = np.fft.irfft(np.fft.rfft(v[:n], N) * np.conj(np.fft.rfft(m[:n], N)), N)
    c = np.abs(np.concatenate([c[-1600:], c[:1600]]))
    print(f"[deneme] {ad}.mp3 ile eşleşme: en yüksek {c.max() / (np.linalg.norm(v[:n]) * np.linalg.norm(m[:n])):.3f}, tepe/ortanca {c.max() / np.median(c):.1f}, kayma {(c.argmax() - 1600) / 8:.1f} ms")
