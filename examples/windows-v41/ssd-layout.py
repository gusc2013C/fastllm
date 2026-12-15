from pathlib import Path
import os,shutil,json,hashlib
root=Path.home()/'AI/DeepSeek-1214'
src=Path(os.environ.get('FT41_METADATA_DIR', root/'metadata'))
view=root/'ssd-model'
dest=root/'trunk'
pins=json.loads((root/'official.json').read_text())
names=sorted(x for x in pins if x.endswith('.safetensors'))
assert len(names)==48
if not dest.exists():
 tmp=root/'temp-trunk'
 assert tmp.resolve()==tmp and len(list(tmp.iterdir()))==46
 for name in names[:46]:assert (tmp/name).stat().st_size==pins[name][0]
 tmp.rename(dest)
view.mkdir(exist_ok=True)
assert view.resolve()==view and dest.resolve()==dest
for name in names:
 x=(dest if name in names[:46] else root)/name
 assert x.stat().st_size==pins[name][0]
 if not (view/name).exists():os.link(x,view/name)
 assert (view/name).samefile(x)
for name in ['config.json','tokenizer.json','tokenizer_config.json','chat_template.jinja','LICENSE','model.safetensors.index.json']:
 out=view/name
 if not out.exists():shutil.copyfile(src/name,out)
 data=out.read_bytes()
 sha=pins[name][1]
 assert (hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==sha[4:] if sha.startswith('git:') else hashlib.sha256(data).hexdigest()==sha)
assert set(json.loads((view/'model.safetensors.index.json').read_text())['weight_map'].values())==set(names)
print('All 48 shards available on SSD')
