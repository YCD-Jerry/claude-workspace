#!/usr/bin/env python3
"""check.py framesDir [out.jpg] [--fps 30] [--every n] [--cols 8] [--from f] [--to f]
Contact sheet with time codes, plus a list of sudden jumps between neighbouring frames.
Every frame of a sparse draft: --every 1. Every jump must be a cut or an intended flash. Anything else is a lamp popping or a pose snapping."""
import argparse, glob, os
import numpy as np
from PIL import Image, ImageDraw
a = argparse.ArgumentParser(); a.add_argument('dir'); a.add_argument('out', nargs='?', default='sheet.jpg'); a.add_argument('--fps', type=float, default=30); a.add_argument('--every', type=int); a.add_argument('--cols', type=int, default=8); a.add_argument('--from', dest='a', type=int, default=0); a.add_argument('--to', dest='b', type=int, default=10**9); o = a.parse_args()
fs = [(int(os.path.basename(f)[:-4]), f) for f in sorted(glob.glob(o.dir + '/*.jpg'))]; fs = [x for x in fs if o.a <= x[0] < o.b]
if not fs: raise SystemExit('no frames')
nums = [n for n, _ in fs]; step = min(np.diff(nums)) if len(nums) > 1 else 1; gaps = [n for n in range(nums[0], nums[-1] + 1, step) if n not in set(nums)]
print(len(fs), 'frames,', 'step', step, '| missing:', gaps[:20] or 'none')
small = [np.asarray(Image.open(f).convert('L').resize((96, 54), 3), float) for _, f in fs]
d = [0] + [abs(small[i] - small[i - 1]).mean() for i in range(1, len(small))]
for i in range(1, len(d)):
    side = max(d[i - 1] if i > 1 else 0, d[i + 1] if i + 1 < len(d) else 0)
    if d[i] > 1.8 * side + 1: print(f'jump at {nums[i] / o.fps:.2f} s: {d[i]:.1f} against {side:.1f} beside it' + (' (fade in or out?)' if min(small[i].mean(), small[i - 1].mean()) < 6 or i > len(d) - 3 else ''))
pick = fs[::o.every or max(1, len(fs) // 72)]; w = 1920 // o.cols; h = w * 9 // 16; W = Image.new('RGB', (w * o.cols, -(-len(pick) // o.cols) * h))
for k, (n, f) in enumerate(pick):
    im = Image.open(f).resize((w, h), 3); ImageDraw.Draw(im).text((4, 2), f'{n / o.fps:.2f}', fill=(255, 255, 0)); W.paste(im, (k % o.cols * w, k // o.cols * h))
W.save(o.out, quality=88); print(o.out, W.size)
