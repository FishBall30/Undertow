"""NVRTC + CUDA driver, no build system needed."""
import os, ctypes as C, sys, pathlib, glob, numpy as np
P,I,L,F,S = C.c_void_p,C.c_int,C.c_size_t,C.c_float,C.c_char_p
def ck(n):
    if n:
        s=S()
        cu.cuGetErrorString(n,C.byref(s))
        raise RuntimeError(n,s.value)
if os.name=='nt':
    cu=C.WinDLL("nvcuda.dll")
    dirs=[os.path.join(os.environ.get('CUDA_PATH','.'),'bin')]+[os.path.join(p,d) for p in sys.path for d in ('torch/lib','nvidia/cuda_nvrtc/bin')]
    lib=next(file for d in dirs for file in glob.glob(d+"/nvrtc64_*.dll"))
    key=os.add_dll_directory(os.path.abspath(os.path.dirname(lib)))
    builtins=C.CDLL(glob.glob(os.path.dirname(lib)+"/nvrtc-builtins*.dll")[0])
    rtc=C.CDLL(lib)
else:
    cu=C.CDLL('libcuda.so.1')
    rtc=C.CDLL(os.getenv('NVRTC','libnvrtc.so'))
ck(cu.cuInit(0))
ctx=P()
ck(cu.cuDevicePrimaryCtxRetain(C.byref(ctx),0))
ck(cu.cuCtxSetCurrent(ctx))
def build(path):
    src=pathlib.Path(path).read_bytes().replace(b'// BATH_SHADER',pathlib.Path('water.cuh').read_bytes())
    prog=P()
    assert rtc.nvrtcCreateProgram(C.byref(prog),src,b'render.cu',0,None,None)==0
    opt=[b'--std=c++17',b'--use_fast_math',b'-arch=compute_75']
    status=rtc.nvrtcCompileProgram(prog,len(opt),(S*len(opt))(*opt))
    n=L()
    rtc.nvrtcGetProgramLogSize(prog,C.byref(n))
    if n.value>1:
        buf=C.create_string_buffer(n.value)
        rtc.nvrtcGetProgramLog(prog,buf)
        print(buf.value.decode(errors='ignore'))
    if status: raise RuntimeError(status)
    rtc.nvrtcGetPTXSize(prog,C.byref(n))
    buf=C.create_string_buffer(n.value)
    rtc.nvrtcGetPTX(prog,buf)
    rtc.nvrtcDestroyProgram(C.byref(prog))
    mod=P()
    ck(cu.cuModuleLoadData(C.byref(mod),buf))
    def launch(name,count,*args):
        fn=P()
        ck(cu.cuModuleGetFunction(C.byref(fn),mod,name.encode()))
        v=[a.p if isinstance(a,Array) else I(a) if isinstance(a,int) else F(a) for a in args]
        ptrs=(P*len(v))(*(C.addressof(a) for a in v))
        ck(cu.cuLaunchKernel(fn,(int(count)+127)//128,1,1,128,1,1,0,None,ptrs,None))
    return launch
class Array:
    def __init__(self,x):
        self.p=P()
        self.size=int(x if isinstance(x,(int,np.integer)) else x.nbytes)
        ck(cu.cuMemAlloc_v2(C.byref(self.p),L(self.size)))
        if isinstance(x,np.ndarray): self.put(x)
    def put(self,x):
        assert x.flags.c_contiguous and x.nbytes<=self.size
        ck(cu.cuMemcpyHtoD_v2(self.p,P(x.ctypes.data),L(x.nbytes)))
    def get(self,x):
        assert x.flags.c_contiguous and x.nbytes<=self.size
        ck(cu.cuMemcpyDtoH_v2(P(x.ctypes.data),self.p,L(x.nbytes)))
        return x
    def __del__(self):
        if self.p: cu.cuMemFree_v2(self.p)
def sync():
    ck(cu.cuCtxSynchronize())
