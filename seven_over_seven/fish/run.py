#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fish/run.py — Fish Audio helper (runs in GitHub Actions; the dev sandbox cannot reach api.fish.audio).

Commands:
  search <lang> <query> [page_size]   -> search the public voice library, print a small table
  audition <plan.json>                -> render audition clips into out/  (see plan format below)
  probe                               -> print account/models info (GET /model?self=true)

ENV: FISH_API_KEY (required)   FISH_MODEL (default s3-pro-free)
Plan JSON: [{"voice": "<reference_id>", "label": "salem_A", "text": "...", "tags": "salem"}, ...]
Optional per item: "model": "drama-3", "format": "mp3", "speed": 1.0, "tags": "x" (name hint prefix)
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request

KEY = os.environ.get('FISH_API_KEY', '').strip()
MODEL = os.environ.get('FISH_MODEL', 's3-pro-free')
BASE = 'https://api.fish.audio'


def req(method, path, body=None, raw=False, timeout=120):
    url = BASE + path
    data = None
    headers = {'Authorization': 'Bearer ' + KEY}
    if body is not None:
        data = json.dumps(body, ensure_ascii=False).encode('utf-8')
        headers['Content-Type'] = 'application/json'
    if path.startswith('/v1/tts'):
        headers['model'] = body.pop('_model', MODEL) if isinstance(body, dict) else MODEL
    r = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            b = resp.read()
    except urllib.error.HTTPError as e:
        msg = e.read()[:500].decode('utf-8', 'replace')
        raise SystemExit(f'HTTP {e.code} on {path}: {msg}')
    if raw:
        return b
    return json.loads(b.decode('utf-8'))


def cmd_probe():
    print('model:', MODEL)
    try:
        d = req('GET', '/model?self=true&page_size=5')
        print('self voices total:', d.get('total'))
        for it in d.get('items', [])[:5]:
            print('  -', it.get('_id'), '|', it.get('title'))
    except SystemExit as e:
        print('probe failed:', e)
    print('OK')


def cmd_verify(voices):
    """Check each reference_id (GET /model/{id}) + account credits. No TTS is generated."""
    print('model env:', MODEL)
    ok = 0
    for profile, ref in voices.items():
        try:
            d = req('GET', f'/model/{ref}')
            title = d.get('title') or d.get('name')
            langs = ','.join(d.get('languages') or [])
            print(f"VOICE {profile}: ref={ref} | title={title} | type={d.get('type')} | state={d.get('state')} | languages={langs}")
            ok += 1
        except SystemExit as e:
            print(f"VOICE {profile}: ref={ref} | FAIL {e}")
        except Exception as e:
            print(f"VOICE {profile}: ref={ref} | ERROR {type(e).__name__}: {e}")
    try:
        c = req('GET', '/wallet/self/api-credit?check_free_credit=true')
        print('CREDITS:', json.dumps(c, ensure_ascii=False)[:1000])
    except SystemExit as e:
        print('CREDITS FAIL:', e)
    except Exception as e:
        print(f'CREDITS ERROR {type(e).__name__}: {e}')
    print(f'verify done: {ok}/{len(voices)} voices OK')


def cmd_search(lang, query, page_size=20):
    q = urllib.parse.urlencode({'title': query, 'page_size': page_size, 'sort_by': 'task_count'})
    if lang and lang != '-':
        q += '&language=' + urllib.parse.quote(lang)
    d = req('GET', '/model?' + q)
    print('total', d.get('total'))
    for it in d.get('items', []):
        langs = ','.join(it.get('languages') or [])
        tags = ','.join(it.get('tags') or [])
        print(f"{it.get('_id')} | {it.get('title')} | langs={langs} | tags={tags} | like={it.get('like_count')} | use={it.get('task_count')}")


