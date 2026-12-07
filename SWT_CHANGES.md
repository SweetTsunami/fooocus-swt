# fooocus-swt changes

Personal fork of Fooocus 2.5.5. Everything below is opt-in or isolated so upstream behaviour is unchanged unless you pick it.

## 1. `mj` preset (RealVisXL V5)

Launch with `--preset mj`, or pick **mj** in Settings > Preset. First use downloads `RealVisXL_V5.0_fp16.safetensors` (about 7 GB) from Hugging Face.
Defaults: 1024x1024, 4 images, CFG 4.5, styles Fooocus V2 + Enhance + Sharp.

Windows standalone package: edit `run.bat` so the line reads
`.\python_embeded\python.exe -s Fooocus\entry_with_update.py --preset mj`.

Want Juggernaut XL Ragnarok instead? It is on Civitai, not Hugging Face. Drop the `.safetensors` into `models/checkpoints`, press Refresh All Files, select it in Models.

## 2. LLM prompt rewrite

Settings > **LLM Prompt Rewrite**: `Off` / `Ollama (local)` / `OpenAI-compatible API`.
Runs before the GPT-2 Fooocus V2 expansion. Keep the Fooocus V2 style on to stack both, or untick it to use the LLM alone.
A failed call never breaks generation, it falls back to your original prompt (see console `[LLM Rewrite]`).

Ollama (recommended for 8 GB): install from ollama.com, then `ollama pull qwen2.5:3b`. Requests use `keep_alive: 0`, so the model unloads right after answering.

`config.txt` keys (all optional):

```json
{
    "default_llm_rewrite_mode": "Ollama (local)",
    "llm_rewrite_ollama_url": "http://127.0.0.1:11434",
    "llm_rewrite_ollama_model": "qwen2.5:3b",
    "llm_rewrite_openai_base_url": "https://api.openai.com/v1",
    "llm_rewrite_openai_model": "",
    "llm_rewrite_system_prompt": "",
    "llm_rewrite_timeout": 60
}
```

API key: env var `LLM_REWRITE_API_KEY` (or `OPENAI_API_KEY`), or `llm_rewrite_api_key` in config.txt.
The original prompt is saved in the history log as "LLM Rewrite Source".

## 3. U1-U4 / V1-V4 buttons

Row under the gallery. With 4 results the gallery shows a 2x2 grid.
- **U*n*** runs `Upscale (2x)` on image *n* and returns 1 image.
- **V*n*** runs `Vary (Subtle)` on image *n* and returns a new grid (Image Number).
U/V reuse the same LLM rewrite as the source image, so the prompt stays consistent.
Change the methods with `default_mj_upscale_method` / `default_mj_vary_method` in config.txt.

## 4. Auto-update disabled

Upstream `entry_with_update.py` fast-forwards to `origin` and then hard-resets, which wipes uncommitted local edits.
It is now off. Set `FOOOCUS_AUTO_UPDATE=1` to turn it back on.

## Test checklist (first run on the PC)

1. `git fetch && git checkout <this branch>`, run with `--preset mj`. Console shows `Auto-update disabled`.
2. Generate any prompt. Expect 4 images in a 2x2 grid.
3. Click V2. Expect 4 variations of image 2. Click U1. Expect one 2x image.
4. Install Ollama, `ollama pull qwen2.5:3b`, choose `Ollama (local)`, generate. Console prints `[LLM Rewrite] 'your prompt' -> '...'`.
5. Stop Ollama and generate again. Expect a `failed, using original prompt` line and a normal image.
