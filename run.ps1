<#
.SYNOPSIS
    Undertow (暗流) 本地一键运行脚本（Windows PowerShell）。

.DESCRIPTION
    自动选择合适的 Python 环境（优先本地 .venv 或含 numpy/scipy/Pillow 与 CUDA NVRTC 的环境），
    按步骤生成音频、GPU 光追帧序列、FFmpeg/Blender 封装与 MP4 校核成片。

.EXAMPLE
    .\run.ps1                  # 生成完整 1152x864 @ 30fps 成片 Undertow.mp4
    .\run.ps1 -Mode preview    # 生成轻量 640x480 @ 15fps 预览片 preview.mp4
    .\run.ps1 -Mode checks     # 快速抽样渲染 14 张关键时间点样张到 checks\
    .\run.ps1 -Mode review     # 复核 Undertow.mp4 的画面与双声道音频电平
    .\run.ps1 -Mode proxy      # 基于已有 frames\ 隔帧降采样生成 preview.mp4
#>
param(
    [ValidateSet('full', 'preview', 'checks', 'review', 'proxy')]
    [string]$Mode = 'full',
    [int]$Samples = 8,
    [string]$Python = '',
    [string]$FFmpeg = ''
)

$ErrorActionPreference = 'Stop'
$Root = $PSScriptRoot

function Test-PythonEnv([string]$Exe) {
    if (-not $Exe -or -not (Test-Path $Exe)) { return $false }
    try {
        & $Exe -c "import numpy, scipy, PIL" 2>$null
        return ($LASTEXITCODE -eq 0)
    } catch {
        return $false
    }
}

function Test-PythonHasNvrtc([string]$Exe) {
    $venvRoot = Split-Path (Split-Path $Exe -Parent) -Parent
    $torchLib = Join-Path $venvRoot 'Lib\site-packages\torch\lib'
    $nvidiaBin = Join-Path $venvRoot 'Lib\site-packages\nvidia\cuda_nvrtc\bin'
    foreach ($d in @($torchLib, $nvidiaBin)) {
        if ((Test-Path $d) -and (Get-ChildItem -Path $d -Filter 'nvrtc64_*.dll' -ErrorAction SilentlyContinue)) {
            return $true
        }
    }
    return $false
}

function Resolve-Python {
    if ($Python) {
        if (-not (Test-PythonEnv $Python)) {
            throw "指定的 Python 无法导入 numpy/scipy/PIL: $Python"
        }
        return $Python
    }
    if ($env:UNDERTOW_PYTHON -and (Test-PythonEnv $env:UNDERTOW_PYTHON)) {
        return $env:UNDERTOW_PYTHON
    }

    $candidates = New-Object System.Collections.Generic.List[string]
    $candidates.Add((Join-Path $Root '.venv\Scripts\python.exe'))
    $candidates.Add((Join-Path $Root 'venv\Scripts\python.exe'))

    # 自动发现同级工作区中带虚拟环境的 Python（优先含 CUDA NVRTC 的环境）
    $parentDir = Split-Path $Root -Parent
    if ($parentDir -and (Test-Path $parentDir)) {
        $discovered = Get-ChildItem -Path $parentDir -Directory -Depth 1 -ErrorAction SilentlyContinue |
            Where-Object { $_.Name -match '^\.?venv' } |
            ForEach-Object { Join-Path $_.FullName 'Scripts\python.exe' } |
            Where-Object { Test-Path $_ }
        foreach ($exe in ($discovered | Where-Object { Test-PythonHasNvrtc $_ })) {
            $candidates.Add($exe)
        }
        foreach ($exe in $discovered) {
            if (-not $candidates.Contains($exe)) { $candidates.Add($exe) }
        }
    }

    if ($env:LOCALAPPDATA) {
        $candidates.Add((Join-Path $env:LOCALAPPDATA 'Python\pythoncore-3.12-64\python.exe'))
        $candidates.Add((Join-Path $env:LOCALAPPDATA 'Python\pythoncore-3.14-64\python.exe'))
    }
    $cmdPy = Get-Command python -ErrorAction SilentlyContinue
    if ($cmdPy -and $cmdPy.Source -notmatch 'WindowsApps') {
        $candidates.Add($cmdPy.Source)
    }

    foreach ($c in $candidates) {
        if (Test-PythonEnv $c) { return $c }
    }
    throw "未找到已安装 numpy、scipy 和 Pillow 的 Python 环境。请先运行 `pip install -r requirements.txt`，或通过 `-Python <python.exe>` / 环境变量 `UNDERTOW_PYTHON` 指定解释器路径。"
}