def cmd_audition(plan_path):
    plan = json.load(open(plan_path, encoding='utf-8'))
    for i, it in enumerate(plan):
        label = it['label']
        text = it['text']
        outdir = it.get('outdir') or 'out'
        os.makedirs(outdir, exist_ok=True)
        ext = it.get('format', 'mp3')
        takes = int(it.get('takes') or 1)
        made_any = False
        for tk in range(takes):
            base = f"{label}_t{tk}" if takes > 1 else label
            fn = os.path.join(outdir, f"{base}.{ext}" if it.get('outdir') else f"{i:02d}_{base}.{ext}")
            if os.path.exists(fn) and os.path.getsize(fn) > 2000:
                continue
            body = {'text': text, 'reference_id': it['voice'], 'format': ext}
            if it.get('model'):
                body['_model'] = it['model']
            if it.get('speed'):
                body['prosody'] = {'speed': float(it['speed']), 'volume': 0}
            if it.get('language'):
                body['language'] = it['language']
            if it.get('temperature') is not None:
                body['temperature'] = float(it['temperature'])
            if it.get('top_p') is not None:
                body['top_p'] = float(it['top_p'])
            if it.get('repetition_penalty') is not None:
                body['repetition_penalty'] = float(it['repetition_penalty'])
            if it.get('seed') is not None:
                body['seed'] = int(it['seed']) + tk
            for attempt in range(3):
                try:
                    audio = req('POST', '/v1/tts', body, raw=True)
                    open(fn, 'wb').write(audio)
                    print(f'OK {fn} {len(audio)} bytes  voice={it["voice"]}')
                    made_any = True
                    break
                except SystemExit as e:
                    print(f'FAIL {base} attempt {attempt+1}: {e}')
                    time.sleep(2.0)
            time.sleep(0.25)
        continue
        # (legacy single-pass path below is not used anymore)
        body = {'text': text, 'reference_id': it['voice'], 'format': ext}
        if it.get('model'):
            body['_model'] = it['model']
        if it.get('speed'):
            body['prosody'] = {'speed': float(it['speed']), 'volume': 0}
        if it.get('language'):
            body['language'] = it['language']
        # sampling stability (keep the same voice identity across lines)
        if it.get('temperature') is not None:
            body['temperature'] = float(it['temperature'])
        if it.get('top_p') is not None:
            body['top_p'] = float(it['top_p'])
        if it.get('seed') is not None:
            body['seed'] = int(it['seed'])
        if it.get('repetition_penalty') is not None:
            body['repetition_penalty'] = float(it['repetition_penalty'])
        ok = False
        for attempt in range(3):
            try:
                audio = req('POST', '/v1/tts', body, raw=True)
                open(fn, 'wb').write(audio)
                print(f'OK {fn} {len(audio)} bytes  voice={it["voice"]}')
                ok = True
                break
            except SystemExit as e:
                print(f'FAIL {label} attempt {attempt+1}: {e}')
                time.sleep(2.0)
        time.sleep(0.35)
    print('done')


def cmd_audition_par(plan_path, workers=4):
    """Parallel version of cmd_audition for large batches (Last Shift Below game).

    Same request shape/settings as the sequential audition, but items run in a
    thread pool. A failed request (e.g. HTTP 429 rate-limit, which the server
    rejected before generation) is retried with backoff. Files that already
    exist (>2000 bytes, e.g. committed by a previous batch) are skipped, so a
    run can be safely resumed by re-pushing the same plan.
    """
    from concurrent.futures import ThreadPoolExecutor, as_completed
    import random
    import threading
    plan = json.load(open(plan_path, encoding='utf-8'))
    lock = threading.Lock()

    def one(it):
        label = it['label']
        outdir = it.get('outdir') or 'out'
        os.makedirs(outdir, exist_ok=True)
        ext = it.get('format', 'mp3')
        fn = os.path.join(outdir, f"{label}.{ext}")
        if os.path.exists(fn) and os.path.getsize(fn) > 2000:
            return (label, 'SKIP', fn)
        body = {'text': it['text'], 'reference_id': it['voice'], 'format': ext}
        if it.get('speed'):
            body['prosody'] = {'speed': float(it['speed']), 'volume': 0}
        if it.get('language'):
            body['language'] = it['language']
        if it.get('temperature') is not None:
            body['temperature'] = float(it['temperature'])
        if it.get('top_p') is not None:
            body['top_p'] = float(it['top_p'])
        last = ''
        for attempt in range(5):
            try:
                audio = req('POST', '/v1/tts', dict(body), raw=True)
                open(fn, 'wb').write(audio)
                return (label, f'OK {len(audio)}b', fn)
            except SystemExit as e:
                last = str(e)
                wait = 20 * (attempt + 1) + random.uniform(0, 5)
                with lock:
                    print(f'FAIL {label} attempt {attempt+1}: {e} (retry in {wait:.0f}s)', flush=True)
                time.sleep(wait)
            except Exception as e:
                last = f'{type(e).__name__}: {e}'
                time.sleep(10 * (attempt + 1))
        return (label, f'FAIL {last}', fn)

    workers = int(workers or 4)
    print(f'parallel audition: {len(plan)} items, workers={workers}', flush=True)
    results = []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(one, it): it['label'] for it in plan}
        for fut in as_completed(futs):
            r = fut.result()
            results.append(r)
            with lock:
                print(f'{r[1]} {r[2]}', flush=True)
    ok = sum(1 for r in results if r[1].startswith('OK') or r[1] == 'SKIP')
    print(f'par done: {ok}/{len(plan)} ok')


