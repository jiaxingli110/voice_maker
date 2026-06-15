import argparse
import os
import sys
from datetime import datetime
from pathlib import Path

import soundfile as sf


PROJECT_ROOT = Path(__file__).resolve().parents[1]
GSV_ROOT = PROJECT_ROOT / "GPT-SoVITS"
OUTPUT_DIR = PROJECT_ROOT / "outputs"

DEFAULT_REF_AUDIO = PROJECT_ROOT / "data" / "processed" / "0002.wav"
DEFAULT_REF_TEXT = "早上醒来的时候，窗外已经有了明亮的阳光。"
DEFAULT_GPT = GSV_ROOT / "GPT_weights_v2" / "my_voice_zh_v2-e8.ckpt"
DEFAULT_SOVITS = GSV_ROOT / "SoVITS_weights_v2" / "my_voice_zh_v2_e4_s244.pth"


def parse_args():
    parser = argparse.ArgumentParser(description="Generate speech with the trained personal GPT-SoVITS voice.")
    parser.add_argument("text", nargs="?", default="你好，我正在测试自己的声音模型。", help="Text to synthesize.")
    parser.add_argument("--output", default=None, help="Output wav path. Defaults to outputs/my_voice_*.wav.")
    parser.add_argument("--ref-audio", default=str(DEFAULT_REF_AUDIO), help="Reference audio path, 3 to 10 seconds.")
    parser.add_argument("--ref-text", default=DEFAULT_REF_TEXT, help="Transcript of the reference audio.")
    parser.add_argument(
        "--extra-ref-audio",
        action="append",
        default=[],
        help="Extra reference audio path. Can be repeated.",
    )
    return parser.parse_args()


class RefAudio:
    def __init__(self, path):
        self.name = str(path)


def main():
    args = parse_args()
    os.chdir(GSV_ROOT)
    sys.path.insert(0, str(GSV_ROOT))

    os.environ["version"] = "v2"
    os.environ["gpt_path"] = str(DEFAULT_GPT.relative_to(GSV_ROOT))
    os.environ["sovits_path"] = str(DEFAULT_SOVITS.relative_to(GSV_ROOT))
    os.environ["cnhubert_base_path"] = "GPT_SoVITS/pretrained_models/chinese-hubert-base"
    os.environ["bert_path"] = "GPT_SoVITS/pretrained_models/chinese-roberta-wwm-ext-large"
    os.environ["_CUDA_VISIBLE_DEVICES"] = "0"
    os.environ["is_half"] = "True"
    os.environ["is_share"] = "False"
    os.environ["PYTHONUNBUFFERED"] = "1"

    from GPT_SoVITS.inference_webui import get_tts_wav

    ref_audio = Path(args.ref_audio)
    info = sf.info(str(ref_audio))
    duration = info.frames / info.samplerate
    if not 3 <= duration <= 10:
        raise ValueError(f"Reference audio must be 3-10 seconds, got {duration:.2f}s: {ref_audio}")

    OUTPUT_DIR.mkdir(exist_ok=True)
    output = Path(args.output) if args.output else OUTPUT_DIR / f"my_voice_{datetime.now():%Y%m%d_%H%M%S}.wav"
    output.parent.mkdir(parents=True, exist_ok=True)

    result = list(
        get_tts_wav(
            ref_wav_path=str(ref_audio),
            prompt_text=args.ref_text,
            prompt_language="中文",
            text=args.text,
            text_language="中文",
            how_to_cut="不切",
            top_k=15,
            top_p=1,
            temperature=1,
            speed=1,
            inp_refs=[RefAudio(path) for path in args.extra_ref_audio],
            use_cuda_graph=False,
        )
    )
    if not result:
        raise RuntimeError("No audio was generated.")

    sampling_rate, audio = result[-1]
    sf.write(str(output), audio, sampling_rate)
    print(output)


if __name__ == "__main__":
    main()
