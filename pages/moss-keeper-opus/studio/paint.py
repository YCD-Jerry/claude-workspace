"""Background painter. Runs an open-weight image model (FLUX.2 klein 4B,
Apache-2.0) on CPU from written briefs and layout sketches.

usage: paint.py jobs.json
jobs.json: [{"name","prompt","w","h","seed","steps","refs":[paths]}]
Prompt embeddings are cached, so the text encoder loads only for new briefs.
"""
import sys, os, json, time, hashlib, gc
import torch
from PIL import Image

ROOT = os.environ.get("STUDIO", "/tmp/claude-0/s/148036023635/scratchpad")
MODEL = f"{ROOT}/models/flux2-klein-4b"
CACHE = f"{ROOT}/cache/emb"
OUT = f"{ROOT}/paint"
os.makedirs(CACHE, exist_ok=True); os.makedirs(OUT, exist_ok=True)
torch.set_num_threads(int(os.environ.get("THREADS", "4")))
torch.set_grad_enabled(False)

from diffusers import Flux2KleinPipeline
from transformers import AutoTokenizer, Qwen3ForCausalLM


def key(p):
    return f"{CACHE}/{hashlib.sha1(p.encode()).hexdigest()[:16]}.pt"


def encode(prompts):
    todo = [p for p in dict.fromkeys(prompts) if not os.path.exists(key(p))]
    if not todo:
        return
    t = time.time()
    tok = AutoTokenizer.from_pretrained(f"{MODEL}/tokenizer")
    te = Qwen3ForCausalLM.from_pretrained(f"{MODEL}/text_encoder", dtype=torch.bfloat16)
    te.model.layers = te.model.layers[:28]   # only layers 9/18/27 are read
    pipe = Flux2KleinPipeline(scheduler=None, vae=None, text_encoder=te, tokenizer=tok,
                              transformer=None, is_distilled=True)
    for p in todo:
        r = pipe.encode_prompt(prompt=p, device="cpu")
        torch.save(r[0], key(p))
    del te, pipe; gc.collect()
    print(f"encoded {len(todo)} briefs in {time.time()-t:.0f}s", flush=True)


def main(path):
    jobs = json.load(open(path))
    jobs = [j for j in jobs if not os.path.exists(f"{OUT}/{j['name']}.png") or j.get("force")]
    if not jobs:
        print("nothing to paint"); return
    encode([j["prompt"] for j in jobs])
    t = time.time()
    pipe = Flux2KleinPipeline.from_pretrained(MODEL, text_encoder=None, tokenizer=None,
                                              torch_dtype=torch.bfloat16)
    pipe.set_progress_bar_config(disable=True)
    print(f"painter ready in {time.time()-t:.0f}s", flush=True)
    for j in jobs:
        t = time.time()
        refs = [Image.open(r).convert("RGB") for r in j.get("refs", [])] or None
        im = pipe(image=refs, prompt_embeds=torch.load(key(j["prompt"])).to(torch.bfloat16),
                  height=j["h"], width=j["w"], num_inference_steps=j.get("steps", 4),
                  guidance_scale=1.0, generator=torch.Generator().manual_seed(j.get("seed", 1))).images[0]
        im.save(f"{OUT}/{j['name']}.png")
        print(f"painted {j['name']} {j['w']}x{j['h']} in {time.time()-t:.0f}s", flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
