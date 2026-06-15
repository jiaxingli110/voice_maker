@echo off
set "LOG_DIR=D:\Work\study\AICoding\voice_model\GPT-SoVITS"
call "D:\Work\study\AICoding\voice_model\scripts\start_gpt_sovits_tts.cmd" > "%LOG_DIR%\tts_infer_stdout.log" 2> "%LOG_DIR%\tts_infer_stderr.log"
