import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "video_outputs" / "desktop_app_demo"
EDIT = BASE / "edit"
CAPTURE = EDIT / "capture"
ASSETS = EDIT / "assets"
SEGMENTS = EDIT / "segments"
PREVIEW = EDIT / "preview.mp4"
FINAL = BASE / "final.mp4"


def run(args):
    print(" ".join(str(arg) for arg in args))
    subprocess.run([str(arg) for arg in args], cwd=ROOT, check=True)


def encode_args(duration):
    return [
        "-t", str(duration), "-r", "30", "-c:v", "libx264", "-preset", "medium",
        "-crf", "18", "-pix_fmt", "yuv420p", "-g", "60", "-c:a", "aac",
        "-b:a", "192k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart",
    ]


def app_layout(source):
    return (
        f"[{source}]split=2[bg][fg];"
        "[bg]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,gblur=sigma=28[blur];"
        "[blur]drawbox=x=0:y=0:w=iw:h=ih:color=0x08131f@0.45:t=fill[back];"
        "[fg]scale=1600:940:force_original_aspect_ratio=decrease,"
        "pad=iw+16:ih+16:8:8:color=0x0b1826[front];"
        "[back][front]overlay=(W-w)/2:(H-h)/2[base]"
    )


def render_cards():
    for name, image in (("00-title.mp4", "title.png"), ("05-end.mp4", "end.png")):
        output = SEGMENTS / name
        run([
            "ffmpeg", "-y", "-loop", "1", "-i", ASSETS / image,
            "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
            "-vf", "fps=30,format=yuv420p", *encode_args(5), output,
        ])


def render_intro():
    output = SEGMENTS / "01-intro.mp4"
    filters = (
        app_layout("0:v") + ";"
        "[base][1:v]overlay=0:0:enable='between(t,0,6.5)'[v1];"
        "[v1][2:v]overlay=0:0:enable='between(t,6.5,13.5)'[v2];"
        "[v2][3:v]overlay=0:0:enable='between(t,13.5,22.1)'[vout]"
    )
    run([
        "ffmpeg", "-y", "-i", CAPTURE / "01-intro-role-entry.mp4",
        "-i", ASSETS / "cap_desktop.png", "-i", ASSETS / "cap_roles.png",
        "-i", ASSETS / "cap_input.png", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
        "-filter_complex", filters, "-map", "[vout]", "-map", "4:a",
        *encode_args(22.1), output,
    ])


def render_generation():
    output = SEGMENTS / "02-generation.mp4"
    filters = (
        "[0:v]setpts=PTS/1.65[fast];" + app_layout("fast") + ";"
        "[base][1:v]overlay=0:0[vout]"
    )
    run([
        "ffmpeg", "-y", "-i", CAPTURE / "02-real-generation.mp4",
        "-i", ASSETS / "cap_generate.png", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
        "-filter_complex", filters, "-map", "[vout]", "-map", "2:a",
        *encode_args(30.51), output,
    ])


def render_playback():
    output = SEGMENTS / "03-playback.mp4"
    wav = max((BASE / "generated").glob("*.wav"), key=lambda path: path.stat().st_mtime)
    filters = (
        app_layout("0:v") + ";"
        "[base][1:v]overlay=0:0[vout];"
        "[2:a]adelay=3000,afade=t=in:st=3:d=0.03,afade=t=out:st=7.83:d=0.03,"
        "apad,atrim=0:10,aformat=sample_rates=48000:channel_layouts=stereo[aout]"
    )
    run([
        "ffmpeg", "-y", "-i", CAPTURE / "03-playback-click.mp4",
        "-i", ASSETS / "cap_play.png", "-i", wav,
        "-filter_complex", filters, "-map", "[vout]", "-map", "[aout]",
        *encode_args(10), output,
    ])


def render_output():
    output = SEGMENTS / "04-output.mp4"
    filters = (
        "[0:v]scale=1720:960:force_original_aspect_ratio=decrease,"
        "pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=0x101b28[base];"
        "[base][1:v]overlay=0:0[vout]"
    )
    run([
        "ffmpeg", "-y", "-i", CAPTURE / "04-output-folder.mp4",
        "-i", ASSETS / "cap_output.png", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
        "-filter_complex", filters, "-map", "[vout]", "-map", "2:a",
        *encode_args(8), output,
    ])


def concat_segments():
    concat_file = EDIT / "concat.txt"
    names = ["00-title.mp4", "01-intro.mp4", "02-generation.mp4", "03-playback.mp4", "04-output.mp4", "05-end.mp4"]
    concat_file.write_text("".join(f"file '{(SEGMENTS / name).as_posix()}'\n" for name in names), encoding="utf-8")
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_file, "-c", "copy", PREVIEW])
    run(["ffmpeg", "-y", "-i", PREVIEW, "-c", "copy", FINAL])


def main():
    SEGMENTS.mkdir(parents=True, exist_ok=True)
    render_cards()
    render_intro()
    render_generation()
    render_playback()
    render_output()
    concat_segments()
    print(FINAL)


if __name__ == "__main__":
    main()
