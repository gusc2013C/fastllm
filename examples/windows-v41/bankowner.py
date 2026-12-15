from pathlib import Path
import os,sys,time,json,ctypes as c,secrets,hashlib
root=Path.home()/'AI/DeepSeek-1214'
os.chdir(root)
def stamp():
 files=sorted((root/'ssd-model').glob('*.safetensors'))
 if len(files)!=48:raise RuntimeError('shard count')
 records=[]
 for f in files:
  s=f.stat()
  records.append((f.name,s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns))
 for f in ['config.json','model.safetensors.index.json']:
  records.append(hashlib.sha256((root/'ssd-model'/f).read_bytes()).hexdigest())
 return hashlib.sha256(json.dumps(records).encode()).hexdigest()
state=root/'bank-v1.json'
stop=root/'bank-v1.stop'
size=(4<<20)+384*40*3*(5120*2304//32*17//4)
k=c.WinDLL('kernel32',use_last_error=True)
P=c.c_void_p;U=c.c_ulong
def api(name,ret,*args):
 f=getattr(k,name);f.restype=ret;f.argtypes=args;return f
create=api('CreateFileMappingNumaW',P,P,P,U,U,U,c.c_wchar_p,U)
openmap=api('OpenFileMappingW',P,U,U,c.c_wchar_p)
view=api('MapViewOfFile',P,P,U,U,U,c.c_size_t)
unmap=api('UnmapViewOfFile',U,P)
close=api('CloseHandle',U,P)
def ready(prefix):
 h=openmap(4,0,prefix+'0')
 if not h:raise RuntimeError('resident owner unavailable')
 try:
  v=view(h,4,0,0,4096)
  if not v:raise c.WinError(c.get_last_error())
  try:return c.c_uint.from_address(v).value==0x41313134
  finally:unmap(v)
 finally:close(h)
def hold():
 if state.exists() or stop.exists():raise RuntimeError('existing owner or stop marker')
 prefix='Local\\ft41_'+secrets.token_hex(18)+'_'
 handles=[]
 for i in range(4):
  h=create(-1,None,4,size>>32,size&0xffffffff,prefix+str(i),i)
  if not h or c.get_last_error()==183:raise c.WinError(c.get_last_error())
  handles.append(h)
 meta=dict(pid=os.getpid(),prefix=prefix,stamp=stamp(),size=size,schema=1)
 assert not ready(prefix)
 with state.open('x') as out:json.dump(meta,out)
 print('allocated',size*4/2**30,'GiB',time.ctime(),flush=True)
 try:
  was=False
  while not stop.exists():
   if not was and ready(prefix):
    was=True;print('complete',time.ctime(),flush=True)
    import subprocess
    with open('holdviews.log','ab') as out:
     subprocess.Popen([sys.executable,'-u','holdviews.py'],stdin=subprocess.DEVNULL,stdout=out,stderr=out,creationflags=subprocess.CREATE_BREAKAWAY_FROM_JOB|subprocess.CREATE_NEW_PROCESS_GROUP|subprocess.CREATE_NO_WINDOW)
   time.sleep(2)
 finally:
  state.unlink(missing_ok=True)
  for h in handles:close(h)
  stop.unlink(missing_ok=True)
if __name__=='__main__':hold()
