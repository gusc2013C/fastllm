"""Windows-only 1214 cache lifecycle. Run as the same Windows user/session."""
from pathlib import Path
import os, sys, json, time, subprocess, re
import bankowner as owner
os.chdir(owner.root)
root=owner.root
log=root/'bank41.log'
def listener():
 rows=subprocess.check_output(['netstat','-ano','-p','tcp']).decode('ascii','ignore').splitlines()
 return [s.split() for s in rows if len(s.split())==5 and s.split()[1]=='127.0.0.1:19124']
def state():
 if not owner.state.exists():return None
 m=json.loads(owner.state.read_text())
 if m['schema']!=1 or m['size']!=owner.size or not owner.ready(m['prefix']):return None
 if m['stamp']!=owner.stamp():raise RuntimeError('checkpoint changed, do not reuse this bank')
 return m
def last(offset=0):
 if not log.exists():return ''
 with log.open('rb') as f:
  f.seek(offset)
  return f.read().split(b'[Start]')[-1].decode(errors='replace')
def restart(stoponly=False):
 if not stoponly and not state():raise RuntimeError('No complete, compatible expert bank')
 rows=listener()
 pids=[int(r[4]) for r in rows if r[3]=='LISTENING']
 if len(pids)!=1 or any(r[3] not in ('LISTENING','TIME_WAIT') for r in rows):
  raise RuntimeError('Missing listener or active connections, retry when idle')
 pid=pids[0]
 if 'Started server process [%d]'%pid not in last():
  raise RuntimeError('listener does not belong to bank41')
 for f in ['bank41.py','startbank12.py','ft89bank12/ftllm/fastllm_tools.dll']:
  if not Path(f).is_file():raise FileNotFoundError(f)
 print('Stopping idle bank41 worker',pid,flush=True)
 subprocess.run(['powershell','-NoProfile','-Command',"$p=Get-Process -Id "+str(pid)+" -ErrorAction Stop; if ($p.ProcessName -ne 'python'){exit 1}; Stop-Process -InputObject $p -ErrorAction Stop"],check=True)
 for _ in range(120):
  if not any(r[3]=='LISTENING' for r in listener()):break
  time.sleep(1)
def clear_after_reboot():
 import ctypes
 tick=ctypes.windll.kernel32.GetTickCount64
 tick.restype=ctypes.c_ulonglong
 boot=time.time()-tick()/1000-120
 for f in (owner.state, owner.stop, root/'keeper.pid', root/'keeper.stop'):
  if f.exists() and f.stat().st_mtime<boot:
   f.rename(f.with_name(f.name+'.previous-'+str(time.time_ns())))
def start():
 clear_after_reboot()
 if any(r[3]=='LISTENING' for r in listener()):raise RuntimeError('Port in use')
 if owner.state.exists() and not state():raise RuntimeError('Cache not ready. Check bankhold.log before rebuilding')
 off=log.stat().st_size if log.exists() else 0
 subprocess.run([sys.executable,'-u','bank41.py'],check=True)
 for i in range(600):
  if any(r[3]=='LISTENING' for r in listener()):
   s=last(off)
   if ('[Bank41] stored=30720 reused=0' not in s and '[Bank41] stored=0 reused=30720' not in s) or not state():
    raise RuntimeError('Listener active but cache validation failed')
   print('Ready',time.ctime(),flush=True)
   return
  time.sleep(2)
 raise RuntimeError('Startup timeout; check bank41.log')
if __name__=='__main__':
 op=sys.argv[1] if len(sys.argv)==2 else 'status'
 if op=='stop':restart(True)
 elif op=='restart':
  t=time.monotonic();restart();start();print('restart seconds',round(time.monotonic()-t,2))
 elif op=='start':start()
 elif op=='status':
  print('Bank ready:',bool(state()),'listener:',[x[4] for x in listener() if x[3]=='LISTENING'])
  print(last()[-180:])
 elif op=='release':
  if any(r[3]=='LISTENING' for r in listener()):raise RuntimeError('Stop the worker before releasing mappings')
  if owner.state.exists():owner.stop.touch()
  if (root/'keeper.pid').exists():(root/'keeper.stop').touch()
 else:raise SystemExit('Use start, restart, status, stop or release')
