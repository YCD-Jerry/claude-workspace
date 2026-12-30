#!/usr/bin/env python3
"""Level / sanity analysis of a rendered soundtrack WAV + spectrogram PNGs.
usage: analyze.py out/audio/soundtrack.wav [--offset 0]"""
import sys, re, wave, subprocess, os
import numpy as np

path = sys.argv[1]
offset = float(sys.argv[sys.argv.index('--offset') + 1]) if '--offset' in sys.argv else 0.0
root = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
src = open(os.path.join(root, 'src/timeline.js')).read()
shots = [(m[0], float(m[1]), float(m[2])) for m in re.findall(r"id:\s*'(\w+)',\s*t0:\s*([\d.]+),\s*t1:\s*([\d.]+)", src)]
cues = {}
for k, v in re.findall(r"^\s*(\w+):\s*(\[[^\]]*\]|[\d.]+),", src.split('export const CUES')[1].split('};')[0], re.M):
    cues[k] = [float(x) for x in re.findall(r'[\d.]+', v)]

w = wave.open(path)
sr = w.getframerate(); n = w.getnframes()
x = np.frombuffer(w.readframes(n), dtype=np.int16).reshape(-1, 2).astype(np.float64) / 32767.0
db = lambda v: 20 * np.log10(max(v, 1e-9))
def seg(t0, t1):
    a, b = int(max(0, (t0 - offset)) * sr), int(max(0, (t1 - offset)) * sr)
    return x[a:b]
def stats(s):
    if len(s) == 0: return None
    return db(np.sqrt(np.mean(s ** 2))), db(np.max(np.abs(s)))

print(f"\n== {os.path.basename(path)}  {n/sr:.2f} s  sr {sr} ==")
rms, pk = stats(x)
print(f"overall  RMS {rms:6.1f} dBFS   peak {pk:6.2f} dBFS   DC L {x[:,0].mean():+.6f} R {x[:,1].mean():+.6f}")
print(f"clipped samples (|x|>=0.999): {int((np.abs(x) >= 0.999).sum())}   samples above -1 dBFS: {int((np.abs(x) > 10**(-1/20)).sum())}")
# click detector: largest sample-to-sample jump relative to local level
d = np.abs(np.diff(x, axis=0)).max(axis=1)
i = int(np.argmax(d)); print(f"max sample step {d[i]:.4f} at {i/sr+offset:.3f} s")
# stereo
c = np.corrcoef(x[:, 0], x[:, 1])[0, 1]
print(f"L/R correlation {c:+.2f}   L RMS {db(np.sqrt(np.mean(x[:,0]**2))):.1f}  R RMS {db(np.sqrt(np.mean(x[:,1]**2))):.1f}")
print("\nper shot:")
for sid, t0, t1 in shots:
    s = stats(seg(t0, t1))
    if s and t1 > offset: print(f"  {sid:14s} {t0:5.1f}-{t1:5.1f}  RMS {s[0]:6.1f}  peak {s[1]:6.1f}")
def band(s, lo, hi):
    m = s.mean(axis=1); 
    if len(m) < 64: return -120
    S = np.abs(np.fft.rfft(m * np.hanning(len(m)))) ** 2; f = np.fft.rfftfreq(len(m), 1 / sr)
    return 10 * np.log10(S[(f >= lo) & (f < hi)].sum() / (len(m) ** 2) * 4 + 1e-20)
print("\nper cue window (RMS dBFS | <80 Hz, 80-200, 200-2k, 2k-8k, >8k band energy dB):")
wins = [(k, t, t + 1.0) for k, v in cues.items() for t in v if k != 'end'] + [('pre-ignite hush', cues['ignite'][0] - 1.2, cues['ignite'][0] - 0.1), ('rise mid', cues['riseStart'][0] + 4, cues['riseStart'][0] + 8), ('sky theme', cues['skyEnter'][0] + 0.5, cues['skyEnter'][0] + 7), ('last 0.5 s', cues['end'][0] - 0.5, cues['end'][0]), ('last 0.1 s', cues['end'][0] - 0.1, cues['end'][0])]
for k, t0, t1 in sorted(wins, key=lambda q: q[1]):
    s = seg(t0, t1)
    if len(s) < 64 or t0 < offset: continue
    print(f"  {k:16s} {t0:6.2f}-{t1:6.2f}  {stats(s)[0]:6.1f} | " + ' '.join(f"{band(s, lo, hi):6.1f}" for lo, hi in [(15, 80), (80, 200), (200, 2000), (2000, 8000), (8000, 24000)]))
# silence check: any 250 ms window below -70 dBFS before the final fade?
hop = int(0.25 * sr); quiet = []
for a in range(0, len(x) - hop, hop):
    r = np.sqrt(np.mean(x[a:a + hop] ** 2))
    if r < 10 ** (-66 / 20) and a / sr + offset < cues['end'][0] - 1.0: quiet.append(a / sr + offset)
print("\nwindows quieter than -66 dBFS before the final fade:", [round(q, 2) for q in quiet] if quiet else "none")
# loudness curve, 1 s steps
print("RMS per second:")
line = []
for a in range(0, len(x), sr):
    line.append(f"{db(np.sqrt(np.mean(x[a:a+sr]**2))):.0f}")
print(' '.join(line))
if '--no-png' not in sys.argv:
    png = path[:-4] + '_spectrogram.png'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', path, '-lavfi', 'showspectrumpic=s=1600x600:legend=1:fscale=log:drange=90', png])
    print('spectrogram:', os.path.relpath(png, root))
