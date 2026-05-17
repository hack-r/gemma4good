#!/usr/bin/env python3
"""Generate scrolling video from full_page.png using PIL + ffmpeg pipe."""
import subprocess
import sys
import os
from PIL import Image

IMG = 'docs/assets/images/full_page.png'
OUT = 'docs/assets/video/notebook_scroll.mp4'
FPS = 24
DURATION = 90
VIEWPORT_H = 720

print(f"Loading {IMG}...")
img = Image.open(IMG).convert('RGB')
W, H = img.size
max_y = H - VIEWPORT_H  # 32047

print(f"Image: {W}x{H}, viewport: {W}x{VIEWPORT_H}, max_y: {max_y}")

n_frames = FPS * DURATION        # 2160
hold_frames = FPS * 2             # 48 frames = 2s hold at each end
scroll_frames = n_frames - 2 * hold_frames  # 2064

ffmpeg_cmd = [
    'ffmpeg', '-y', '-nostdin',
    '-f', 'rawvideo', '-vcodec', 'rawvideo',
    '-s', f'{W}x{VIEWPORT_H}',
    '-pix_fmt', 'rgb24',
    '-r', str(FPS),
    '-i', 'pipe:0',
    '-c:v', 'mpeg4', '-q:v', '4',
    '-pix_fmt', 'yuv420p',
    '-movflags', '+faststart',
    OUT
]

print(f"Starting ffmpeg: {n_frames} frames at {FPS}fps...")
proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE,
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

img_bytes = img.tobytes()  # Pre-load all pixels into memory for fast access

for i in range(n_frames):
    if i < hold_frames:
        y = 0
    elif i >= n_frames - hold_frames:
        y = max_y
    else:
        t = (i - hold_frames) / scroll_frames
        y = int(max_y * t)

    # Crop the row slice directly from raw bytes
    row_stride = W * 3  # 3 bytes per RGB pixel
    start = y * row_stride
    end = start + VIEWPORT_H * row_stride
    frame_data = img_bytes[start:end]
    proc.stdin.write(frame_data)

    if i % 240 == 0:
        pct = i * 100 // n_frames
        print(f"  Frame {i}/{n_frames} ({pct}%)", flush=True)

print("Closing stdin, waiting for ffmpeg to finalize...")
proc.stdin.close()
ret = proc.wait()
print(f"ffmpeg exited with code {ret}")

if ret == 0:
    size = os.path.getsize(OUT)
    print(f"Success! Output: {OUT} ({size:,} bytes)")
else:
    print(f"ERROR: ffmpeg failed with code {ret}")
    sys.exit(ret)
