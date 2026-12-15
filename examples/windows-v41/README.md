# Windows 单卡 V4.1 实验部署备份

此分支从上游 windows-nvidia 的 efcab604c07ebe05aeb5d0d35e722069e0b28d22 分出，保存 Windows 原生移植与第 12 版部署代码。面向 MSVC、CUDA 13.2、SM89、AVX2、四个 NUMA 节点。替换了 Linux NUMA 后端，不适合作为跨平台主线。模型为 V4.1 Flash 1214，官方混合精度、6 专家、DSpark 最多 5 个草稿、单路、8192 上下文。配置只在 512 GiB 内存及 48 GiB 显存的机器上测过。

## 编译与恢复

在已配置 MSVC x64 与 CUDA 的开发者终端，从仓库根目录执行。

```powershell
git submodule update --init --recursive
cmake -G Ninja -S . -B out -DUSE_CUDA=ON -DUSE_NUMAS=ON -DUSE_NCCL=OFF -DCUDA_ARCH=89 -DCMAKE_CUDA_ARCHITECTURES=89 -DCMAKE_BUILD_TYPE=Release
cmake --build out --target fastllm_tools -j 8
python examples/windows-v41/test-draft-tiles.py
```

这里的脚本用于恢复已有部署，需自行准备模型和运行依赖。将本目录的 Python 文件复制到用户主目录下的 AI/DeepSeek-1214。保留 fast 虚拟环境，ft89bank12/ftllm 放匹配版本的 Python 包和编译的 fastllm_tools.dll。FT41_CUDA_BIN 指向 CUDA 运行库目录，默认 cuda13。FT41_METADATA_DIR 指向模型配置和索引目录，默认 metadata。SSD 上的 trunk 放前 46 片，最后两片放在部署目录。ssd-layout.py 根据已验证的 official.json 中的文件大小和哈希建立同卷硬链接。保留原下载校验记录 download.log，缺少校验记录时不要绕开检查。请勿将密钥、权重、运行状态或日志提交进仓库。

在部署目录用 64 位 Python 执行 bankctl.py status、start、restart、stop 或 release。服务监听 127.0.0.1 的 19124 端口，无鉴权，仅供本机使用。暂停外部请求后才可重启。第一次从空缓存启动需冷加载。复用标志为 stored=0 reused=30720 expected=30720。共享区约 269 GiB，另有约 189 GiB 文件映射。仅在同一 Windows 会话和相同模型布局中复用。更换权重、NUMA 布局或缓存 ABI 前先 stop、release，等持有进程退出。不要使用 Python -O。

## 以后同步上游

将自己的 fork 设为 origin，将原仓库设为 upstream。先从备份分支另建合并分支，保留原备份以便回退。

```powershell
git fetch upstream windows-nvidia
git switch -c codex/merge-windows-v41 origin/codex/windows-v41-flash
git merge upstream/windows-nvidia
```

合并后重新编译，检查 NUMA 绑定、缓存布局、前缀正确性和图复用。需要额外的实验代码时再合并 origin/codex/windows-v41-lab。在重新验证前保留原 DLL 和可回退的冷启动方式。
