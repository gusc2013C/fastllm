# Windows 单卡性能对照

本分支基于 codex/windows-v41-flash。先读 [部署说明](README.md)。当前运行基线为版本 12，以下均为版本 14 的可选实验。需要重新编译此分支的 DLL。请在隔离的测试部署中替换，保留基线版本和原启动脚本，服务只监听回环接口。每组运行前归档旧的同名 JSONL 和日志，避免混入历史数据。

## 测试条件

双路 7B13，512 GiB 内存，四个 NUMA 节点，48 GiB RTX 4090，CUDA 13.2。官方混合精度，SSD 上的 Engram，6 个路由专家，DSpark 最多 5 个草稿，48 个工作线程，单路，8192 上下文。测试期间另有 CPU 仿真负载。下列结果只代表这台机器的短样本。

从部署目录执行脚本，使用装有 requests 的 Python，不加 -O。实验时在 bank41.py 中将 --moe_cuda_cache 的值由 21g 改为 23g。在启动服务的终端中设置以下环境变量，然后按部署说明启动。清除变量并恢复 21g 和原 DLL 即可退回基线。默认关闭实验开关。

```powershell
$env:FT41_ELASTIC = "1"
$env:FT41_FORECAST = "1"
$env:FT41_TRACE = "1"
Set-Content -Encoding ascii forecast41.txt 0
python bankctl.py restart
```

### 专家预测

在主模型验证前，根据草稿令牌过去对应的路由记录尝试预取一个专家，仍由正式路由决定实际使用的专家。FT41_TRACE 仅供测试，此时通过部署目录下的 forecast41.txt 在各请求之间切换预测。正式试用时可只保留 FT41_FORECAST 和所需的显存选项。不要同时运行其他请求。

```powershell
python checkforecast.py
python reverse14.py
python report14.py
```

三种提示各自预热，再做交错开关对照。第二轮反转提示顺序及开关次序。每次生成 144 个 token，排除首 token 和预热，按总 token 数除以累计生成时间。

| 轮次 | 关闭 tok/s | 开启 tok/s |
| --- | ---: | ---: |
| 正序 | 24.92 | 27.26 |
| 反序 | 25.76 | 28.07 |
| 合并，每组 12 次 | 25.33 | 27.66 |

361 次发起中有 319 次在随后的验证中匹配，包含未被接受的草稿行。该比例不能代表草稿接受率或节省的传输量。温度为零时同一条件内也观察到输出哈希变化。需要在更多工作负载上复核质量及速度，不能据此推断稳定的长任务吞吐。

### 动态显存

运行 python elastic14.py。单卡 1024 至 4096 token 的预填充分块可暂借专家槽位作工作区，解码前归还。显存仍由进程持有。一次 4462 token 请求借用 928 个槽位中的 143 个，得到预期答案 212。另四次 1351、3266、4307、1416 token 的请求均返回正确答案并归还槽位，观测到最低剩余显存 1341 MiB。采样可能遗漏瞬时峰值。不同启动间的耗时只供参考。

### 线程选核

仅适合本次验证的 128 逻辑处理器布局。设置 FT41_MONITOR_PY 指向安装了 psutil 的 Python，保持测试实例空闲并执行 python isolate14.py。脚本校验监听进程及 48 个已绑核的工作线程，在每个八逻辑处理器组内按负载选核，结束时尝试恢复原绑定。固定布局 26.13 tok/s，动态选核 25.47 tok/s，本机继续采用固定绑定。该脚本不调整其他进程。

### 其他验证

仓库根目录可运行 python examples/windows-v41/test-draft-tiles.py。使用 C++17 和 -Iinclude 编译 examples/windows-v41/test-prediction.cpp 后运行。diagnostics/v13.patch 是早期独立计时实验，仅适用于 codex/windows-v41-flash 的 e50dc4d。在单独的干净检出中用 git apply --check 验证后应用，重新编译再运行 diagnostics/matrix13.py。不要与本分支实验叠加。