def cmd_search_many(path):
    spec = json.load(open(path, encoding='utf-8'))
    os.makedirs('logs', exist_ok=True)
    out = []
    for i, q in enumerate(spec):
        try:
            d = _search_raw(q.get('lang', '-'), q.get('query', ''), int(q.get('page_size', 30)),
                           q.get('tag'), q.get('sort_by', 'task_count'))
        except SystemExit as e:
            out.append(f"## {q} -> FAIL {e}")
            continue
        out.append(f"## {q} -> total={d.get('total')}")
        for it in d.get('items', []):
            out.append(json.dumps({
                'id': it.get('_id'), 'title': it.get('title'), 'desc': (it.get('description') or '')[:200],
                'tags': it.get('tags'), 'langs': it.get('languages'), 'like': it.get('like_count'),
                'use': it.get('task_count'), 'vis': it.get('visibility'),
                'sample': it.get('sample_audio') or it.get('samples') or None,
            }, ensure_ascii=False))
        out.append('')
    open('logs/search_many.txt', 'w', encoding='utf-8').write('\n'.join(out))
    print('\n'.join(out)[:8000])
    print('search_many written', len(out), 'lines')


def cmd_run(path):
    """Run a command json: {"cmd":"search","lang":"ar","query":"...","page_size":30} or {"cmd":"audition","plan":"plan.json"}"""
    c = json.load(open(path, encoding='utf-8'))
    print('cmd json:', c)
    kind = c.get('cmd', 'probe')
    if kind == 'search':
        cmd_search(c.get('lang', '-'), c.get('query', ''), int(c.get('page_size', 30)))
    elif kind == 'audition':
        cmd_audition(c.get('plan', 'plan.json'))
    elif kind == 'search_many':
        cmd_search_many(c.get('spec', 'search_many.json'))
    elif kind == 'verify':
        cmd_verify(c.get('voices', {}))
    elif kind == 'game_batch':
        cmd_audition_par(c.get('plan', 'plan.json'), c.get('workers', 4))
    elif kind == 'tts':
        # single tts: {"cmd":"tts","voice":"id","text":"...","label":"x","model":"s3-pro-free"}
        cmd_audition([c])
    else:
        cmd_probe()


if __name__ == '__main__':
    # key can come from env or from a file (CI secret file)
    if not KEY:
        for f in ('/run/secrets/FISH_API_KEY', 'fish_key.txt', '../fish_key.txt'):
            if os.path.exists(f):
                KEY = open(f).read().strip()
                break
    if not KEY:
        raise SystemExit('FISH_API_KEY not set')
    cmd = sys.argv[1]
    if cmd == 'probe':
        cmd_probe()
    elif cmd == 'search':
        cmd_search(sys.argv[2] if len(sys.argv) > 2 else '-', sys.argv[3] if len(sys.argv) > 3 else '', int(sys.argv[4]) if len(sys.argv) > 4 else 20)
    elif cmd == 'audition':
        cmd_audition(sys.argv[2])
    elif cmd == 'run':
        cmd_run(sys.argv[2])
    else:
        raise SystemExit('unknown cmd')
