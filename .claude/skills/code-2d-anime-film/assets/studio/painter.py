"""Background painter: Z-Image Turbo (Apache-2.0) on the CPU, or on a CUDA card if there is one.

  python briefs.py hill valley puts briefs in the queue and starts this, unless it is at work already. Log: work/painter.log
  python painter.py            paints every brief in work/queue and leaves ($IDLE seconds later, default 20): it holds 9 GB that drawing can use

A brief: {"name", "prompt", "w", "h", "seed"}. Results land in paint/<name>.png.
Add "init": picture to repaint a layout instead of starting from nothing, and "noise": [.5, .3] for how much:
the numbers are the noise left at each step. [.42, .2] melts a pasted composite into one painting, [.5, .3] refines,
[.65, .5, .3] redesigns. "spots": a black picture with white where it may paint, the rest of init stays (see retouch.py redo).
"""

import os

N = os.environ.setdefault("THREADS", str(os.cpu_count() or 4))
for k, v in (("OMP_WAIT_POLICY", "PASSIVE"), ("HF_HUB_DISABLE_PROGRESS_BARS", "1"), ("NUMBA_NUM_THREADS", N)):
    os.environ.setdefault(k, v)
import atexit, glob, hashlib, json, sys, time, traceback
import numpy as np
import torch
from numba import njit, prange
from PIL import Image
from comp import R, PAINT, painting

MODELS = os.path.expanduser(os.environ.get("PAINTER_MODELS", "~/.cache/anime-painter"))
TE, VAE = f"{MODELS}/qwen3-4b", f"{MODELS}/zimage/split_files/vae/ae.safetensors"
Q8 = f"{MODELS}/zimage-q8/z-image-turbo-Q8_0.gguf"  # 7 GB instead of 12: beside a drawing worker the full weights did not fit and were read from disk again at every step
NOISE = [1, 0.93, 0.84, 0.71, 0.53, 0.28]  # from nothing to a painting. Nine steps, as the model's makers say, look no better
HOLE = [0.88, 0.78, 0.64, 0.45, 0.22]  # into a hole: from .96 it does not see what is around, from .6 it keeps the blur it was given
Q, EMB = f"{R}/queue", f"{R}/cache/words"
for p in (Q, PAINT, EMB):
    os.makedirs(p, exist_ok=True)
GPU = torch.cuda.is_available()
torch.set_grad_enabled(False)
torch.set_num_threads(int(N))
from diffusers import AutoencoderKL, FlowMatchEulerDiscreteScheduler, GGUFQuantizationConfig
from diffusers import ZImageImg2ImgPipeline, ZImageInpaintPipeline, ZImagePipeline, ZImageTransformer2DModel
from gguf import GGMLQuantizationType
from transformers import AutoTokenizer, Qwen3ForCausalLM

key = lambda p: f"{EMB}/{hashlib.sha1(p.encode()).hexdigest()[:16]}.pt"
log = lambda *a: print(time.strftime("%H:%M:%S"), *a, flush=True)


# On a CPU the library loses 40 % of every step to unpacking weights and to norms that walk over large sheets five times. These two do it in one pass.
# bfloat16 is the upper half of a 32 bit float, so numba, which does not know it, can read and write it as whole numbers.
HALF, SHIFT = np.uint32(0x8000), np.uint32(16)
bits = lambda t: t.view(torch.uint16).numpy()


@njit(parallel=True, fastmath=True, cache=True)
def unpack(q, d, out):
    """8 bit weights in blocks of 32 with one scale each"""
    for i in prange(q.shape[0]):
        f = np.empty(q.shape[1], np.float32)
        for b in range(d.shape[1]):
            for j in range(b * 32, b * 32 + 32):
                f[j] = q[i, j] * d[i, b]
        u = f.view(np.uint32)
        for j in range(f.size):
            out[i, j] = (u[j] + HALF) >> SHIFT


@njit(parallel=True, fastmath=True, cache=True)
def even(x, w, eps, out):
    for i in prange(x.shape[0]):
        f = (x[i].astype(np.uint32) << SHIFT).view(np.float32)
        k = np.float32(0)
        for j in range(f.size):
            k += f[j] * f[j]
        k = np.float32(1 / np.sqrt(k / f.size + eps))
        for j in range(f.size):
            f[j] *= k * w[j]
        u = f.view(np.uint32)
        for j in range(f.size):
            out[i, j] = (u[j] + HALF) >> SHIFT


class Packed(torch.nn.Module):
    """a layer whose weights stay in 8 bits and are opened, when it is used, on one sheet that all layers share"""

    sheet = torch.empty(0, dtype=torch.bfloat16)

    def __init__(s, m):
        super().__init__()
        b = m.weight.as_tensor().view(torch.uint8).reshape(-1, 34)
        s.q = b[:, 2:].view(torch.int8).reshape(m.out_features, m.in_features).contiguous().numpy()
        s.d = b[:, :2].contiguous().view(torch.float16).float().reshape(m.out_features, -1).numpy()
        s.bias = None if m.bias is None else torch.nn.Parameter(m.bias.to(torch.bfloat16), requires_grad=False)
        if s.q.size > Packed.sheet.numel():
            Packed.sheet = torch.empty(s.q.size, dtype=torch.bfloat16)

    def forward(s, x):
        w = Packed.sheet[: s.q.size].view(s.q.shape)
        unpack(s.q, s.d, bits(w))
        return torch.nn.functional.linear(x, w, s.bias)


class Norm(torch.nn.Module):
    def __init__(s, m):
        super().__init__()
        s.w, s.eps = m.weight.float().numpy(), m.eps

    def forward(s, x):
        x = x.to(torch.bfloat16).contiguous()
        out = torch.empty_like(x)
        even(bits(x).reshape(-1, s.w.size), s.w, s.eps, bits(out).reshape(-1, s.w.size))
        return out


