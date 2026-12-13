"""NVRTC + CUDA driver, no build system needed."""
import os, ctypes as C, sys, pathlib, glob, re, numpy as np
ROOT=pathlib.Path(__file__).resolve().parent
P,I,L,F,S = C.c_void_p,C.c_int,C.c_size_t,C.c_float,C.c_char_p
cu=None
rtc=None
ctx=None
lib=None
builtins=None
key=None

def ck(n):
    if n:
        s=S()
        cu.cuGetErrorString(n,C.byref(s))
        raise RuntimeError(n,s.value)

def _default_nvrtc_dirs():
    candidates=[]
    if os.environ.get('NVRTC_DIR'):
        candidates.append(os.environ['NVRTC_DIR'])
    cuda_path=os.environ.get('CUDA_PATH')
    if cuda_path:
        candidates.extend([os.path.join(cuda_path,'bin'),os.path.join(cuda_path,'bin','x64')])
    for p in sys.path:
        if not p: continue
        candidates.extend([
            os.path.join(p,'torch','lib'),
            os.path.join(p,'nvidia','cuda_nvrtc','bin'),
            os.path.join(p,'nvidia','cuda_nvrtc','lib'),
        ])
    cuda_root=r'C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA'
    if os.path.isdir(cuda_root):
        for ver in sorted(glob.glob(os.path.join(cuda_root,'v*')),reverse=True):
            candidates.extend([os.path.join(ver,'bin'),os.path.join(ver,'bin','x64')])
    for p in os.environ.get('PATH','').split(os.pathsep):
        if not p: continue
        candidates.append(p)
        win64=os.path.join(p,'win64')
        if os.path.isdir(win64):
            candidates.append(win64)
    return candidates

def _find_nvrtc(search_dirs=None):
    candidates=_default_nvrtc_dirs() if search_dirs is None else list(search_dirs)
    seen=set()
    for d in candidates:
        if not d: continue
        norm=os.path.normcase(os.path.abspath(d))
        if norm in seen or not os.path.isdir(d): continue
        seen.add(norm)
        # Skip *.alt.dll (e.g. PyTorch cu130 ships nvrtc64_130_0.alt.dll without matching alt builtins).
        libs=[f for f in sorted(glob.glob(os.path.join(d,'nvrtc64_*.dll'))) if '.alt.' not in os.path.basename(f).lower()]
        if not libs: continue
        found_lib=libs[0]
        m=re.search(r'nvrtc64_(\d+)',os.path.basename(found_lib),re.IGNORECASE)
        ver_tag=m.group(1) if m else ''
        builtins_all=[f for f in sorted(glob.glob(os.path.join(d,'nvrtc-builtins*.dll'))) if '.alt' not in os.path.basename(f).lower()]
        exact=[f for f in builtins_all if ver_tag and f'64_{ver_tag}' in os.path.basename(f)]
        builtins_list=exact or builtins_all
        if builtins_list:
            return found_lib,builtins_list[0]
    raise FileNotFoundError(
        "Could not locate NVRTC shared libraries (nvrtc64_*.dll and matching nvrtc-builtins*.dll).\n"
        "Use a Python environment with CUDA PyTorch or nvidia-cuda-nvrtc, install CUDA Toolkit, "
        "or set NVRTC_DIR to a directory containing nvrtc64_*.dll."
    )

def _ensure_cuda():
    global cu,rtc,ctx,lib,builtins,key
    if ctx is not None:
        return
    if os.name=='nt':
        cu=C.WinDLL("nvcuda.dll")
        lib,builtins_path=_find_nvrtc()
        key=os.add_dll_directory(os.path.abspath(os.path.dirname(lib)))
        builtins=C.CDLL(builtins_path)
        rtc=C.CDLL(lib)
    else:
        cu=C.CDLL('libcuda.so.1')
        rtc_cands=[os.getenv('NVRTC')] if os.getenv('NVRTC') else []
        rtc_cands.extend(['libnvrtc.so','libnvrtc.so.12','libnvrtc.so.13'])
        for p in sys.path:
            if not p: continue
            rtc_cands.extend(sorted(glob.glob(os.path.join(p,'torch','lib','libnvrtc.so*'))))
            rtc_cands.extend(sorted(glob.glob(os.path.join(p,'nvidia','cuda_nvrtc','lib','libnvrtc.so*'))))
        rtc_cands.extend(sorted(glob.glob('/usr/local/cuda*/lib64/libnvrtc.so*'),reverse=True))
        last_err=None
        for cand in rtc_cands:
            try:
                rtc=C.CDLL(cand)
                lib=cand
                break
            except OSError as exc:
                last_err=exc
        if rtc is None:
            raise FileNotFoundError(f"Could not load libnvrtc.so (last error: {last_err}). Set NVRTC=/path/to/libnvrtc.so.")
    ck(cu.cuInit(0))
    ctx=P()
    ck(cu.cuDevicePrimaryCtxRetain(C.byref(ctx),0))
    ck(cu.cuCtxSetCurrent(ctx))

def build(path):
    _ensure_cuda()
    src_path=pathlib.Path(path)
    if not src_path.is_absolute() and not src_path.exists():
        src_path=ROOT/src_path
    water_path=src_path.parent/'water.cuh'
    if not water_path.exists():
        water_path=ROOT/'water.cuh'
    src=src_path.read_bytes().replace(b'// BATH_SHADER',water_path.read_bytes())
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
        _ensure_cuda()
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
        if getattr(self,'p',None) and cu is not None:
            try: cu.cuMemFree_v2(self.p)
            except Exception: pass
            self.p=None

def sync():
    _ensure_cuda()
    ck(cu.cuCtxSynchronize())
