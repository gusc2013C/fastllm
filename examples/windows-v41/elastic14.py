"""Probe the single-user lab service with unrelated tables and check slot return."""
import json
from pathlib import Path
import re
import subprocess
import threading
import time
import requests

root = Path.home() / 'AI/DeepSeek-1214'
log = root / 'bank41.log'

def check(tag, rows, item):
    base = 270 + 19 * tag
    table = '\n'.join(f'ID{k:03} ready={base+3*k} queued={k*7} state=ok' for k in range(rows))
    messages = [
        dict(role='system', content=f'仅使用本分区 {tag} 数据。只输出数字。\n'+table),
        dict(role='user', content=f'ID{item:03} 的 ready 是多少？')
    ]
    offset = log.stat().st_size
    samples = []
    done = threading.Event()
    def monitor():
        while not done.is_set():
            x = subprocess.check_output(['nvidia-smi','--query-gpu=memory.free','--format=csv,noheader,nounits'])
            samples.append(int(x.splitlines()[0]))
            done.wait(.20)
    t = threading.Thread(target=monitor)
    t.start()
    start = time.monotonic()
    try:
        r = requests.post('http://127.0.0.1:19124/v1/chat/completions',
                          json=dict(model='deepseek-v4.1-flash-1214', messages=messages,
                                    temperature=0, max_tokens=18), timeout=180)
        r.raise_for_status()
        reply = r.json()
    finally:
        done.set()
        t.join()
    with log.open('rb') as f:
        f.seek(offset)
        tail = f.read().decode(errors='replace')
    loans = re.findall(r'\[Elastic41\] rows=(\d+) capacity=(\d+)',tail)
    returns = re.findall(r'\[Elastic41\] returned, decode slots=(\d+)',tail)
    result = dict(tag=tag, tokens=reply['usage']['prompt_tokens'],
                  correct=reply['choices'][0]['message']['content'].strip()==str(base+3*item),
                  elapsed=round(time.monotonic()-start,3),loans=loans,returns=returns,free_min=min(samples))
    print(result,flush=True)
    with (root/'elastic14.jsonl').open('a') as f:
        f.write(json.dumps(result)+'\n')
    assert result['correct'] and len(loans)==len(returns)>0
    assert 'exhausted' not in tail and 'unavailable' not in tail

if __name__=='__main__':
    for tag,(rows,item) in enumerate([(102,9),(241,12),(310,8),(107,3)],1):
        check(tag,rows,item)
