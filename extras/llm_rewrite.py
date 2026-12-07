# LLM prompt rewriting (fooocus-swt addition).
#
# Turns a short user prompt into a richer, image-model friendly description, in the spirit of
# Midjourney's prompt handling. It runs before the GPT-2 "Fooocus V2" expansion, which still
# applies on top when the "Fooocus V2" style is selected, so the two can be combined or used alone.
#
# No LLM is loaded inside the Fooocus process. Both backends talk HTTP to a separate server,
# so the SDXL VRAM budget is untouched:
#   - Ollama (local). Requests use keep_alive=0, so Ollama unloads the model right after answering.
#     If SDXL already occupies the GPU, Ollama falls back to partial CPU offload by itself.
#   - Any OpenAI-compatible /chat/completions endpoint (OpenAI, OpenRouter, LM Studio, llama.cpp server, ...).
#
# Any failure (server down, timeout, bad key) logs a warning and returns the original prompt,
# so generation never breaks because of the rewriter.

import json
import os
import re
import urllib.error
import urllib.request

import modules.config
import modules.flags as flags

DEFAULT_SYSTEM_PROMPT = (
    "You rewrite prompts for an SDXL text-to-image model. "
    "Given a short idea, return ONE improved prompt as a single paragraph of comma-separated phrases, "
    "at most 60 words. Keep every subject, object, count, color, and style the user asked for, and do not "
    "add new main subjects. Add concrete visual detail: setting, composition, camera or art medium, lighting, "
    "color palette, mood, and texture. Prefer vivid, specific nouns and adjectives over generic quality words. "
    "If the user names an artist, medium, or style, keep it. "
    "Output only the prompt. No preamble, no quotes, no lists, no markdown."
)

# Reused only by U/V buttons, so a variation of an image is made from the same rewritten prompt.
_last_rewrites = {}


def _clean(text: str) -> str:
    text = re.sub(r'<think>.*?</think>', '', text, flags=re.DOTALL)  # reasoning models
    text = text.strip().strip('`').strip()
    for prefix in ('prompt:', 'improved prompt:', 'rewritten prompt:'):
        if text.lower().startswith(prefix):
            text = text[len(prefix):]
    text = ' '.join(text.split())
    return text.strip(' "\'')


def _post_json(url: str, payload: dict, headers: dict, timeout: float) -> dict:
    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(url, data=data, method='POST',
                                 headers={'Content-Type': 'application/json', **headers})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode('utf-8'))


def _messages(prompt: str) -> list:
    system_prompt = modules.config.llm_rewrite_system_prompt or DEFAULT_SYSTEM_PROMPT
    return [
        {'role': 'system', 'content': system_prompt},
        {'role': 'user', 'content': prompt},
    ]


def _ollama(prompt: str, seed: int) -> str:
    url = modules.config.llm_rewrite_ollama_url.rstrip('/') + '/api/chat'
    payload = {
        'model': modules.config.llm_rewrite_ollama_model,
        'messages': _messages(prompt),
        'stream': False,
        'keep_alive': 0,  # free VRAM immediately for SDXL
        'options': {'temperature': 0.7, 'seed': seed, 'num_predict': 160},
    }
    out = _post_json(url, payload, {}, modules.config.llm_rewrite_timeout)
    return out['message']['content']


def _openai_compatible(prompt: str, seed: int) -> str:
    model = modules.config.llm_rewrite_openai_model
    if not model:
        raise ValueError('set "llm_rewrite_openai_model" in config.txt')
    api_key = modules.config.llm_rewrite_api_key or os.getenv('OPENAI_API_KEY', '')
    headers = {'Authorization': f'Bearer {api_key}'} if api_key else {}
    url = modules.config.llm_rewrite_openai_base_url.rstrip('/') + '/chat/completions'
    payload = {
        'model': model,
        'messages': _messages(prompt),
        'temperature': 0.7,
        'max_tokens': 160,
        'seed': seed,
    }
    out = _post_json(url, payload, headers, modules.config.llm_rewrite_timeout)
    return out['choices'][0]['message']['content']


def rewrite(prompt: str, mode: str, seed: int = 0, reuse_last: bool = False) -> str:
    """Return the rewritten prompt, or the original prompt if disabled or on any error."""
    if mode not in (flags.llm_rewrite_ollama, flags.llm_rewrite_openai) or prompt.strip() == '':
        return prompt

    key = (mode, prompt)
    if reuse_last and key in _last_rewrites:
        print(f'[LLM Rewrite] Reusing previous rewrite.')
        return _last_rewrites[key]

    seed = int(seed) % (2 ** 31)
    try:
        if mode == flags.llm_rewrite_ollama:
            result = _ollama(prompt, seed)
        else:
            result = _openai_compatible(prompt, seed)
        result = _clean(result)
    except (urllib.error.URLError, TimeoutError, OSError, ValueError, KeyError, IndexError, json.JSONDecodeError) as e:
        detail = ''
        if isinstance(e, urllib.error.HTTPError):
            try:
                detail = e.read().decode('utf-8', errors='replace')[:300]
            except Exception:
                pass
        print(f'[LLM Rewrite] {mode} failed, using original prompt. Reason: {e} {detail}')
        return prompt

    if result == '':
        print('[LLM Rewrite] Empty response, using original prompt.')
        return prompt

    _last_rewrites[key] = result
    if len(_last_rewrites) > 64:
        _last_rewrites.pop(next(iter(_last_rewrites)))
    return result
