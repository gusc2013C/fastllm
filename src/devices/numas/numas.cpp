#include "devices/numas/numasdevice.h"
#include "numas.h"
#include <fstream>
#include <map>
#include <string>
#include <vector>
#include <mutex>
#include "win_affinity.h"
#include <unordered_map>
#ifdef USE_CUDA
#include "devices/cuda/fastllm-cuda.cuh"
#endif

namespace fastllm {

struct Topology {
 std::vector<int> nodes;
 std::vector<std::vector<int>> cpus;
 Topology(){
  std::map<int,std::vector<int>> m;
  for(int parity=0;parity<2;parity++)
   for(int g=0;g<GetActiveProcessorGroupCount() && g<4;g++)
    for(int i=parity;i<int(GetActiveProcessorCount(WORD(g)));i+=2){
     int c=g*64+i,n=numa_node_of_cpu(c);if(n>=0)m[n].push_back(c);
    }
  for(auto& item:m){nodes.push_back(item.first);cpus.push_back(item.second);}
  if(nodes.empty())throw std::runtime_error("Windows CPU topology unavailable");
 }
};
static const Topology& GetAllowedNumaTopology(){static Topology t;return t;}
int GetNumasPhysicalNode(int n){return GetAllowedNumaTopology().nodes.at(n);}
void bind_to_cpu(int id){cpu_set_t a{};CPU_SET(id,&a);sched_setaffinity(0,sizeof(a),&a);}
void bind_to_numa_node(int n){cpu_set_t a{};for(int i:GetAllowedNumaTopology().cpus.at(n))CPU_SET(i,&a);sched_setaffinity(0,sizeof(a),&a);}
void set_numa_mempolicy(int n){/* VirtualAllocExNuma supplies the preferred node per allocation. */}
void* allocate_aligned_numa(size_t size,int node){
 if(HostMoeIsUnbound()||node<0)return VirtualAlloc(nullptr,size,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE);
 return VirtualAllocExNuma(GetCurrentProcess(),nullptr,size,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE,GetNumasPhysicalNode(node));
}
void free_aligned_numa(void*p,size_t){if(p)VirtualFree(p,0,MEM_RELEASE);}
    void* allocate_aligned(size_t size) {
        const size_t alignment = 64; 
        size_t total_size = size + alignment + sizeof(void*);
        void* raw_ptr = malloc(total_size);
        if (!raw_ptr) return nullptr;
        
        uintptr_t aligned_addr = (reinterpret_cast<uintptr_t>(raw_ptr) + sizeof(void*) + alignment - 1) & ~(alignment - 1);
        void* aligned_ptr = reinterpret_cast<void*>(aligned_addr);
    
        void** prev_ptr = reinterpret_cast<void**>(aligned_ptr) - 1;
        *prev_ptr = raw_ptr;

        return aligned_ptr;
    } 

    void free_aligned(void* aligned_ptr, size_t size) {
        if (!aligned_ptr) return; 
        void** prev_ptr = reinterpret_cast<void**>(aligned_ptr) - 1;
        void* raw_ptr = *prev_ptr;
        free(raw_ptr);
    }

    void* allocate_pinned_numa(size_t size, int node) {
#ifdef USE_CUDA
        void *ptr = allocate_aligned_numa(size, node);
        if (ptr) {
            FastllmCudaHostRegister(ptr, size);
        }
        return ptr;
#else
        return allocate_aligned_numa(size, node);
#endif
    }

    void free_pinned_numa(void *ptr, size_t size) {
#ifdef USE_CUDA
        FastllmCudaHostUnregister(ptr);
        free_aligned_numa(ptr, size);
#else
        free_aligned_numa(ptr, size);
#endif
    }

    struct BindCPUOp : MultiThreadBaseOp {
        int cpuId, numaId;

        BindCPUOp (int cpuId, int numaId) : cpuId(cpuId), numaId(numaId) {}

