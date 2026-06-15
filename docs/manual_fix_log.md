# 补录处理记录

补录来源：

```text
C:\Users\Administrator\Documents\录音\录音 (14).m4a
C:\Users\Administrator\Documents\录音\录音 (15).m4a
```

已转换并保存：

```text
D:\Work\study\AICoding\voice_model\data\manual_fixes\rerecord_14.wav
D:\Work\study\AICoding\voice_model\data\manual_fixes\rerecord_15.wav
```

## 已替换到训练数据的片段

`rerecord_14.wav` 切为 7 段，用于：

```text
0050.wav
0054.wav
0067.wav
0103.wav
```

`rerecord_15.wav` 切为 10 段，用于整组：

```text
0071.wav
0072.wav
0073.wav
0074.wav
0075.wav
0076.wav
0077.wav
0078.wav
0079.wav
0080.wav
```

说明：`0071`、`0074`、`0079` 在两个补录文件中都出现过，最终训练数据采用 `rerecord_15.wav` 的整组版本。

