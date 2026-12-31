"""frames + sound -> one html file.  build.py film [crf] [preset] | html"""
import base64, os, subprocess, sys
import cv2
S = os.environ.get("MOSS_SCRATCH") or __import__("film").R
CUTS = "c01 c02 c03 c04 c05 c06 c07 c08 c09 c10 c11 c12 c13 c13b c14a c14b c15".split(); HERE = os.path.dirname(os.path.abspath(__file__))


def film(crf="20", preset="veryslow", out=f"{S}/film.mp4"):
    i = []
    for c in CUTS: i += ["-framerate", "24", "-i", f"{S}/frames/{c}/%04d.jpg"]
    n = len(CUTS); f = "".join(f"[{k}:v]" for k in range(n)) + f"concat=n={n}:v=1:a=0,scale=in_color_matrix=bt601:in_range=pc:out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd+full_chroma_inp,format=yuv420p[v]"
    subprocess.check_call(["ffmpeg", "-y", "-v", "error", "-stats", *i, "-i", f"{S}/snd/film.wav", "-filter_complex", f, "-map", "[v]", "-map", f"{n}:a", "-c:v", "libx264", "-preset", preset, "-crf", crf, "-profile:v", "high", "-level", "4.2",
                           "-tune", "animation", "-x264-params", "aq-mode=3:aq-strength=0.9:keyint=120:deblock=0,0:psy-rd=0.6,0.0:colorprim=bt709:transfer=bt709:colormatrix=bt709:range=tv", "-af", "volume=-1.5dB", "-c:a", "aac", "-b:a", "224k", "-movflags", "+faststart", "-shortest", out])


def html(src=f"{S}/film.mp4", poster=("c01", 150), out=os.path.join(HERE, "..", "index.html")):
    b = base64.b64encode(open(src, "rb").read()).decode(); n = 4 << 20; r = "\n".join(f'<script type="text/reel">{b[k:k + n]}</script>' for k in range(0, len(b), n))
    p = cv2.resize(cv2.imread(f"{S}/frames/{poster[0]}/{poster[1]:04d}.jpg"), (960, 540), interpolation=cv2.INTER_AREA); p = base64.b64encode(cv2.imencode(".jpg", p, [cv2.IMWRITE_JPEG_QUALITY, 82])[1].tobytes()).decode()
    t = open(os.path.join(HERE, "player.html"), encoding="utf-8").read().replace("{{POSTER}}", p).replace("{{FILM}}", r); open(out, "w", encoding="utf-8").write(t); print(f"{len(t) / 1e6:.1f} MB", os.path.abspath(out))


if __name__ == "__main__": globals()[sys.argv[1]](*sys.argv[2:])
