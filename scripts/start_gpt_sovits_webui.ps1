$ErrorActionPreference = "Stop"

$Root = "D:\Work\study\AICoding\voice_model"
$EnvPython = Join-Path $Root ".conda_envs\GPTSoVits\python.exe"
$Project = Join-Path $Root "GPT-SoVITS"

Set-Location $Project
& $EnvPython webui.py zh_CN

