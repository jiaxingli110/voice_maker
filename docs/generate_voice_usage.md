# 个人声音模型使用方法

## 推荐方式：不用网页

运行：

```powershell
PowerShell -ExecutionPolicy Bypass -File "D:\Work\study\AICoding\voice_model\scripts\generate_voice.ps1"
```

然后输入要合成的中文。生成的 wav 会出现在：

```text
D:\Work\study\AICoding\voice_model\outputs
```

## 直接命令方式

```powershell
& "D:\Work\study\AICoding\voice_model\.conda_envs\GPTSoVits\python.exe" "D:\Work\study\AICoding\voice_model\scripts\synthesize_my_voice.py" "你好，我正在测试自己的声音模型。"
```

## 当前默认模型

```text
D:\Work\study\AICoding\voice_model\GPT-SoVITS\SoVITS_weights_v2\my_voice_zh_v2_e4_s244.pth
D:\Work\study\AICoding\voice_model\GPT-SoVITS\GPT_weights_v2\my_voice_zh_v2-e8.ckpt
```

## 当前默认参考音频

```text
D:\Work\study\AICoding\voice_model\data\processed\0002.wav
```

参考文本：

```text
早上醒来的时候，窗外已经有了明亮的阳光。
```

说明：参考音频必须是 3 到 10 秒。之前 `0001.wav` 只有约 2.66 秒，不适合作为参考音频。
