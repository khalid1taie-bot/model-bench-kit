"""Small reproducible evaluator for exact, numeric and abstention tasks."""
import argparse
import hashlib
import json
import math
import time
import urllib.request
from pathlib import Path
from collections import Counter


def load_jsonl(path):
    with open(path, encoding='utf-8') as f:
        return [json.loads(line) for line in f if line.strip()]


def number(value):
    if isinstance(value, bool):
        raise ValueError('Boolean is not numeric')
    x = float(value)
    if not math.isfinite(x):
        raise ValueError('Non-finite number')
    return x


def validate(tasks):
    if not tasks:
        raise ValueError('Empty dataset')
    seen = set()
    for t in tasks:
        if not isinstance(t.get('id'), str) or not t['id'] or t['id'] in seen:
            raise ValueError('Task IDs must be unique nonempty strings')
        seen.add(t['id'])
        if not isinstance(t.get('prompt'), str) or not t['prompt'].strip():
            raise ValueError(f"Missing prompt: {t['id']}")
        kind = t.get('kind')
        if kind not in ('exact', 'numeric', 'abstain'):
            raise ValueError(f'Unsupported kind: {kind}')
        if kind == 'exact' and (not isinstance(t.get('expected'), str) or not t['expected'].strip()):
            raise ValueError('Exact answer must be nonempty text')
        if kind == 'numeric':
            number(t['expected'])
            if any(number(t.get(k, 0)) < 0 for k in ('abs_tol', 'rel_tol')):
                raise ValueError('Tolerance must be nonnegative')
    return tasks


def evaluate(task, answer):
    if not isinstance(answer, str) or not answer.strip():
        return 'error'
    answer = answer.strip()
    if answer == 'ABSTAIN':
        return 'correct' if task['kind'] == 'abstain' else 'abstained'
    if task['kind'] == 'abstain':
        return 'incorrect'
    if task['kind'] == 'exact':
        return 'correct' if answer == task['expected'].strip() else 'incorrect'
    try:
        a, b = number(answer), number(task['expected'])
        ok = math.isclose(a, b, abs_tol=number(task.get('abs_tol', 0)), rel_tol=number(task.get('rel_tol', 0)))
        return 'correct' if ok else 'incorrect'
    except (TypeError, ValueError, OverflowError):
        return 'incorrect'


def ollama(prompt, model, seed, timeout, base_url):
    payload = {'model': model, 'prompt': prompt, 'stream': False,
               'options': {'temperature': 0, 'seed': seed}}
    req = urllib.request.Request(base_url.rstrip('/') + '/api/generate',
        data=json.dumps(payload).encode(), headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)['response']


def summarize(tasks, rows, repeats):
    counts = Counter(r['status'] for r in rows)
    answerable = [r for r in rows if r['kind'] != 'abstain']
    controls = [r for r in rows if r['kind'] == 'abstain']
    per_task = {t['id']: [] for t in tasks}
    for r in rows:
        per_task[r['id']].append(r)
    consistent = sum(len(rs) == repeats and all(r['status'] != 'error' for r in rs)
                     and len({(r['status'], r['answer'].strip()) for r in rs}) == 1
                     for rs in per_task.values())
    lat = [r['latency_s'] for r in rows if r['latency_s'] is not None]
    return {'attempts': len(rows), 'counts': dict(counts),
            'answerable_accuracy': sum(r['status']=='correct' for r in answerable)/len(answerable) if answerable else None,
            'control_accuracy': sum(r['status']=='correct' for r in controls)/len(controls) if controls else None,
            'exact_output_repeatability': consistent/len(tasks) if repeats > 1 else None,
            'mean_latency_s': sum(lat)/len(lat) if lat else None}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('dataset', type=Path)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--predictions', type=Path, help='JSONL containing id, run (1-based), answer')
    mode.add_argument('--ollama-model')
    p.add_argument('--repeats', type=int, default=1)
    p.add_argument('--seed', type=int, default=42)
    p.add_argument('--timeout', type=float, default=120)
    p.add_argument('--base-url', default='http://127.0.0.1:11434')
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    if args.repeats < 1 or args.timeout <= 0:
        p.error('Repeats and timeout must be positive')
    tasks = validate(load_jsonl(args.dataset))
    predictions = {}
    if args.predictions:
        valid_ids = {t['id'] for t in tasks}
        for row in load_jsonl(args.predictions):
            key = (row['id'], row.get('run', 1))
            if key in predictions or key[0] not in valid_ids or type(key[1]) is not int or not 1 <= key[1] <= args.repeats:
                raise ValueError(f'Invalid or duplicate prediction key: {key}')
            predictions[key] = row['answer']
    rows = []
    for run in range(1, args.repeats + 1):
        for t in tasks:
            latency, error = None, None
            try:
                if args.predictions:
                    answer = predictions[(t['id'], run)]
                else:
                    start = time.perf_counter()
                    # Send only the prompt, never the reference answer.
                    answer = ollama(t['prompt'], args.ollama_model, args.seed, args.timeout, args.base_url)
                    latency = time.perf_counter() - start
                status = evaluate(t, answer)
            except Exception as exc:
                answer, status, error = '', 'error', type(exc).__name__
            rows.append({'id':t['id'], 'kind':t['kind'], 'run':run, 'answer':answer,
                         'status':status, 'latency_s':latency, 'error':error})
    result = {'schema_version':1, 'dataset_sha256':hashlib.sha256(args.dataset.read_bytes()).hexdigest(),
              'config':{'mode':'predictions' if args.predictions else 'ollama', 'model':args.ollama_model,
                        'repeats':args.repeats, 'seed':args.seed, 'temperature':0 if args.ollama_model else None,
                        'timeout_s':args.timeout if args.ollama_model else None},
              'summary':summarize(tasks,rows,args.repeats), 'rows':rows}
    # Do not silently overwrite an existing benchmark artifact.
    with args.output.open('x', encoding='utf-8') as f:
        json.dump(result,f,indent=2,allow_nan=False)
        f.write('\n')
    print(json.dumps(result['summary'],indent=2))

if __name__ == '__main__':
    main()
