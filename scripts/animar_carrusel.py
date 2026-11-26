#!/usr/bin/env python3
"""Anima un carrusel en un Reel 9:16: zoom suave por slide sobre fondo desenfocado
y transiciones de deslizamiento (como pasar el carrusel). Uso:
    python3 animar_carrusel.py CARPETA_CARRUSEL SALIDA.mp4
"""
import subprocess
import sys
from pathlib import Path

carpeta, salida = Path(sys.argv[1]), Path(sys.argv[2])
slides = sorted((carpeta / "slides").glob("slide-*.png"))
n = len(slides)
# Portada un poco más corta, slides de lectura más largas, CTA intermedia
dur = [3.5] + [4.5] * (n - 2) + [4.0]
FPS, XF = 30, 0.5
W, H = 1080, 1920
FW, FH = 1080, 1340  # slide 4:5 a lo ancho del Reel

tmp = Path.home() / "editor-video" / ("anim-" + carpeta.name)
tmp.mkdir(parents=True, exist_ok=True)
clips = []
for i, (img, d) in enumerate(zip(slides, dur), 1):
    frames = int(d * FPS)
    out = tmp / f"c{i}.mp4"
    zin = i % 2 == 1  # alterna acercar / alejar para dar ritmo
    z = (f"'min(1+0.06*on/{frames},1.06)'" if zin else f"'max(1.06-0.06*on/{frames},1)'")
    fc = (
        f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
        f"gblur=sigma=45,eq=brightness=0.05:saturation=0.9[bg];"
        f"[1:v]scale={FW*3}:{FH*3},zoompan=z={z}:d={frames}:"
        f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={FW}x{FH}:fps={FPS}[fg];"
        f"[bg][fg]overlay=(W-w)/2:(H-h)/2:shortest=1,format=yuv420p[v]"
    )
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-loop", "1", "-framerate", str(FPS), "-t", str(d), "-i", str(img),
        "-i", str(img),
        "-filter_complex", fc, "-map", "[v]", "-frames:v", str(frames),
        "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-r", str(FPS), str(out),
    ], check=True)
    clips.append(out)
    print(f"slide {i}/{n} animada ({d}s)", flush=True)

# Encadenar con transición de deslizamiento hacia la izquierda
inputs, fc, prev, t = [], [], "[0:v]", 0.0
for c in clips:
    inputs += ["-i", str(c)]
for k in range(1, n):
    t += dur[k - 1] - XF
    lab = f"[x{k}]"
    fc.append(f"{prev}[{k}:v]xfade=transition=slideleft:duration={XF}:offset={t:.3f}{lab}")
    prev = lab
total = sum(dur) - XF * (n - 1)
fc.append(f"{prev}fade=t=in:st=0:d=0.4,fade=t=out:st={total-0.5:.3f}:d=0.5,format=yuv420p[v]")
salida.parent.mkdir(parents=True, exist_ok=True)
subprocess.run([
    "ffmpeg", "-y", "-loglevel", "error", *inputs,
    "-f", "lavfi", "-t", f"{total:.3f}", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
    "-filter_complex", ";".join(fc), "-map", "[v]", "-map", f"{n}:a",
    "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-profile:v", "high", "-pix_fmt", "yuv420p",
    "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", "-shortest", str(salida),
], check=True)
print(f"LISTO: {salida} ({total:.1f}s)")
