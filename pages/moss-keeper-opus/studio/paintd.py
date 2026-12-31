"""Background painter daemon (Z-Image Turbo, Apache-2.0, on CPU).

Watches $STUDIO/queue for *.json briefs and writes $STUDIO/paint/<name>.png.
Brief: {"name","prompt","w","h","seed","steps":9, "init":path, "strength":0.5}
With "init" it repaints an existing layout instead of starting from nothing;
"noise":[.5,.3] says exactly how much, step by step (.5 refines, .65 redesigns).
"""
import os, json, time, glob, gc, hashlib, sys, traceback
import torch
from PIL import Image

R = os.environ.get("STUDIO", "/tmp/claude-0/s/148036023635/scratchpad")
Q, OUT, EMB = f"{R}/queue", f"{R}/paint", f"{R}/cache/zemb"
for p in (Q, OUT, EMB): os.makedirs(p, exist_ok=True)
torch.set_grad_enabled(False); torch.set_num_threads(int(os.environ.get("THREADS", "4")))
from diffusers import ZImagePipeline, ZImageImg2ImgPipeline, ZImageTransformer2DModel, AutoencoderKL, FlowMatchEulerDiscreteScheduler
from transformers import AutoTokenizer, Qwen3ForCausalLM

TE = f"{R}/models/flux2-klein-4b"
Z = f"{R}/models/zimage/split_files"
key = lambda p: f"{EMB}/{hashlib.sha1(p.encode()).hexdigest()[:16]}.pt"


def encode(prompts):
    todo = [p for p in dict.fromkeys(prompts) if not os.path.exists(key(p))]
    if not todo: return
    tok = AutoTokenizer.from_pretrained(f"{TE}/tokenizer")
    te = Qwen3ForCausalLM.from_pretrained(f"{TE}/text_encoder", dtype=torch.bfloat16)
    for p in todo:
        s = tok.apply_chat_template([{"role": "user", "content": p}], tokenize=False, add_generation_prompt=True, enable_thinking=True)
        i = tok(s, return_tensors="pt", truncation=True, max_length=512)
        torch.save(te(input_ids=i.input_ids, attention_mask=i.attention_mask, output_hidden_states=True).hidden_states[-2][0].clone(), key(p))
    del te; gc.collect()


def log(*a): print(time.strftime("%H:%M:%S"), *a, flush=True)


def jobs():
    r = []
    for f in sorted(glob.glob(f"{Q}/*.json")):
        try: r.append((f, json.load(open(f))))
        except Exception: pass
    return r


def main():
    js = jobs(); encode([j["prompt"] for _, j in js])
    tr = ZImageTransformer2DModel.from_single_file(f"{Z}/diffusion_models/z_image_turbo_bf16.safetensors", config="Tongyi-MAI/Z-Image-Turbo",
                                                  subfolder="transformer", torch_dtype=torch.bfloat16)
    vae = AutoencoderKL.from_single_file(f"{Z}/vae/ae.safetensors", config="Tongyi-MAI/Z-Image-Turbo", subfolder="vae", torch_dtype=torch.float32)
    vae.enable_tiling(); enc = vae.encode; vae.encode = lambda x, *a, **k: enc(x.float(), *a, **k)         # img2img hands over half precision
    sch = FlowMatchEulerDiscreteScheduler(num_train_timesteps=1000, shift=3.0)
    t2i = ZImagePipeline(scheduler=sch, vae=vae, text_encoder=None, tokenizer=None, transformer=tr)
    i2i = ZImageImg2ImgPipeline(scheduler=sch, vae=vae, text_encoder=None, tokenizer=None, transformer=tr)
    for p in (t2i, i2i): p.set_progress_bar_config(disable=True)
    log("painter ready")
    idle = 0
    while True:
        js = jobs()
        if not js:
            time.sleep(2); idle += 2
            if idle > float(os.environ.get("IDLE", "5400")): log("idle, stopping"); return
            continue
        idle = 0
        f, j = js[0]
        try:
            encode([k["prompt"] for _, k in js])
            t = time.time(); e = [torch.load(key(j["prompt"]))]; g = torch.Generator().manual_seed(j.get("seed", 1))
            kw = dict(prompt_embeds=e, height=j["h"], width=j["w"], num_inference_steps=j.get("steps", 9), guidance_scale=0.0, generator=g)
            if j.get("noise"): kw["sigmas"] = [n / (3 - 2 * n) for n in j["noise"]]; j["strength"] = 1.0      # undo the scheduler's shift
            if j.get("init"):
                im = i2i(image=Image.open(j["init"]).convert("RGB").resize((j["w"], j["h"]), Image.LANCZOS), strength=j.get("strength", .5), **kw).images[0]
            else:
                im = t2i(**kw).images[0]
            im.save(f"{OUT}/{j['name']}.png"); log(f"painted {j['name']} {j['w']}x{j['h']} {time.time()-t:.0f}s")
        except Exception:
            log("FAILED", j.get("name"), traceback.format_exc()[-600:])
        os.remove(f)


if __name__ == "__main__": main()