def lean(net):
    q8 = lambda c: getattr(getattr(c, "weight", None), "quant_type", None) == GGMLQuantizationType.Q8_0 and c.in_features % 32 == 0
    rms = lambda c: type(c).__name__ == "RMSNorm" and c.weight is not None and c.bias is None
    new = [(m, k, Packed if q8(c) else Norm) for m in net.modules() for k, c in m.named_children() if q8(c) or rms(c)]
    for m, k, kind in new:  # one by one: the old layer goes before the next one is copied, two sets do not fit into memory
        setattr(m, k, kind(getattr(m, k)))


def read(prompts):
    """words -> embeddings, kept on disk. The language model is loaded only for new ones"""
    tok = AutoTokenizer.from_pretrained(f"{TE}/tokenizer")
    te = Qwen3ForCausalLM.from_pretrained(f"{TE}/text_encoder", dtype=torch.bfloat16)
    for p in prompts:
        i = tok(
            tok.apply_chat_template([{"role": "user", "content": p}], tokenize=False, add_generation_prompt=True, enable_thinking=True),
            return_tensors="pt",
            truncation=True,
            max_length=512,
        )
        torch.save(
            te(input_ids=i.input_ids, attention_mask=i.attention_mask, output_hidden_states=True).hidden_states[-2][0].clone(), key(p)
        )


def queue():
    out = []
    for f in sorted(glob.glob(f"{Q}/*.json"), key=os.path.getmtime):
        try:
            out.append((f, json.load(open(f))))
        except ValueError:
            pass  # half written, next time
    return out


def main():
    for f in (Q8, VAE, f"{TE}/text_encoder"):
        if not os.path.exists(f):
            raise SystemExit(
                f"the painter's models are not here yet ({f}). Run the skill's scripts/setup.sh again, it says how far they are. Meanwhile any 16:9 picture put into paint/ will do"
            )
    if painting():
        raise SystemExit("a painter is at work already, it takes what is in the queue")
    here = lambda: open(f"{R}/painter.pid", "w").write(str(os.getpid()))  # run.py leaves room for us
    gone = lambda: os.path.exists(f"{R}/painter.pid") and os.remove(f"{R}/painter.pid")
    here()
    atexit.register(gone)
    unread = lambda: list(dict.fromkeys(j["prompt"] for _, j in queue() if not os.path.exists(key(j["prompt"]))))
    again = lambda: os.execv(sys.executable, [sys.executable, *sys.argv])  # the reader and the painter do not fit into memory together
    if unread():
        read(unread())
        log("words read")
        again()
    tr = ZImageTransformer2DModel.from_single_file(
        Q8,
        config="Tongyi-MAI/Z-Image-Turbo",
        subfolder="transformer",
        quantization_config=GGUFQuantizationConfig(compute_dtype=torch.bfloat16),
        torch_dtype=torch.bfloat16,
    )
    GPU or lean(tr)
    vae = AutoencoderKL.from_single_file(VAE, config="Tongyi-MAI/Z-Image-Turbo", subfolder="vae", torch_dtype=torch.float32)
    vae.enable_tiling()
    enc = vae.encode
    vae.encode = lambda x, *a, **k: enc(x.float(), *a, **k)  # repainting hands over half precision
    sch = FlowMatchEulerDiscreteScheduler(num_train_timesteps=1000, shift=3.0)
    kw = dict(scheduler=sch, vae=vae, text_encoder=None, tokenizer=None, transformer=tr)
    new, over, spot = ZImagePipeline(**kw), ZImageImg2ImgPipeline(**kw), ZImageInpaintPipeline(**kw)
    for p in (new, over, spot):
        p.set_progress_bar_config(disable=True)
        if GPU:
            p.to("cuda")
    log("painter ready")
    idle, limit = 0, float(os.environ.get("IDLE", "20"))
    while True:
        js = queue()
        if not js:
            if idle >= limit:
                gone()
                if not queue():
                    log("nothing left to paint")
                    return
                here()
            time.sleep(2)
            idle += 2
            continue
        idle = 0
        if unread():
            again()
        f, j = js[0]
        try:
            noise = j.get("noise") or (HOLE if j.get("spots") else [0.5, 0.3] if j.get("init") else NOISE)
            t = time.time()
            e = torch.load(key(j["prompt"]))
            g = torch.Generator().manual_seed(j.get("seed", 1))
            a = dict(
                prompt_embeds=[e.to("cuda") if GPU else e],
                height=j["h"],
                width=j["w"],
                num_inference_steps=len(noise),
                sigmas=[n / (3 - 2 * n) for n in noise],  # undoes the scheduler's shift
                guidance_scale=0.0,
                generator=g,
            )
            a["callback_on_step_end"] = lambda p, i, *_: (log(f"  {j['name']}: step {i + 1}, {time.time() - t:.0f} s"), {})[1]
            if j.get("init"):
                a.update(image=Image.open(j["init"]).convert("RGB").resize((j["w"], j["h"]), Image.LANCZOS), strength=1.0)
            if j.get("spots"):
                im = spot(mask_image=Image.open(j["spots"]).convert("L").resize((j["w"], j["h"])), **a).images[0]
            elif j.get("init"):
                im = over(**a).images[0]
            else:
                im = new(**a).images[0]
            im.save(f"{PAINT}/.{j['name']}.png")
            os.replace(f"{PAINT}/.{j['name']}.png", f"{PAINT}/{j['name']}.png")
            log(f"painted {j['name']} {j['w']}x{j['h']} in {time.time() - t:.0f} s")
        except Exception:
            log("FAILED", j.get("name"), traceback.format_exc()[-600:])
        os.remove(f)


if __name__ == "__main__":
    main()
