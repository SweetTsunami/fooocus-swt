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

## 5. Launchers: one .bat per variant

Double-click a file in `launchers/`. Your normal `run.bat` is never touched. Each launcher finds `python_embeded` of the Windows standalone package, or falls back to `python` on PATH.
The skin presets also open the gallery (section 8) in a minimized window.

| Launcher | Preset | Checkpoint (first run downloads it) | Extras |
|---|---|---|---|
| `run_mj.bat` | `mj` | RealVisXL V5 (7 GB) | none, stock UI (PR 1 behaviour) |
| `run_mj_plus.bat` | `mj_plus` | RealVisXL V5 | MJ v5.2 mimic LoRA 0.25, UltraSharp upscaler, face fix after U, MJ skin |
| `run_mj_cine.bat` | `mj_cine` | Juggernaut XL v9 (7.1 GB) | 16:9, CFG 4, UltraSharp, face fix after U, MJ skin |
| `run_mj_art.bat` | `mj_art` | DreamShaper XL Lightning (6.9 GB) | 6 steps, CFG 2, DPM++ SDE Karras, MJ v5.2 mimic LoRA 0.3, UltraSharp, MJ skin |
| `run_mj_draft.bat` | `mj_draft` | RealVisXL V5 | Performance Lightning (4 steps), MJ skin |
| `run_gallery.bat` | | | gallery page only |

The `swt_*` settings (skin, upscaler, face fix default) are read at startup only. Switching presets in Settings > Preset changes the model and sampler, not these, so use the launcher.
Juggernaut XL Ragnarok is Civitai-only: put it in `models/checkpoints` and change `default_model` in `presets/mj_cine.json`.

## 6. U/V modes (Midjourney Subtle / Creative / Strong)

New row under U1-U4 / V1-V4:
- **U mode**: `Standard` = Fooocus 2x (denoise 0.382, unchanged). `Subtle` = 0.25, `Creative` = 0.5. Change with `swt_mj_upscale_subtle_strength` / `swt_mj_upscale_creative_strength`.
- **V mode**: `Vary (Subtle)` (denoise 0.5) or `Vary (Strong)` (0.85).
- **Fix faces after U**: runs one Enhance pass on the upscaled image (detect "face" with GroundingDINO + SAM, inpaint at `swt_mj_face_fix_strength`, default 0.5). First use downloads the detection models. Skipped for `Upscale (Fast 2x)`.
Every U/V image records an `MJ Action` line in its metadata, for example `U2 Subtle + face fix of 2026-12-07_20-11-03_1234.png`.

## 7. Upscaler swap

`swt_upscale_model` (a file in `models/upscale_models`) replaces the built-in Fooocus ESRGAN in every upscale, including U.
`swt_upscale_model_url` downloads it on first use. Any ESRGAN / Real-ESRGAN / SwinIR / DAT / HAT file the vendored loader recognises works.
If the file is missing or the download fails, it falls back to the Fooocus upscaler and prints `[SWT Upscaler]`.
The skin presets use 4x-UltraSharp (CC BY-NC-SA 4.0, fine for personal use).

## 8. MJ skin and gallery page

`"swt_ui_skin": "mj"` (set by all launchers except `run_mj.bat`) loads `css/swt_mj_skin.css` and `javascript/swt_mj_skin.js`:
dark palette, prompt bar pinned above the grid, rounded 2x2 grid, U/V buttons on each image on hover, a Gallery link top right.
To restyle, edit the variables at the top of `css/swt_mj_skin.css` (the gallery page uses the same names in `extras/swt_gallery.html`).

Gallery: `launchers/run_gallery.bat` or `python extras/swt_gallery.py`, then open http://127.0.0.1:7866/.
It reads the `outputs/YYYY-MM-DD/log.html` files Fooocus already writes, so older images appear too.
Search matches prompt, expansion, styles, model, seed, date and MJ Action. The lightbox has Copy prompt, Copy parameters (paste into the Fooocus prompt box, then Load Parameters) and a link from a U/V result to its source image.
Thumbnails are cached in `outputs/.swt_thumbs` (safe to delete). `--listen` exposes it to your LAN, `--port` changes the port (also set `swt_gallery_port` so the UI link matches).

## Test checklist (first run on the PC)

1. `git fetch && git checkout <this branch>`, run with `--preset mj`. Console shows `Auto-update disabled`.
2. Generate any prompt. Expect 4 images in a 2x2 grid.
3. Click V2. Expect 4 variations of image 2. Click U1. Expect one 2x image.
4. Install Ollama, `ollama pull qwen2.5:3b`, choose `Ollama (local)`, generate. Console prints `[LLM Rewrite] 'your prompt' -> '...'`.
5. Stop Ollama and generate again. Expect a `failed, using original prompt` line and a normal image.

### PR 3 (tuning, launchers, skin, gallery)

6. Double-click `launchers/run_mj_plus.bat`. Console shows `Loaded preset: ...mj_plus.json`, downloads `MJ52.safetensors` (about 2.3 GB) once. The page opens in the dark skin with the prompt bar above the grid.
   If a download fails with 404, tell Claude the file name: the URL was not verifiable from the sandbox. A failed LoRA download only prints `[SWT] LoRA download failed` and continues.
7. Generate. Hover an image: U and V pills appear. Click V3. Expect a new grid of 4. Set U mode to Subtle, click U1. Console prints `[SWT Upscaler] Loading ...4x-UltraSharp.pth` and, with a face in the image, `[Enhance] Searching for "face"`.
8. Repeat U1 with U mode Creative and compare. If faces look pasted on, lower `swt_mj_face_fix_strength` in config.txt (try 0.35).
9. `run_mj_art.bat`: generation should take roughly a fifth of `run_mj.bat` time (6 steps vs 30). If images look burnt, the LoRA is fighting the Lightning model: set its weight to 0 in Models and compare.
10. `run_mj_cine.bat` and `run_mj_draft.bat`: one generation each.
11. Click **Gallery** (top right). Search a word from a prompt. Open an upscaled image, click "open source image" next to MJ Action.
12. Start `run.bat` (stock). Expect the stock look. The new U/V mode row is the only visible change.
