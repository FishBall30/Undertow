# 暗流 / UNDERTOW
### 1996 年 8 月 14 日 · 180 秒

虚构的第一人称后室录像。1152 × 864，4∶3，30 fps，5400 帧，48 kHz 双声道。片中有强弱不规则的闪光、快速手持运动和突发响声。初次播放请降低音量。

## 在本机重建

解压后在 Undertow 目录打开 PowerShell。整个镜头、程序材质、照明、光学失真、字形、音效和房间脉冲响应都由代码生成，无需影片、贴图、模型或录音素材。

测试配置为 Windows、Python 3.12、GeForce RTX 4070、CUDA NVRTC、Blender 5.2.2 LTS。需要能够运行 compute_75 的 NVIDIA 显卡、驱动和 NVRTC 动态链接库。compute.py 从 CUDA_PATH 的 bin、Python 环境的 torch/lib 或 nvidia/cuda_nvrtc/bin 搜索 NVRTC 和同版本的 builtins。请预留约 15 GB 临时空间。Blender 用作视频编码器。

```powershell
python -m pip install -r requirements.txt
$blender = 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'
python sound.py
python render.py --end 3600 --samples 8
python render.py --start 3600 --samples 8
& $blender -b -t 8 -noaudio --factory-startup --python-exit-code 1 --python encode.py
python finish.py
```

正式成片为 Undertow.mp4。-noaudio 仅禁用交互式声音设备，音频仍由序列编辑器封装。finish.py 将索引移至文件头并验证视频帧数、音画时长和分辨率。也可以用一次 python render.py --samples 8 连续生成全片，段落交界处的上一帧残影会略有区别。

## 轻量版和复核

在 5400 张画面都存在时运行以下命令。proxy.py 从原序列隔帧降采样，输出 640 × 480、15 fps 的小片。encode.py 的 --preview 读取 rush 文件夹。review.py 从正式片中解码抽查画面到 proof，报告双声道的电平。
 
```powershell
python proxy.py
& $blender -b -t 8 -noaudio --factory-startup --python-exit-code 1 --python encode.py -- --preview
& $blender -b -t 8 -noaudio --factory-startup --python-exit-code 1 --python review.py
```

也可以直接抽样检查几个时间点。--times 的参数以秒为单位。

```powershell
python render.py --width 768 --samples 6 --out checks --times 8 37 58 61.5 84 104 114 119.8 120.6 130.7 143.2 153.5 167.5 177.8
```

## 镜头设计

| 录像位置 | 场景 |
| --- | --- |
| 00:00–00:45 | 黄色办公区，封在高处的门，文件和停电。尽头的蓝光穿过柱厅。 |
| 00:45–01:22 | 沿瓷砖梯进入天窗下的深池，经过扶梯、池中台阶和红色救生圈。 |
| 01:22–02:00 | 涉过浅水拱廊，见到跳台，在水面无故出现涟漪时停下。 |
| 02:00–02:31 | 实体从拱门后钻出，经过涉水段、检修通道和泳池另一侧，落水后短暂失去信号。 |
| 02:31–03:00 | 重返柱厅，沿陌生又熟悉的路径逃亡。摄影机摔到地毯上，雪花与静音收尾。 |

## 代码导览

- setbuild.py 和 baths.py 定义办公室与水池的几何结构、灯具、天窗和空间索引。
- compute.py 通过 CUDA 驱动调用 NVRTC。negative.cu 和 water.cuh 实现光线求交、三轮间接光传递、天光、镜面反射、折射、水下吸收、瓷砖和壁纸材质、快门采样、镜头和磁带效果。
- timeline.py 统一步点、路径、涟漪和变焦时刻。tracking.py 提供办公段的步态、转身和跌落曲线。visitor.py 用非对称关节及纤维束构造实体，每个快门使用两组骨架姿态。
- office.py 合成办公空间的录音。sound.py 复用首尾片段，生成池水、气泡、鞋底、呼吸、追赶声、空间混响和变焦电机并混合。
- render.py 负责逐帧生成画面与缓存。encode.py、finish.py、proxy.py 和 review.py 负责成片与检查。

水面采用随时间变化的法线场和视角相关双向光线，入水瞬间用程序化气泡与曝光衰减表现。焦散、波纹、声学响应和跑动都是近似模拟。不同设备和编码器版本可能产生细微差异。

