from pathlib import Path
import os,sys,subprocess,ctypes,socket,time,json
root=Path.home()/'AI/DeepSeek-1214'
os.chdir(root)
assert 'ALL VERIFIED' in (root/'download.log').read_text()
subprocess.check_call([sys.executable,'ssd-layout.py'])
class Memory(ctypes.Structure):
 _fields_=[('size',ctypes.c_ulong),('used',ctypes.c_ulong)]+[(x,ctypes.c_ulonglong) for x in 'total free swap avail virtual availvirtual ex'.split()]
mem=Memory()
mem.size=ctypes.sizeof(mem)
assert ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem))
gpu=int(subprocess.check_output(['nvidia-smi','--query-gpu=memory.free','--format=csv,noheader,nounits']).strip())
print('Before start',mem.free/2**30,gpu)
sys.path.insert(0,str(root))
import bankowner
hot=False
if bankowner.state.exists():
 owner=json.loads(bankowner.state.read_text())
 hot=bankowner.ready(owner['prefix'])
 if not hot:raise RuntimeError('Incomplete bank; stop the worker and release this bank first')
minimum=(14 if hot else 260)*2**30
for attempt in range(120):
 if mem.free>=minimum and gpu>=39000:break
 time.sleep(1)
 ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem))
 gpu=int(subprocess.check_output(['nvidia-smi','--query-gpu=memory.free','--format=csv,noheader,nounits']).strip())
if mem.free<minimum or gpu<39000:raise RuntimeError('Insufficient available RAM or GPU, check active tasks')
with socket.socket() as s:s.bind(('127.0.0.1',19124))
sys.path.insert(0,str(root))
import hashlib
if not bankowner.state.exists():
 with open('bankhold.log','ab') as log:
  subprocess.Popen([sys.executable,'-u','bankowner.py'],stdin=subprocess.DEVNULL,stdout=log,stderr=log,creationflags=subprocess.CREATE_BREAKAWAY_FROM_JOB|subprocess.CREATE_NEW_PROCESS_GROUP|subprocess.CREATE_NO_WINDOW)
 for _ in range(60):
  if bankowner.state.exists():break
  time.sleep(.5)
meta=json.loads(bankowner.state.read_text())
if meta['stamp']!=bankowner.stamp() or meta['schema']!=1 or meta['size']!=bankowner.size:
 raise RuntimeError('Different checkpoint or memory layout. Stop bank owner before rebuilding.')
prefix=meta['prefix']
reuse=bankowner.ready(prefix)
env=os.environ.copy()
env['FT41_BANK1']=prefix
env['FT41_DIRECT_WEIGHTS']='1'
if reuse:env['FT41_REUSE1']='1'
else:env.pop('FT41_REUSE1',None)
print('bank mode', 'reuse' if reuse else 'cold', time.ctime(),flush=True)
env.update(FT41_SHORT_BOOT='1',FT41_REBALANCE='1',FT41_SPREAD='1',FT41_LEARN_PREFIX='1',FASTLLM_DSV41_PREFIX_CACHE_DEBUG='1',FT41_USER_MARKER='128803',FT41_DRAFT_TILES='1',FT41_CPU_MISSES='1',FT_PINNED_WEIGHT='0',FT_THREADS='48',FASTLLM_ACTIVATE_NUMA='ON',FASTLLM_DSV41_MOE_CACHE_TRACE='1',PYTHONUTF8='1',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
cmd=['fast/Scripts/python.exe','-u','-X','utf8','startbank12.py','server',str(root/'ssd-model'),'--model_name','deepseek-v4.1-flash-1214','--host','127.0.0.1','--port','19124','--device','cuda:0','--moe_device','numa','--ngram_device','disk','--dtype','auto','--threads','48','--fast_prefill','--draft_gpu_resident','1','--max_batch','1','--max_context_length','8192','--chunked_prefill_size','4096','--dspark','5','--moe_cuda_cache','21g','--cuda_shared_expert','true']
print(cmd,flush=True)
with open('bank41.log','ab') as log:
 offset=log.tell()
 log.write(('\n[Start] '+time.ctime()+' reuse='+str(reuse)+'\n').encode());log.flush()
 proc=subprocess.Popen(cmd,env=env,stdin=subprocess.DEVNULL,stdout=log,stderr=log,creationflags=subprocess.CREATE_BREAKAWAY_FROM_JOB|subprocess.CREATE_NEW_PROCESS_GROUP|subprocess.CREATE_NO_WINDOW)
(root/'pid.txt').write_text(str(proc.pid))
print(proc.pid)

if not (root/'keeper.pid').exists():
 with open('keeper41.log','ab') as log:
  subprocess.Popen([sys.executable,'-u','keeper41.py'],stdin=subprocess.DEVNULL,stdout=log,stderr=log,creationflags=subprocess.CREATE_BREAKAWAY_FROM_JOB|subprocess.CREATE_NEW_PROCESS_GROUP|subprocess.CREATE_NO_WINDOW)
