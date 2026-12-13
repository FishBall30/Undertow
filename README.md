# Undertow / 暗流 — Procedural CUDA Film Pipeline & Reproducible Engineering Adaptation

[![CI & Online Pipeline Reproduction](https://github.com/FishBall30/Undertow/actions/workflows/ci.yml/badge.svg)](https://github.com/FishBall30/Undertow/actions/workflows/ci.yml)
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/FishBall30/Undertow/blob/main/notebooks/Undertow_Colab_Repro.ipynb)
[![Release v1.0.0](https://img.shields.io/badge/Release-v1.0.0%20(MP4%20Outputs)-blue)](https://github.com/FishBall30/Undertow/releases/tag/v1.0.0)

> **1996 年 8 月 14 日 · 180 秒 · 1152 × 864 (4:3) · 30 fps · 5400 帧 · 48 kHz Stereo**
>
> 全流程纯代码生成的 3 分钟第一人称后室/池核短片（零外部贴图、零 3D 模型、零录音素材）：所有几何体、BVH 空间索引、三轮间接光烘焙、水面折射与焦散、动态实体骨架、VHS 光学/磁带退化效果与房间脉冲响应（IR）音效均由 Python + CUDA NVRTC 在运行时即时编译合成。
>
> **工程说明与归属声明**：本项目基于公开的 *Undertow / 暗流* 程序化短片核心代码构建，在此基础上进行了系统的**跨环境排障、CUDA 13.0 / NumPy 2.x 兼容性修复、无 Blender 的 FFmpeg 双后端封装适配、全量回归测试集、GitHub Actions 在线流水线复现与 RTX 5070 端到端实测基准**。所有改造与基线源码通过清晰的 Git Commit 历史严格区分，便于代码审阅与复现核验。

---

## 视觉成果抽样（本机 RTX 5070 Ti 实测渲染成片 `Undertow.mp4`）

| 00:00 黄色办公区与日期叠加 (`0000`) | 00:35 柱厅蓝光入口 (`1070`) | 01:01 泳池扶梯与水下焦散 (`1845`) |
| :---: | :---: | :---: |
| ![Backrooms 1996](docs/images/01_backrooms_1996.jpg) | ![Column Hall Portal](docs/images/02_column_hall_portal.jpg) | ![Poolrooms Ladder](docs/images/03_poolrooms_ladder.jpg) |

| 01:35 浅水拱廊与检修通道 (`2850`) | 02:00 拱门实体现身与磁带撕裂 (`3620`) | 02:47 重返办公区追逐 (`5014`) |
| :---: | :---: | :---: |
| ![Flooded Corridor](docs/images/04_flooded_corridor.jpg) | ![Entity Archway](docs/images/05_entity_archway.jpg) | ![Return Pursuit](docs/images/06_return_pursuit.jpg) |

> 完整 180 秒成片 [`Undertow.mp4` (51.47 MB)](https://github.com/FishBall30/Undertow/releases/tag/v1.0.0) 与轻量版 [`preview.mp4` (15.67 MB)](https://github.com/FishBall30/Undertow/releases/tag/v1.0.0) 已托管在 GitHub Release `v1.0.0`。注意：片中含不规则闪光与突发响声，初次播放建议调低音量。

---

## 系统流水线架构

```mermaid
flowchart LR
    A["setbuild.py & baths.py<br/>677 / 2212 Objects + SAH BVH"] --> B["render.py + compute.py<br/>NVRTC JIT (negative.cu + water.cuh)"]
    C["timeline.py + tracking.py<br/>5400-Frame Camera & Waves"] --> B
    D["visitor.py<br/>Dual-Shutter Capsule BVH"] --> B
    B -->|"3-Bounce Radiosity Bake<br/>5.06M + 4.17M texels"| E["cache*.npy<br/>Lightmap Cache"]
    E --> B
    B -->|"1152x864 @ 30fps<br/>5400 PNGs"| F["encode.py<br/>Blender VSE / FFmpeg Dual Backend"]
    G["office.py + sound.py<br/>Time-Domain Foley + Room IR"] -->|"48kHz Stereo<br/>field.wav (180.000s)"| F
    F -->|"H.264 CRF 26 + AAC 224k<br/>raw.mp4"| H["finish.py<br/>moov Faststart + Atom Audit"]
    H --> I["Undertow.mp4<br/>Verified Final Output"]
    I --> J["review.py<br/>33 Proof Frames + Audio RMS/Stereo"]
```

---

## 核心排障与工程化改进（Commit 可查）

原工程在现代 Windows + CUDA 13.0 + NumPy 2.x + 无 Blender 环境下存在 5 处真实阻塞问题，均已定位并提交原子修复：

1. **CUDA 13.0 NVRTC `.alt.dll` 误加载崩溃（`compute.py`）**
   - **现象**：在 PyTorch `cu130` 环境中，`torch/lib` 同时包含 `nvrtc64_130_0.alt.dll` 与 `nvrtc64_130_0.dll`，但缺少配套的 `nvrtc-builtins.alt64_130.dll`。原 `glob.glob("nvrtc64_*.dll")` 按字典序优先命中 `.alt.dll`，导致 `nvrtcCompileProgram` 报 `RuntimeError: 7`。
   - **修复**：过滤 `.alt.dll`，按主版本号精确配对 `nvrtc-builtins64_<ver>.dll`；扩展支持 `NVRTC_DIR`、`CUDA_PATH\bin(\x64)`、`torch/lib`、`nvidia/cuda_nvrtc`、Linux `libnvrtc.so*` 与 `PATH` 回退；并改为懒初始化（`_ensure_cuda()`），使 CPU-only CI 可直接导入单元测试。

2. **NumPy 2.x（NEP 50）浮点提升导致第 790 帧崩溃（`timeline.py`）**
   - **现象**：在 `26.31 <= t < 27.71`（第 790–831 帧）过渡段，`out = c + (out - c) * ss(26.31, 27.71, t)` 中 `float32` 数组与 `np.float64` 标量运算在 NumPy 2.x 下被自动提升为 `float64`，导致 `track` 字节数从 `4096` 翻倍为 `8192`，触发 `cams.put(track)` 断言失败。
   - **修复**：显式保持 `.astype(np.float32)`，并在 `tests/test_undertow.py` 中增加覆盖全部 5400 帧 × 3 快门时刻（共 16,200 次调用）的全量回归测试。

3. **无 Blender 环境的 FFmpeg 双后端封装与音轨截断修复（`encode.py`, `review.py`）**
   - **现象**：原工程依赖 Blender 5.2 仅作为 FFmpeg 封装外壳；且改用 FFmpeg 4.1 时，若在输出端使用 `-frames:v 5400`，会因 `libx264` lookahead 缓冲提前截断最后约 2.1 秒音轨（`177.92 s`），无法通过 `finish.py` 的 `|duration - 180| < 0.055s` 原子校核。
   - **修复**：保留原 Blender VSE 后端，新增原生 FFmpeg 后端自动发现与封装，改用输入端 `-thread_queue_size 1024 -t 180` 与显式流映射 `-map 0:v:0 -map 1:a:0`，产出精确 `180.000s` 视频与 `180.021s` 音轨，100% 通过 `finish.py` 与 `review.py` 严格校验。

4. **全工程工作目录无关化（Path Anchoring）**
   - 将 `compute.py`、`render.py`、`sound.py`、`finish.py`、`proxy.py`、`encode.py`、`review.py` 全部相对路径锚定至 `Path(__file__).resolve().parent`，支持任意 CWD 与 IDE 启动。

5. **可复现实验体系、测试集与在线 CI**
   - 新增 [tests/test_undertow.py](tests/test_undertow.py)、[scripts/run_repro.py](scripts/run_repro.py)、[run.ps1](run.ps1)、[.github/workflows/ci.yml](.github/workflows/ci.yml) 与 [notebooks/Undertow_Colab_Repro.ipynb](notebooks/Undertow_Colab_Repro.ipynb)。

---

## 实测复现记录与基准指标

完整实验日志与结构化报告归档于 [`experiments/rtx5070_repro/`](experiments/rtx5070_repro/)（包含每阶段原始输出日志与 [`repro_report.json`](experiments/rtx5070_repro/repro_report.json)）。

### 1. 本机完整 GPU 复现基准（冷启动重新烘焙 GI 光照图）

- **硬件 / 软件**：Windows 11 (AMD64) · **NVIDIA GeForce RTX 5070 Ti Laptop GPU (12227 MiB)** · Driver `591.86` · `nvrtc64_130_0.dll` + `nvrtc-builtins64_130.dll` · Python `3.12.10` · NumPy `2.5.2` · SciPy `1.18.1` · Pillow `12.3.0` · FFmpeg `4.1`
- **命令**：`python scripts/run_repro.py --mode full --samples 8 --fresh-cache --out-dir experiments/rtx5070_repro --clean-temp`

| 阶段 | 执行内容 | 状态 | 实测耗时 | 关键指标 / 产出 |
| --- | --- | :---: | ---: | --- |
| `01_pytest` | BVH/场景 + 5400 帧 NumPy 2.x 回归 + NVRTC/Shader 单测 | PASS | `5.13 s` | 6/6 tests passed |
| `02_sound` | `sound.py` 合成 180 秒 48 kHz 双声道环境音/脚步/混响 | PASS | `51.61 s` | `field.wav` (`34,560,044 B`) |
| `03_render_part1_0_3599` | 冷烘焙办公区 5.06M + 泳池 4.17M 光照图 + 渲染 0~3599 帧 | PASS | `51.63 s` | 3600 帧 (1152×864) |
| `04_render_part2_3600_5399` | 渲染 3600~5399 帧（含双骨架实体追踪与高频运动模糊） | PASS | `121.44 s` | 1800 帧 (1152×864) |
| `05_encode_full` | `encode.py` FFmpeg H.264 (CRF 26, GOP 30) + AAC 224k | PASS | `60.22 s` | `raw.mp4` (`53,965,300 B`) |
| `06_finish_mp4` | `finish.py` 移动 `moov` 至文件头 + 逐原子长度/偏移校验 | PASS | `0.31 s` | `Undertow.mp4` (`180.000s / 5400 frames`) |
| `07_review` | `review.py` 解码抽查 33 帧 + 双声道音频统计 | PASS | `2.79 s` | RMS `0.0887`, Peak `0.7533`, Stereo `0.3964` |
| `08_proxy` | `proxy.py` 隔帧 Lanczos 降采样 2700 帧 (640×480) | PASS | `29.73 s` | `rush/` (2700 PNGs) |
| `09_encode_preview` | `encode.py --preview` 封装 15 fps 预览成片 | PASS | `13.65 s` | `preview.mp4` (`16,426,302 B`) |
| **Total** | **全流程端到端复现 + 自动清理临时帧** | **PASS** | **`336.51 s`** | **零错误** |

### 2. 在线自动化 CI 复现（GitHub Actions）

标准 GitHub Actions `ubuntu-latest` 运行器不含 NVIDIA GPU，因此在线 CI（[.github/workflows/ci.yml](.github/workflows/ci.yml)）严格执行全部 CPU 端真实环节并上传日志工件：
- 运行完整 `pytest` 单元测试与 5400 帧 NumPy 2.x 回归检查；
- 在线真实合成 180 秒 48 kHz 立体声 `field.wav`（校验精确字节数 `34,560,044`）；
- 以 5400 张 1152×864 硬链接测试帧配合真实 `field.wav` 端到端跑通 `encode.py` → `finish.py` → `review.py` → `proxy.py` → `encode.py --preview`；
- 若需在线复现完整的 CUDA GPU 光线追踪渲染，请直接打开上方 **Open in Colab** 徽章在免费 Tesla T4 (`compute_75`) 上一键运行。

---

## 快速开始

### 环境要求

- **GPU 渲染**：支持 `compute_75`（Turing / RTX 20 系及以上）的 NVIDIA 显卡 + 驱动 + NVRTC（CUDA Toolkit、CUDA 版 PyTorch 或 `nvidia-cuda-nvrtc` 均可）
- **Python**：3.12+，安装依赖 `pip install -r requirements.txt`
- **编码器**：FFmpeg（推荐，已自动检测）或 Blender 5.2
- **磁盘空间**：完整渲染需预留约 14 GB 临时帧空间（可用 `--clean-temp` 完成后自动清理）

### Windows PowerShell 一键运行

```powershell
# 生成完整 1152x864 @ 30fps 成片 Undertow.mp4
.\run.ps1

# 快速抽样渲染 14 张关键时间点样张 -> checks\
.\run.ps1 -Mode checks

# 轻量预览版 640x480 @ 15fps -> preview.mp4
.\run.ps1 -Mode preview

# 复核成片关键帧与双声道电平 -> proof\
.\run.ps1 -Mode review
```

### 跨平台 Python 复现脚本（带日志与指标归档）

```bash
# 完整 GPU 复现（记录全阶段日志与 JSON 报告，并在完成后自动清理 frames/rush/raw.mp4）
python scripts/run_repro.py --mode full --samples 8 --clean-temp

# 无 GPU 环境的 CPU 流水线验证（与 GitHub Actions CI 一致）
python scripts/run_repro.py --mode ci --clean-temp

# 仅运行单元测试与 5400 帧回归检查
pytest -v tests/test_undertow.py
```

### 镜头时间轴导览

| 录像位置 | 场景 |
| --- | --- |
| `00:00–00:45` | 黄色办公区，封在高处的门、散落文件与停电闪烁；尽头的蓝光穿过柱厅。 |
| `00:45–01:22` | 沿瓷砖梯进入天窗下的深池，经过扶梯、池中台阶与红色救生圈。 |
| `01:22–02:00` | 涉过浅水拱廊，见到跳台，在水面无故泛起涟漪时停步。 |
| `02:00–02:31` | 实体从拱门后钻出，穿过涉水段、检修通道与泳池另一侧，落水后短暂失去信号。 |
| `02:31–03:00` | 重返柱厅与办公区逃亡；摄影机摔落在地毯上，以雪花与静音收尾。 |

---

## 目录结构

```text
Undertow/
├── .github/workflows/ci.yml       # GitHub Actions 在线测试与音频/封装/校核复现流水线
├── docs/images/                   # 实测成片 6 张关键帧抽样图（用于 README 展示）
├── experiments/rtx5070_repro/     # RTX 5070 Ti 完整端到端实测日志与 repro_report.json
├── notebooks/                     # Google Colab T4 GPU 云端一键复现 Notebook
├── scripts/run_repro.py           # 跨平台可复现实验与基准采集脚本
├── tests/test_undertow.py         # BVH、5400 帧 NumPy 2.x 回归、NVRTC 与 Shader 测试集
├── baths.py / setbuild.py         # 办公区与泳池几何体、灯具、光照图集与 SAH BVH
├── compute.py                     # CUDA Driver + NVRTC 运行时编译与多路径库发现
├── negative.cu / water.cuh        # 光追、三轮间接光烘焙、水面折射/焦散与 VHS 后处理核函数
├── timeline.py / tracking.py      # 180 秒镜头轨迹、步态抖动与涟漪时间线
├── visitor.py                     # 双快门非对称关节/纤维束实体 BVH 生成器
├── office.py / sound.py           # 时域物理拟音、呼吸声源滤波与双声道房间混响合成
├── render.py / proxy.py           # 逐帧渲染主程序与隔帧降采样
├── encode.py / finish.py / review.py  # FFmpeg/Blender 双后端封装、MP4 原子优化与复核
└── run.ps1                        # Windows PowerShell 一键启动脚本
```