function Invoke-Step([string]$Title, [string]$Exe, [string[]]$StepArgs) {
    Write-Host "`n=== $Title ===" -ForegroundColor Cyan
    & $Exe @StepArgs
    if ($LASTEXITCODE -ne 0) {
        throw "步骤失败 (exit code $LASTEXITCODE): $Title"
    }
}

$PyExe = Resolve-Python
Write-Host "工作目录: $Root" -ForegroundColor Green
Write-Host "Python  : $PyExe" -ForegroundColor Green

$ffArgs = @()
if ($FFmpeg) { $ffArgs = @('--ffmpeg', $FFmpeg) }

switch ($Mode) {
    'checks' {
        Invoke-Step '抽样渲染 14 张关键时间点画面 -> checks\' $PyExe @(
            (Join-Path $Root 'render.py'),
            '--width', '768', '--samples', '6', '--out', 'checks',
            '--times', '8', '37', '58', '61.5', '84', '104', '114', '119.8', '120.6', '130.7', '143.2', '153.5', '167.5', '177.8'
        )
    }
    'preview' {
        if (-not (Test-Path (Join-Path $Root 'field.wav'))) {
            Invoke-Step '合成 180 秒 48kHz 双声道音频 -> field.wav' $PyExe @((Join-Path $Root 'sound.py'))
        } else {
            Write-Host "`n已存在 field.wav，跳过音频合成（如需重算请先删除 field.wav）。" -ForegroundColor Yellow
        }
        Invoke-Step '渲染轻量版 2700 帧 (640x480 @ 15fps) -> rush\' $PyExe @((Join-Path $Root 'render.py'), '--preview')
        Invoke-Step '封装轻量版视频 -> preview.mp4' $PyExe (@((Join-Path $Root 'encode.py'), '--preview') + $ffArgs)
    }
    'proxy' {
        if (-not (Test-Path (Join-Path $Root 'field.wav'))) {
            Invoke-Step '合成 180 秒 48kHz 双声道音频 -> field.wav' $PyExe @((Join-Path $Root 'sound.py'))
        }
        Invoke-Step '从 frames\ 隔帧降采样 -> rush\' $PyExe @((Join-Path $Root 'proxy.py'))
        Invoke-Step '封装轻量版视频 -> preview.mp4' $PyExe (@((Join-Path $Root 'encode.py'), '--preview') + $ffArgs)
    }
    'review' {
        Invoke-Step '复核 Undertow.mp4 关键帧与双声道电平 -> proof\' $PyExe (@((Join-Path $Root 'review.py')) + $ffArgs)
    }
    'full' {
        Invoke-Step '步骤 1/5: 合成 180 秒 48kHz 双声道音频 -> field.wav' $PyExe @((Join-Path $Root 'sound.py'))
        Invoke-Step "步骤 2/5: GPU 渲染第 0~3599 帧 (samples=$Samples) -> frames\" $PyExe @(
            (Join-Path $Root 'render.py'), '--end', '3600', '--samples', "$Samples"
        )
        Invoke-Step "步骤 3/5: GPU 渲染第 3600~5399 帧 (samples=$Samples) -> frames\" $PyExe @(
            (Join-Path $Root 'render.py'), '--start', '3600', '--samples', "$Samples"
        )
        Invoke-Step '步骤 4/5: 封装音视频 -> raw.mp4' $PyExe (@((Join-Path $Root 'encode.py')) + $ffArgs)
        Invoke-Step '步骤 5/5: 移动索引至文件头并校核 -> Undertow.mp4' $PyExe @((Join-Path $Root 'finish.py'))
        Write-Host "`n完成！最终成片位于: $(Join-Path $Root 'Undertow.mp4')" -ForegroundColor Green
    }
}
