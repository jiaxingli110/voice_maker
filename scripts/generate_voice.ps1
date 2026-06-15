$ErrorActionPreference = "Stop"

$ProjectRoot = "D:\Work\study\AICoding\voice_model"
$Python = Join-Path $ProjectRoot ".conda_envs\GPTSoVits\python.exe"
$Script = Join-Path $ProjectRoot "scripts\synthesize_my_voice.py"

$Text = Read-Host "请输入要合成的中文"
if ([string]::IsNullOrWhiteSpace($Text)) {
    Write-Host "文本为空，已取消。"
    exit 1
}

& $Python $Script $Text
