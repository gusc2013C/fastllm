import requests,json,time,hashlib,sys
from pathlib import Path
root=Path.home()/'AI/DeepSeek-1214'
import re
def one(label,n,mode,length=160):
  tmp=root/'mode13.tmp'
  tmp.write_text(str(mode));tmp.replace(root/'mode13.txt')
  log=root/'bank41.log'
  offset=log.stat().st_size
  text=["请只输出 Python 代码。写一个线程安全的、支持 TTL、LRU 淘汰、失效自动重算的缓存类，带类型注解、docstring 和 pytest 单元测试。",
        "用中文分步骤解释，如何在 Windows 上定位 Python 服务的内存泄漏并区分堆内存、文件映射和驱动分配。给出具体例子和排查顺序。",
        "用 Rust 写出一个异步 HTTP 重试客户端，支持超时和退避，附测试，只输出代码。"][n]
  body=dict(model='deepseek-v4.1-flash-1214',messages=[dict(role='user',content=text)],temperature=0,max_tokens=length,stream=True,stream_options={'include_usage':True})
  first=None
  out=''
  stamp=time.time()
  t=time.perf_counter()
  with requests.post('http://127.0.0.1:19124/v1/chat/completions',json=body,stream=True,timeout=180) as r:
   r.raise_for_status()
   for line in r.iter_lines(chunk_size=1):
    if not line.startswith(b'data: ') or line[6:]==b'[DONE]':continue
    o=json.loads(line[6:])
    if o.get('usage'):usage=o['usage']
    for x in o.get('choices',[]):
     s=x['delta'].get('content') or ''
     if s and first is None:first=time.perf_counter()
     out+=s
  end=time.perf_counter()
  assert first and usage['completion_tokens']==length,usage
  res=dict(label=label,case=n,tokens=length,first=round(first-t,3),elapsed=round(end-t,3),tps=round((length-1)/(end-first),2),hash=hashlib.sha256(out.encode()).hexdigest()[:16])
  time.sleep(.09)
  with log.open('rb') as f:
   f.seek(offset)
   data=f.read().decode(errors='replace')
  def values(tag,width):
   return [list(map(float,l.split())) for l in re.findall(r'\['+tag+r'13\] ([0-9. ]+)',data) if len(l.split())==width]
  steps=values('Step',5);boxes=values('Box',9);adm=values('Adm',2)
  res.update(steps=steps,boxes=boxes,adm=adm,mode=mode,stamp=stamp)
  z=[v for v in boxes if v[0]==40 and v[1]>1]
  print(label,n,mode,res['tps'],len(steps),len(z),round(100*sum(v[3] for v in z)/max(1,sum(v[2] for v in z)),1),round(sum(v[8] for v in z)/1000/max(1,len(z)),2),sorted(set(v[0] for v in steps)),flush=True)
  with (root/'matrix13.jsonl').open('a') as f:f.write(json.dumps(res)+'\n')
  assert steps and all(v[0]==mode for v in steps), (label,mode,len(steps))
  assert sum(1+s[2] for s in steps)==length-1
  return res

def suite(tag):
 one('warm'+tag,0,0,96)
 for n in range(3):one('size'+tag,n,0,160)
 for n,order in enumerate([[0,1,2,4],[4,2,1,0],[2,0,4,1]]):
  for mode in order:one('matrix'+tag,n,mode,144)
 for n in (2,1,0):one('size'+tag,n,0,160)
 (root/'mode13.txt').write_text('0')
 print('complete',tag,flush=True)
