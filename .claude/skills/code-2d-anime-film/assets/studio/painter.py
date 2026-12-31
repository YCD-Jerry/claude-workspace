"""Background painter: Z-Image Turbo (Apache-2.0) on the CPU, or on a CUDA card if there is one.

  python painter.py            paints every brief in work/queue, then waits for more ($IDLE seconds, default 1800)
  python briefs.py hill valley puts briefs in the queue

A brief: {"name", "prompt", "w", "h", "seed", "steps": 9}. Results land in paint/<name>.png.
Add "init": picture to repaint a layout instead of starting from nothing, and "noise": [.5, .3] for how much:
the numbers are the noise left at each step. [.42, .2] melts a pasted composite into one painting, [.5, .3] refines,
[.65, .5, .3] redesigns. Without "init" the nine steps run from 1 down to 0.
"""

import os

for k, v in (("OMP_WAIT_POLICY", "PASSIVE"), ("HF_HUB_DISABLE_PROGRESS_BARS", "1")):
    os.environ.setdefault(k, v)
import atexit, gc, glob, hashlib, json, time, traceback
import torch
from PIL import Image
from comp import R, PAINT

MODELS = os.path.expanduser(os.environ.get("PAINTER_MODELS", "~/.cache/anime-painter"))
Z, TE = f"{MODELS}/zimage/split_files", f"{MODELS}/qwen3-4b"
Q, EMB = f"{R}/queue", f"{R}/cache/words"
for p in (Q, PAINT, EMB):
    os.makedirs(p, exist_ok=True)
GPU = torch.cuda.is_available()
torch.set_grad_enabled(False)
torch.set_num_threads(int(os.environ.get("THREADS", max(1, (os.cpu_count() or 4) - 1))))
from diffusers import AutoencoderKL, FlowMatchEulerDiscreteScheduler, ZImageImg2ImgPipeline, ZImagePipeline, ZImageTransformer2DModel
from transformers import AutoTokenizer, Qwen3ForCausalLM

key = lambda p: f"{EMB}/{hashlib.sha1(p.encode()).hexdigest()[:16]}.pt"
log = lambda *a: print(time.strftime("%H:%M:%S"), *a, flush=True)


def read(prompts):
    """words -> embeddings, kept on disk. The language model is loaded only for new ones and thrown out again (memory)"""
    todo = [p for p in dict.fromkeys(prompts) if not os.path.exists(key(p))]
    if not todo:
        return
    tok = AutoTokenizer.from_pretrained(f"{TE}/tokenizer")
    te = Qwen3ForCausalLM.from_pretrained(f"{TE}/text_encoder", dtype=torch.bfloat16)
    for p in todo:
        i = tok(
            tok.apply_chat_template([{"role": "user", "content": p}], tokenize=False, add_generation_prompt=True, enable_thinking=True),
            return_tensors="pt",
            truncation=True,
            max_length=512,
        )
        torch.save(
            te(input_ids=i.input_ids, attention_mask=i.attention_mask, output_hidden_states=True).hidden_states[-2][0].clone(), key(p)
        )
    del te
    gc.collect()


def queue():
    out = []
    for f in sorted(glob.glob(f"{Q}/*.json"), key=os.path.getmtime):
        try:
            out.append((f, json.load(open(f))))
        except ValueError:
            pass  # half written, next time
    return out


def main():
    for f in (f"{Z}/diffusion_models/z_image_turbo_bf16.safetensors", f"{Z}/vae/ae.safetensors", f"{TE}/text_encoder"):
        if not os.path.exists(f):
            raise SystemExit(
                f"the painter's models are not here yet ({f}). Run the skill's scripts/setup.sh again, it says how far they are. Meanwhile any 16:9 picture put into paint/ will do"
            )
    open(f"{R}/painter.pid", "w").write(str(os.getpid()))
    atexit.register(lambda: os.path.exists(f"{R}/painter.pid") and os.remove(f"{R}/painter.pid"))  # run.py leaves room for us
    read([j["prompt"] for _, j in queue()])
    tr = ZImageTransformer2DModel.from_single_file(
        f"{Z}/diffusion_models/z_image_turbo_bf16.safetensors",
        config="Tongyi-MAI/Z-Image-Turbo",
        subfolder="transformer",
        torch_dtype=torch.bfloat16,
    )
    vae = AutoencoderKL.from_single_file(
        f"{Z}/vae/ae.safetensors", config="Tongyi-MAI/Z-Image-Turbo", subfolder="vae", torch_dtype=torch.float32
    )
    vae.enable_tiling()
    enc = vae.encode
    vae.encode = lambda x, *a, **k: enc(x.float(), *a, **k)  # repainting hands over half precision
    sch = FlowMatchEulerDiscreteScheduler(num_train_timesteps=1000, shift=3.0)
    kw = dict(scheduler=sch, vae=vae, text_encoder=None, tokenizer=None, transformer=tr)
    new, over = ZImagePipeline(**kw), ZImageImg2ImgPipeline(**kw)
    for p in (new, over):
        p.set_progress_bar_config(disable=True)
        if GPU:
            p.to("cuda")
    log("painter ready")
    idle, limit = 0, float(os.environ.get("IDLE", "1800"))
    while True:
        js = queue()
        if not js:
            if idle >= limit:
                log("nothing left to paint")
                return
            time.sleep(2)
            idle += 2
            continue
        idle = 0
        f, j = js[0]
        try:
            read([k["prompt"] for _, k in js])
            t = time.time()
            e = torch.load(key(j["prompt"]))
            g = torch.Generator().manual_seed(j.get("seed", 1))
            a = dict(
                prompt_embeds=[e.to("cuda") if GPU else e],
                height=j["h"],
                width=j["w"],
                num_inference_steps=j.get("steps", 9),
                guidance_scale=0.0,
                generator=g,
            )
            a["callback_on_step_end"] = lambda p, i, *_: (log(f"  {j['name']}: step {i + 1}, {time.time() - t:.0f} s"), {})[1]
            if j.get("noise"):
                a["sigmas"] = [n / (3 - 2 * n) for n in j["noise"]]
                j["strength"] = 1.0  # undoes the scheduler's shift
            if j.get("init"):
                im = over(
                    image=Image.open(j["init"]).convert("RGB").resize((j["w"], j["h"]), Image.LANCZOS), strength=j.get("strength", 0.5), **a
                ).images[0]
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
