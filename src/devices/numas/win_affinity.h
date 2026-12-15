
#pragma once
#include <windows.h>
#include <intrin.h>
struct cpu_set_t { unsigned long long masks[4]; };
#define CPU_SETSIZE 256
#define CPU_ZERO(p) memset(p,0,sizeof(cpu_set_t))
#define CPU_SET(i,p) ((p)->masks[(i)/64]|=1ull<<((i)%64))
#define CPU_ISSET(i,p) (((p)->masks[(i)/64]>>((i)%64))&1ull)
static int CPU_COUNT(const cpu_set_t*p){int n=0;for(auto m:p->masks)n+=int(__popcnt64(m));return n;}
static int numa_node_of_cpu(int i){
 PROCESSOR_NUMBER cpu{WORD(i/64),BYTE(i%64),0};USHORT node=0;
 return GetNumaProcessorNodeEx(&cpu,&node)?int(node):-1;
}
static int pthread_getaffinity_np(HANDLE t,size_t,cpu_set_t*p){
 GROUP_AFFINITY a{};CPU_ZERO(p);
 if(!GetThreadGroupAffinity(t,&a)||a.Group>=4)return -1;
 p->masks[a.Group]=a.Mask;return 0;
}
static int pthread_setaffinity_np(HANDLE t,size_t,const cpu_set_t*p){
 GROUP_AFFINITY a{};
 for(int i=0;i<4;i++)if(p->masks[i]){
  a.Group=WORD(i);a.Mask=p->masks[i];return SetThreadGroupAffinity(t,&a,nullptr)?0:-1;
 }
 return -1;
}
static int sched_getaffinity(int,size_t n,cpu_set_t*p){return pthread_getaffinity_np(GetCurrentThread(),n,p);}
static int sched_setaffinity(int,size_t n,const cpu_set_t*p){return pthread_setaffinity_np(GetCurrentThread(),n,p);}