        void Run() {
            try {
                // 尝试绑定到NUMA节点
                try {
                    set_numa_mempolicy(numaId);
                } catch (const std::exception& e) {
                    std::cerr << "Warning: Failed to bind to NUMA node " << numaId 
                            << ": " << e.what() << std::endl;
                    std::cerr << "Continuing without NUMA binding (may affect performance)" << std::endl;
                }
                
                // 尝试设置CPU亲和性
                cpu_set_t cpuset;
                CPU_ZERO(&cpuset);
                CPU_SET(this->cpuId, &cpuset);
                if (sched_setaffinity(0, sizeof(cpu_set_t), &cpuset) == -1) {
                    // 检查是否是权限问题
                    if (errno == EPERM || errno == EACCES) {
                        std::cerr << "Warning: Failed to set CPU affinity to CPU " << this->cpuId 
                                << ": " << strerror(errno) << std::endl;
                        std::cerr << "Running without CPU pinning (requires privileged mode or CAP_SYS_NICE)" 
                                << std::endl;
                        std::cerr << "Consider running with --privileged or --cap-add=SYS_NICE" << std::endl;
                    } else {
                        // 其他错误可能更严重，抛出异常
                        throw std::runtime_error(std::string("sched_setaffinity failed: ") + strerror(errno));
                    }
                }
            } catch (const std::exception& e) {
                std::cerr << "Error in Run(): " << e.what() << std::endl;
                // 根据需求决定是否继续执行或退出
                // 如果想要继续执行：不做任何事
                // 如果想要退出：throw;
            }
        }
    };

    MachineNumaInfo::MachineNumaInfo() {
        const auto &topology = GetAllowedNumaTopology();
        nodeIds = topology.nodes;
        cpuIds = topology.cpus;
        numaCnt = (int)nodeIds.size();
        int defaultThreads = 0;
        for (const auto &cpus : cpuIds)
            defaultThreads += std::max(1, (int)cpus.size() / 2 - 2);
        const char *ftThreads = std::getenv("FT_THREADS");
        const int requested = ftThreads ? std::atoi(ftThreads) : 0;
        threads = requested > 0 ? requested :
            GetFastllmEnv().numaThreads > 0 ? numaCnt * GetFastllmEnv().numaThreads : defaultThreads;
        SetThreads(threads);
    }

    NumaConfig::NumaConfig (int threads, AliveThreadPool *pool, MachineNumaInfo *machineNumaInfo) {
        this->threads = threads;
        this->numaCnt = machineNumaInfo->numaCnt;

        this->numaToCpuDict.resize(this->numaCnt);
        int per = this->threads / this->numaCnt;
        this->threads = per * this->numaCnt;
        this->threadIdToNumaDict.resize(this->threads);
        int threadIdx = 0;

        for (int i = 0; i < this->numaCnt; i++) {
            std::vector<int> workerCpuIds = machineNumaInfo->cpuIds[i];
            if (std::getenv("FASTLLM_NUMAS_DISABLE_LLC_SPREAD") == nullptr) {
                // Local Windows host: 4 L3 groups per node, 4 physical cores per L3.
                // Keep the logical siblings in the second half of the vector.
                if (std::getenv("FT41_SPREAD") && workerCpuIds.size() == 32) {
                    const auto physicalFirst = workerCpuIds;
                    for (int j = 0; j < 32; ++j)
                        workerCpuIds[j] = physicalFirst[(j / 16) * 16 + (j % 4) * 4 + (j % 16) / 4];
                }
            }
            for (int j = 0; j < per; j++) {
                this->threadIdToNumaDict[threadIdx] = i;
                this->numaToCpuDict[i].push_back(
                    std::make_pair(threadIdx++, workerCpuIds[j % workerCpuIds.size()]));
                
                printf("threadIdx: %d, use cpu %d, bind to numa %d\n",
                       threadIdx - 1, workerCpuIds[j % workerCpuIds.size()], machineNumaInfo->nodeIds[i]);
            }
        }

        std::vector<fastllm::BindCPUOp*> ops;
        ops.resize(this->threads);
        for (int i = 0; i < this->numaCnt; i++) {
            for (int j = 0; j < this->numaToCpuDict[i].size(); j++) {
                ops[this->numaToCpuDict[i][j].first] = new BindCPUOp(this->numaToCpuDict[i][j].second, machineNumaInfo->nodeIds[i]);
            }
        }
        
        for (int i = 0; i < ops.size(); i++) {
            pool->PushOp(i, ops[i]);
        }

        for (int i = 0; i < ops.size(); i++) {
            pool->Wait(i);
            delete ops[i];
        }
    }
}
