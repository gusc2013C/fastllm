import os,sys
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'ft89bank12'))
cuda=os.add_dll_directory(os.environ.get('FT41_CUDA_BIN',str(root/'cuda13')))
from ftllm import cli,llm
assert Path(llm.__file__).resolve().parent==root/'ft89bank12/ftllm' and llm.has_device('cuda') and llm.has_device('numa')
print(llm.__file__,flush=True)
cli.main()
