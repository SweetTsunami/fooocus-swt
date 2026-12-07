"""
fooocus-swt: searchable gallery page for everything Fooocus has saved.

Runs as its own small web server (standard library only, Pillow optional for thumbnails),
so it works while Fooocus is stopped and cannot break generation.

Data source: the per-day outputs/YYYY-MM-DD/log.html that Fooocus already writes for every image.
Each entry there carries the full parameter JSON (the "Copy to Clipboard" button), so no extra
index is needed and old images are included automatically.

Usage:
    python extras/swt_gallery.py [--port 7866] [--listen] [--outputs PATH]
or launchers/run_gallery.bat on Windows.
"""

import argparse
import json
import mimetypes
import os
import re
import sys
import threading
import urllib.parse
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'swt_gallery.html')
IMAGE_EXTENSIONS = ('.png', '.jpg', '.jpeg', '.webp')
THUMB_SIZE = 512
DAY_FOLDER = re.compile(r'^\d{4}-\d{2}-\d{2}$')
CLIPBOARD = re.compile(r"to_clipboard\('([^']*)'\)")
HREF = re.compile(r'<a href="([^"]+)"')


def resolve_outputs(cli_value):
    if cli_value:
        return os.path.abspath(cli_value)
    config_path = os.environ.get('config_path', os.path.join(ROOT, 'config.txt'))
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            configured = json.load(f).get('path_outputs')
        if isinstance(configured, str) and os.path.isdir(configured):
            return os.path.abspath(configured)
    except Exception:
        pass
    return os.path.join(ROOT, 'outputs')


def parse_log(day, html):
    """Turn one log.html into gallery entries. Newest first, like the log itself."""
    entries = []
    for chunk in html.split('<div id="')[1:]:
        href = HREF.search(chunk)
        if href is None:
            continue
        file_name = urllib.parse.unquote(href.group(1))
        meta = {}
        clip = CLIPBOARD.search(chunk)
        if clip is not None:
            try:
                meta = json.loads(urllib.parse.unquote(clip.group(1)))
            except Exception:
                meta = {}
        entries.append({
            'path': f'{day}/{file_name}',
            'day': day,
            'file': file_name,
            'prompt': str(meta.get('prompt', '') or ''),
            'negative_prompt': str(meta.get('negative_prompt', '') or ''),
            'styles': str(meta.get('styles', '') or ''),
            'base_model': str(meta.get('base_model', '') or ''),
            'seed': str(meta.get('seed', '') or ''),
            'resolution': str(meta.get('resolution', '') or ''),
            'mj_action': str(meta.get('mj_action', '') or ''),
            'meta': meta,
        })
    return entries


class Library:
    """Caches parsed logs and only re-reads a day when its log.html changed."""

    def __init__(self, outputs):
        self.outputs = outputs
        self.cache = {}  # day -> (mtime, entries)
        self.lock = threading.Lock()

    def entries(self):
        with self.lock:
            days = sorted((d for d in os.listdir(self.outputs) if DAY_FOLDER.match(d)), reverse=True) \
                if os.path.isdir(self.outputs) else []
            result = []
            for day in days:
                log_path = os.path.join(self.outputs, day, 'log.html')
                if not os.path.isfile(log_path):
                    continue
                mtime = os.path.getmtime(log_path)
                cached = self.cache.get(day)
                if cached is None or cached[0] != mtime:
                    with open(log_path, 'r', encoding='utf-8', errors='replace') as f:
                        cached = (mtime, parse_log(day, f.read()))
                    self.cache[day] = cached
                folder = os.path.join(self.outputs, day)
                result += [e for e in cached[1] if os.path.isfile(os.path.join(folder, e['file']))]
            return result

    def safe_path(self, relative):
        """Map 'YYYY-MM-DD/name.png' to a real file inside outputs, or None."""
        relative = urllib.parse.unquote(relative)
        parts = relative.split('/')
        if len(parts) != 2 or not DAY_FOLDER.match(parts[0]) or not parts[1].lower().endswith(IMAGE_EXTENSIONS):
            return None
        full = os.path.realpath(os.path.join(self.outputs, parts[0], parts[1]))
        if os.path.commonpath([full, os.path.realpath(self.outputs)]) != os.path.realpath(self.outputs):
            return None
        return full if os.path.isfile(full) else None

    def thumbnail(self, full):
        try:
            from PIL import Image
        except ImportError:
            return full
        thumbs = os.path.join(self.outputs, '.swt_thumbs', os.path.basename(os.path.dirname(full)))
        thumb = os.path.join(thumbs, os.path.splitext(os.path.basename(full))[0] + '.webp')
        if os.path.isfile(thumb) and os.path.getmtime(thumb) >= os.path.getmtime(full):
            return thumb
        try:
            os.makedirs(thumbs, exist_ok=True)
            with Image.open(full) as im:
                im = im.convert('RGB')
                im.thumbnail((THUMB_SIZE, THUMB_SIZE))
                im.save(thumb, 'WEBP', quality=82)
            return thumb
        except Exception as e:
            print(f'[SWT Gallery] Thumbnail failed for {full}: {e}')
            return full


def make_handler(library):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            pass  # keep the console quiet

        def send_bytes(self, body, content_type, cache=False):
            self.send_response(200)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'max-age=86400' if cache else 'no-store')
            self.end_headers()
            self.wfile.write(body)

        def send_file(self, path):
            with open(path, 'rb') as f:
                body = f.read()
            self.send_bytes(body, mimetypes.guess_type(path)[0] or 'application/octet-stream', cache=True)

        def do_GET(self):
            route = urllib.parse.urlparse(self.path).path
            try:
                if route in ('/', '/index.html'):
                    with open(PAGE_PATH, 'rb') as f:
                        return self.send_bytes(f.read(), 'text/html; charset=utf-8')
                if route == '/api/images':
                    body = json.dumps(library.entries(), ensure_ascii=False).encode('utf-8')
                    return self.send_bytes(body, 'application/json; charset=utf-8')
                for prefix in ('/img/', '/thumb/'):
                    if route.startswith(prefix):
                        full = library.safe_path(route[len(prefix):])
                        if full is None:
                            break
                        return self.send_file(library.thumbnail(full) if prefix == '/thumb/' else full)
                self.send_error(404)
            except (BrokenPipeError, ConnectionResetError):
                pass

    return Handler


def main():
    parser = argparse.ArgumentParser(description='fooocus-swt gallery')
    parser.add_argument('--port', type=int, default=7866)
    parser.add_argument('--listen', action='store_true', help='Listen on all interfaces, not only this PC.')
    parser.add_argument('--outputs', type=str, default=None, help='Fooocus outputs folder (default: from config.txt).')
    args = parser.parse_args()

    outputs = resolve_outputs(args.outputs)
    host = '0.0.0.0' if args.listen else '127.0.0.1'
    server = ThreadingHTTPServer((host, args.port), make_handler(Library(outputs)))
    print(f'[SWT Gallery] Reading {outputs}')
    print(f'[SWT Gallery] Open http://127.0.0.1:{args.port}/  (Ctrl+C to stop)')
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == '__main__':
    sys.exit(main())
