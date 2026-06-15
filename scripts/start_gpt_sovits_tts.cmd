@echo off
set "gpt_path=GPT_weights_v2\my_voice_zh_v2-e8.ckpt"
set "sovits_path=SoVITS_weights_v2\my_voice_zh_v2_e4_s244.pth"
set "version=v2"
set "cnhubert_base_path=GPT_SoVITS\pretrained_models\chinese-hubert-base"
set "bert_path=GPT_SoVITS\pretrained_models\chinese-roberta-wwm-ext-large"
set "_CUDA_VISIBLE_DEVICES=0"
set "is_half=True"
set "infer_ttswebui=9872"
set "is_share=False"
set "PYTHONUNBUFFERED=1"
cd /d D:\Work\study\AICoding\voice_model\GPT-SoVITS
"D:\Work\study\AICoding\voice_model\.conda_envs\GPTSoVits\python.exe" -u -s GPT_SoVITS\inference_webui.py zh_CN
