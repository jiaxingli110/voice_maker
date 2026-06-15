# GPT-SoVITS WebUI 启动守则

## 必须先确认服务是否真的在跑

不要只看浏览器页面。先在 PowerShell 里检查：

```powershell
try { (Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:9872/' -TimeoutSec 8).StatusCode } catch { $_.Exception.Message }
Get-Process python -ErrorAction SilentlyContinue
```

返回 `200` 才表示推理页真的启动成功。

## 推理页固定启动方式

优先双击或运行带日志版本：

```text
D:\Work\study\AICoding\voice_model\scripts\start_gpt_sovits_tts_logged.cmd
```

它会把日志写到：

```text
D:\Work\study\AICoding\voice_model\GPT-SoVITS\tts_infer_stdout.log
D:\Work\study\AICoding\voice_model\GPT-SoVITS\tts_infer_stderr.log
```

普通启动脚本是：

```text
D:\Work\study\AICoding\voice_model\scripts\start_gpt_sovits_tts.cmd
```

这个脚本固定加载：

```text
SoVITS_weights_v2\my_voice_zh_v2_e4_s244.pth
GPT_weights_v2\my_voice_zh_v2-e8.ckpt
```

启动后等待 20 到 60 秒，再打开：

```text
http://127.0.0.1:9872/
```

黑色窗口不能关，关了 `9872` 网页就会打不开。

## 这次修过的稳定性规则

- 推理页 `inbrowser=False`，不让 Gradio 自己尝试打开浏览器。
- 启动脚本明确设置 `version=v2`。
- 启动脚本使用 `python -u`，方便以后看到实时日志。
- 后台启动优先使用 `start_gpt_sovits_tts_logged.cmd`，不要使用嵌套 `cmd /k` 方式。
- 训练页是 `9874`，推理页是 `9872`，参考音频只在 `9872` 推理页里。

## 如果 9872 又打不开

按顺序做：

1. 看有没有 Python 进程。
2. 检查 `http://127.0.0.1:9872/` 是否返回 `200`。
3. 如果没有 Python 进程，重新运行 `scripts\start_gpt_sovits_tts_logged.cmd`。
4. 如果 Python 进程存在但不是 `200`，等待 60 秒再测。
5. 如果超过 5 分钟仍不是 `200`，读取并检查 `tts_infer_stdout.log` 和 `tts_infer_stderr.log` 的最后 50 行。
