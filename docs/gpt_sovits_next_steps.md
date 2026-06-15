# GPT-SoVITS 下一步

WebUI 地址：

```text
http://127.0.0.1:9874
```

启动脚本：

```text
D:\Work\study\AICoding\voice_model\scripts\start_gpt_sovits_webui.ps1
```

训练数据已经准备在：

```text
D:\Work\study\AICoding\voice_model\data\processed
D:\Work\study\AICoding\voice_model\data\metadata\metadata.csv
```

## 建议操作

1. 打开 WebUI。
2. 进入 `1-GPT-SoVITS-TTS`。
3. 先使用数据集相关工具导入音频和标注。
4. 数据目录选择 `data\processed`。
5. 标注文件选择 `data\metadata\metadata.csv`。
6. 先跑一版短训练，不要一开始就拉很长 epoch。

## 当前环境

- GPU：NVIDIA GeForce RTX 5060 Ti 16GB
- Python：3.11.15
- PyTorch：2.11.0+cu128
- CUDA 可用：是

## 本次安装调整

- `install.ps1` 改为用 pip 安装 CMake，复用系统 ffmpeg。
- 下载改用 `curl.exe -L`，解决 308 重定向问题。
- 保留下载压缩包，不自动删除。
- `opencc` 固定为 Windows 可用的 `1.1.9`。
- `fastapi/starlette` 降到 Gradio 4.x 兼容版本。
- `webui.py` 绑定到 `127.0.0.1`，不自动打开浏览器。

