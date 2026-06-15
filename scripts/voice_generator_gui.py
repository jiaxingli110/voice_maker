# -*- coding: utf-8 -*-
import csv
import json
import os
import queue
import shutil
import subprocess
import sys
import threading
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import soundfile as sf


if getattr(sys, "frozen", False):
    PROJECT_ROOT = Path(sys.executable).resolve().parents[1]
else:
    PROJECT_ROOT = Path(__file__).resolve().parents[1]

PYTHON = PROJECT_ROOT / ".conda_envs" / "GPTSoVits" / "python.exe"
SYNTH_SCRIPT = PROJECT_ROOT / "scripts" / "synthesize_my_voice.py"
ROLES_FILE = PROJECT_ROOT / "data" / "voice_roles.json"
ROLE_AUDIO_DIR = PROJECT_ROOT / "data" / "role_refs"
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "outputs"
APP_ICON = PROJECT_ROOT / "assets" / "app_icon.ico"
SUPPORTED_AUDIO_SUFFIXES = {".wav", ".mp3", ".m4a", ".flac"}
CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0


class VoiceGeneratorApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("个人声音生成器")
        self.geometry("940x820")
        self.minsize(860, 760)
        if APP_ICON.exists():
            self.iconbitmap(str(APP_ICON))

        self.roles = self.load_roles()
        self.output_dir = tk.StringVar(value=str(DEFAULT_OUTPUT_DIR))
        self.status = tk.StringVar(value="准备就绪")
        self.selected_role = tk.StringVar(value=self.roles[0]["name"] if self.roles else "")
        self.generated_file = None
        self.log_queue = queue.Queue()

        self.new_role_name = tk.StringVar()
        self.new_role_folder = tk.StringVar()
        self.new_role_metadata = tk.StringVar()

        self.create_widgets()
        self.refresh_role_info()
        self.after(100, self.consume_log_queue)

    def load_roles(self):
        if not ROLES_FILE.exists():
            return []
        with ROLES_FILE.open("r", encoding="utf-8") as f:
            return json.load(f)

    def save_roles(self):
        ROLES_FILE.parent.mkdir(parents=True, exist_ok=True)
        with ROLES_FILE.open("w", encoding="utf-8") as f:
            json.dump(self.roles, f, ensure_ascii=False, indent=2)

    def role_by_name(self, name):
        for role in self.roles:
            if role["name"] == name:
                return role
        return None

    def create_widgets(self):
        root = ttk.Frame(self, padding=16)
        root.pack(fill="both", expand=True)
        root.columnconfigure(0, weight=1)
        root.rowconfigure(1, weight=1)

        ttk.Label(root, text="个人声音生成器", font=("Microsoft YaHei UI", 18, "bold")).grid(
            row=0, column=0, sticky="w"
        )

        self.tabs = ttk.Notebook(root)
        self.tabs.grid(row=1, column=0, sticky="nsew", pady=(12, 0))

        self.generate_tab = ttk.Frame(self.tabs, padding=14)
        self.role_tab = ttk.Frame(self.tabs, padding=14)
        self.tabs.add(self.generate_tab, text="生成语音")
        self.tabs.add(self.role_tab, text="角色管理")

        self.create_generate_tab()
        self.create_role_tab()

    def create_generate_tab(self):
        tab = self.generate_tab
        tab.columnconfigure(0, weight=1)
        tab.rowconfigure(2, weight=2)
        tab.rowconfigure(3, weight=0, minsize=150)

        role_frame = ttk.LabelFrame(tab, text="角色")
        role_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        role_frame.columnconfigure(1, weight=1)

        ttk.Label(role_frame, text="人物角色").grid(row=0, column=0, sticky="w", padx=10, pady=10)
        self.role_combo = ttk.Combobox(
            role_frame,
            textvariable=self.selected_role,
            values=[role["name"] for role in self.roles],
            state="readonly",
        )
        self.role_combo.grid(row=0, column=1, sticky="ew", padx=10, pady=10)
        self.role_combo.bind("<<ComboboxSelected>>", lambda _event: self.refresh_role_info())

        self.role_info = ttk.Label(role_frame, text="", foreground="#555")
        self.role_info.grid(row=1, column=0, columnspan=2, sticky="w", padx=10, pady=(0, 10))

        out_frame = ttk.LabelFrame(tab, text="输出")
        out_frame.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        out_frame.columnconfigure(1, weight=1)

        ttk.Label(out_frame, text="输出目录").grid(row=0, column=0, sticky="w", padx=10, pady=10)
        ttk.Entry(out_frame, textvariable=self.output_dir).grid(row=0, column=1, sticky="ew", padx=10, pady=10)
        ttk.Button(out_frame, text="选择...", command=self.choose_output_dir).grid(row=0, column=2, padx=10, pady=10)

        text_frame = ttk.LabelFrame(tab, text="要生成的文字")
        text_frame.grid(row=2, column=0, sticky="nsew")
        text_frame.rowconfigure(0, weight=1)
        text_frame.columnconfigure(0, weight=1)

        self.text_box = tk.Text(text_frame, wrap="word", font=("Microsoft YaHei UI", 12), height=8)
        self.text_box.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        self.text_box.insert("1.0", "你好，我正在测试自己的声音模型。")

        progress_frame = ttk.LabelFrame(tab, text="进度")
        progress_frame.grid(row=3, column=0, sticky="nsew", pady=(10, 0))
        progress_frame.columnconfigure(0, weight=1)
        progress_frame.rowconfigure(1, weight=1)

        self.progress = ttk.Progressbar(progress_frame, mode="determinate", maximum=100, value=0)
        self.progress.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 6))

        self.log_box = tk.Text(progress_frame, height=5, wrap="word", state="disabled", font=("Microsoft YaHei UI", 10))
        self.log_box.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))

        button_frame = ttk.Frame(tab)
        button_frame.grid(row=4, column=0, sticky="ew", pady=(14, 8))
        button_frame.columnconfigure(0, weight=1)

        self.generate_button = ttk.Button(button_frame, text="生成语音", command=self.generate)
        self.generate_button.grid(row=0, column=1, padx=(0, 8))
        self.play_button = ttk.Button(button_frame, text="播放结果", command=self.play_result, state="disabled")
        self.play_button.grid(row=0, column=2, padx=(0, 8))
        ttk.Button(button_frame, text="打开输出目录", command=self.open_output_dir).grid(row=0, column=3)

        ttk.Label(tab, textvariable=self.status, relief="sunken", anchor="w").grid(
            row=5, column=0, sticky="ew", pady=(6, 0)
        )

    def create_role_tab(self):
        tab = self.role_tab
        tab.columnconfigure(1, weight=1)
        tab.rowconfigure(6, weight=1)

        ttk.Label(tab, text="新建角色", font=("Microsoft YaHei UI", 14, "bold")).grid(
            row=0, column=0, columnspan=3, sticky="w"
        )

        ttk.Label(tab, text="角色名").grid(row=1, column=0, sticky="w", padx=(0, 10), pady=(16, 8))
        ttk.Entry(tab, textvariable=self.new_role_name).grid(row=1, column=1, columnspan=2, sticky="ew", pady=(16, 8))

        ttk.Label(tab, text="素材文件夹").grid(row=2, column=0, sticky="w", padx=(0, 10), pady=8)
        ttk.Entry(tab, textvariable=self.new_role_folder).grid(row=2, column=1, sticky="ew", pady=8)
        ttk.Button(tab, text="选择文件夹...", command=self.choose_role_folder).grid(row=2, column=2, padx=(10, 0), pady=8)

        ttk.Label(tab, text="metadata.csv").grid(row=3, column=0, sticky="w", padx=(0, 10), pady=8)
        ttk.Entry(tab, textvariable=self.new_role_metadata).grid(row=3, column=1, sticky="ew", pady=8)
        ttk.Button(tab, text="选择 metadata...", command=self.choose_role_metadata).grid(
            row=3, column=2, padx=(10, 0), pady=8
        )

        hint = (
            "metadata.csv 用来对应多段音频和多段文本，必须包含 audio,text 两列。"
            "audio 可以写相对素材文件夹的路径，也可以写绝对路径。程序会筛选 3 到 10 秒的音频。"
            "第一条有效素材作为主参考，其余素材作为额外参考参与音色融合。"
        )
        ttk.Label(tab, text=hint, foreground="#555", wraplength=760).grid(
            row=4, column=0, columnspan=3, sticky="nw", pady=(12, 12)
        )

        ttk.Button(tab, text="生成角色声音", command=self.create_role).grid(row=5, column=2, sticky="e")

        roles_frame = ttk.LabelFrame(tab, text="已有角色")
        roles_frame.grid(row=6, column=0, columnspan=3, sticky="nsew", pady=(16, 0))
        roles_frame.columnconfigure(0, weight=1)
        roles_frame.rowconfigure(0, weight=1)
        self.roles_list = tk.Listbox(roles_frame, height=8)
        self.roles_list.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        role_buttons = ttk.Frame(roles_frame)
        role_buttons.grid(row=0, column=1, sticky="ns", padx=(0, 10), pady=10)
        ttk.Button(role_buttons, text="设为当前角色", command=self.select_existing_role).pack(fill="x", pady=(0, 6))
        ttk.Button(role_buttons, text="删除角色", command=self.delete_existing_role).pack(fill="x", pady=(0, 6))
        ttk.Button(role_buttons, text="打开素材目录", command=self.open_existing_role_folder).pack(fill="x")
        self.refresh_roles_list()

    def refresh_role_info(self):
        role = self.role_by_name(self.selected_role.get())
        self.role_info.config(text=role.get("description", "") if role else "未找到角色配置")

    def refresh_role_combo(self):
        names = [role["name"] for role in self.roles]
        self.role_combo.config(values=names)
        if self.selected_role.get() not in names and names:
            self.selected_role.set(names[0])
        self.refresh_role_info()
        self.refresh_roles_list()

    def refresh_roles_list(self):
        if not hasattr(self, "roles_list"):
            return
        self.roles_list.delete(0, "end")
        for role in self.roles:
            refs_count = len(role.get("refs", []))
            self.roles_list.insert("end", f"{role['name']}  ({refs_count} 段参考)")

    def get_selected_role_index(self):
        if not hasattr(self, "roles_list"):
            return None
        selection = self.roles_list.curselection()
        if not selection:
            messagebox.showwarning("提示", "请先在已有角色列表里选择一个角色。")
            return None
        index = selection[0]
        if index >= len(self.roles):
            return None
        return index

    def select_existing_role(self):
        index = self.get_selected_role_index()
        if index is None:
            return
        self.selected_role.set(self.roles[index]["name"])
        self.refresh_role_info()
        self.tabs.select(self.generate_tab)

    def delete_existing_role(self):
        index = self.get_selected_role_index()
        if index is None:
            return
        role = self.roles[index]
        if len(self.roles) <= 1:
            messagebox.showwarning("提示", "至少需要保留一个角色。")
            return
        ok = messagebox.askyesno("确认删除", f"确定删除角色“{role['name']}”吗？\n这只会删除角色配置，不会批量删除素材文件。")
        if not ok:
            return
        self.roles.pop(index)
        self.save_roles()
        self.selected_role.set(self.roles[0]["name"])
        self.refresh_role_combo()
        self.status.set(f"已删除角色：{role['name']}")

    def open_existing_role_folder(self):
        index = self.get_selected_role_index()
        if index is None:
            return
        role = self.roles[index]
        refs = role.get("refs") or []
        if refs:
            folder = (PROJECT_ROOT / refs[0]["audio"]).parent
        else:
            folder = ROLE_AUDIO_DIR
        folder.mkdir(parents=True, exist_ok=True)
        os.startfile(folder)

    def choose_output_dir(self):
        path = filedialog.askdirectory(initialdir=self.output_dir.get() or str(DEFAULT_OUTPUT_DIR))
        if path:
            self.output_dir.set(path)

    def choose_role_folder(self):
        path = filedialog.askdirectory(title="选择角色素材文件夹")
        if path:
            self.new_role_folder.set(path)
            metadata = Path(path) / "metadata.csv"
            if metadata.exists():
                self.new_role_metadata.set(str(metadata))

    def choose_role_metadata(self):
        initial = self.new_role_folder.get() or str(PROJECT_ROOT)
        path = filedialog.askopenfilename(
            title="选择 metadata.csv",
            initialdir=initial,
            filetypes=[("CSV 文件", "*.csv"), ("所有文件", "*.*")],
        )
        if path:
            self.new_role_metadata.set(path)

    def discover_role_samples(self, folder, metadata_path):
        folder = Path(folder)
        metadata = Path(metadata_path)
        if not folder.exists():
            raise ValueError("素材文件夹不存在。")
        if not metadata.exists():
            raise ValueError("metadata.csv 不存在。")

        samples = []
        with metadata.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            if not reader.fieldnames or "audio" not in reader.fieldnames or "text" not in reader.fieldnames:
                raise ValueError("metadata.csv 必须包含 audio 和 text 两列。")
            for row in reader:
                audio_value = (row.get("audio") or "").strip()
                text = (row.get("text") or "").strip()
                if not audio_value or not text:
                    continue
                audio_path = Path(audio_value)
                if not audio_path.is_absolute():
                    audio_path = folder / audio_path
                samples.append({"audio": audio_path, "text": text})

        valid = []
        for sample in samples:
            audio_path = sample["audio"]
            if not audio_path.exists():
                continue
            if audio_path.suffix.lower() not in SUPPORTED_AUDIO_SUFFIXES:
                continue
            info = sf.info(str(audio_path))
            duration = info.frames / info.samplerate
            if 3 <= duration <= 10:
                valid.append(sample)
        return valid

    def create_role(self):
        name = self.new_role_name.get().strip()
        folder_path = self.new_role_folder.get().strip()
        metadata_path = self.new_role_metadata.get().strip()

        if not name:
            messagebox.showerror("错误", "请输入角色名。")
            return
        if self.role_by_name(name):
            messagebox.showerror("错误", "角色名已存在。")
            return
        if not folder_path:
            messagebox.showerror("错误", "请选择素材文件夹。")
            return
        if not metadata_path:
            messagebox.showerror("错误", "请选择 metadata.csv。")
            return

        try:
            samples = self.discover_role_samples(folder_path, metadata_path)
        except Exception as exc:
            messagebox.showerror("错误", f"读取角色素材失败：{exc}")
            return

        if not samples:
            messagebox.showerror("错误", "没有找到有效素材。请确认音频存在、metadata.csv 对应正确，且音频时长为 3 到 10 秒。")
            return

        ROLE_AUDIO_DIR.mkdir(parents=True, exist_ok=True)
        safe_name = "".join(ch for ch in name if ch.isalnum() or ch in ("_", "-")) or f"role_{len(self.roles) + 1}"
        role_dir = ROLE_AUDIO_DIR / safe_name
        role_dir.mkdir(parents=True, exist_ok=True)

        refs = []
        for index, sample in enumerate(samples, start=1):
            src = sample["audio"]
            dest = role_dir / f"{index:04d}{src.suffix.lower()}"
            shutil.copy2(str(src), str(dest))
            refs.append({"audio": str(dest.relative_to(PROJECT_ROOT)).replace("\\", "/"), "text": sample["text"]})

        primary = refs[0]
        role = {
            "name": name,
            "description": f"角色参考素材：{len(refs)} 段",
            "ref_audio": primary["audio"],
            "ref_text": primary["text"],
            "refs": refs,
            "gpt_model": "GPT-SoVITS/GPT_weights_v2/my_voice_zh_v2-e8.ckpt",
            "sovits_model": "GPT-SoVITS/SoVITS_weights_v2/my_voice_zh_v2_e4_s244.pth",
        }
        self.roles.append(role)
        self.save_roles()
        self.refresh_role_combo()
        self.selected_role.set(name)
        self.refresh_role_info()
        self.tabs.select(self.generate_tab)
        messagebox.showinfo("完成", f"角色“{name}”已创建，共使用 {len(refs)} 段有效参考素材。")

    def append_log(self, text):
        self.log_box.config(state="normal")
        self.log_box.insert("end", text)
        self.log_box.see("end")
        self.log_box.config(state="disabled")

    def clear_log(self):
        self.log_box.config(state="normal")
        self.log_box.delete("1.0", "end")
        self.log_box.config(state="disabled")

    def consume_log_queue(self):
        try:
            while True:
                kind, value = self.log_queue.get_nowait()
                if kind == "log":
                    self.append_log(value)
                elif kind == "status":
                    text, progress = value
                    self.status.set(text)
                    self.progress["value"] = progress
                elif kind == "success":
                    self.on_success(value)
                elif kind == "error":
                    self.on_error(value)
        except queue.Empty:
            pass
        self.after(100, self.consume_log_queue)

    def generate(self):
        role = self.role_by_name(self.selected_role.get())
        text = self.text_box.get("1.0", "end").strip()
        if not role:
            messagebox.showerror("错误", "请选择一个人物角色。")
            return
        if not text:
            messagebox.showerror("错误", "请输入要生成的文字。")
            return

        output_dir = Path(self.output_dir.get()).expanduser()
        output_name = f"{role['name']}_{datetime.now():%Y%m%d_%H%M%S}.wav"
        output_path = output_dir / output_name

        self.clear_log()
        self.progress["value"] = 0
        self.append_log("开始生成...\n")
        self.generated_file = None
        self.generate_button.config(state="disabled")
        self.play_button.config(state="disabled")
        self.status.set("正在准备...")

        threading.Thread(target=self.run_generation, args=(role, text, output_path), daemon=True).start()

    def run_generation(self, role, text, output_path):
        ref_audio = PROJECT_ROOT / role["ref_audio"]
        cmd = [
            str(PYTHON),
            "-u",
            str(SYNTH_SCRIPT),
            text,
            "--output",
            str(output_path),
            "--ref-audio",
            str(ref_audio),
            "--ref-text",
            role["ref_text"],
        ]
        for ref in role.get("refs", [])[1:]:
            cmd.extend(["--extra-ref-audio", str(PROJECT_ROOT / ref["audio"])])

        try:
            self.log_queue.put(("status", ("正在加载模型...", 10)))
            process = subprocess.Popen(
                cmd,
                cwd=str(PROJECT_ROOT),
                env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"},
                text=True,
                encoding="utf-8",
                errors="replace",
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                creationflags=CREATE_NO_WINDOW,
            )

            output_tail = []
            assert process.stdout is not None
            for line in process.stdout:
                output_tail.append(line)
                output_tail = output_tail[-80:]
                self.handle_process_line(line)

            return_code = process.wait()
            if return_code != 0:
                raise RuntimeError("".join(output_tail)[-3000:] or f"生成进程退出码：{return_code}")

            self.log_queue.put(("status", ("保存完成", 100)))
            self.generated_file = output_path
            self.log_queue.put(("log", f"输出文件：{output_path}\n"))
            self.log_queue.put(("success", output_path))
        except Exception as exc:
            self.log_queue.put(("error", str(exc)))

    def handle_process_line(self, line):
        stripped = line.strip()
        if not stripped:
            return
        if "loading sovits" in stripped:
            self.log_queue.put(("status", ("正在加载 SoVITS 模型...", 20)))
            self.log_queue.put(("log", "正在加载 SoVITS 模型...\n"))
        elif "实际输入的参考文本" in stripped:
            self.log_queue.put(("status", ("正在处理参考音频...", 35)))
            self.log_queue.put(("log", "正在处理参考音频...\n"))
        elif "实际输入的目标文本(切句后)" in stripped:
            self.log_queue.put(("status", ("正在切分文本...", 50)))
            self.log_queue.put(("log", "正在切分文本...\n"))
        elif "前端处理后的文本" in stripped:
            self.log_queue.put(("status", ("正在生成语音...", 70)))
            self.log_queue.put(("log", "正在生成语音...\n"))
        elif stripped.lower().endswith(".wav") and ":" in stripped:
            self.log_queue.put(("status", ("正在保存文件...", 95)))

    def on_success(self, output_path):
        self.generate_button.config(state="normal")
        self.play_button.config(state="normal")
        self.status.set(f"生成完成：{output_path}")
        self.progress["value"] = 100
        self.append_log(f"生成完成：{output_path}\n")
        messagebox.showinfo("生成完成", f"语音已保存到：\n{output_path}")

    def on_error(self, error_text):
        self.generate_button.config(state="normal")
        self.status.set("生成失败")
        self.progress["value"] = 0
        self.append_log(f"生成失败：\n{error_text}\n")
        messagebox.showerror("生成失败", error_text)

    def play_result(self):
        if self.generated_file and Path(self.generated_file).exists():
            os.startfile(self.generated_file)
        else:
            messagebox.showwarning("提示", "还没有可播放的生成结果。")

    def open_output_dir(self):
        path = Path(self.output_dir.get())
        path.mkdir(parents=True, exist_ok=True)
        os.startfile(path)

if __name__ == "__main__":
    app = VoiceGeneratorApp()
    app.mainloop()
