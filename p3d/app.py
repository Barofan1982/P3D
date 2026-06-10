from __future__ import annotations

import json
import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageTk

from p3d.engine import create_parallel_3d, settings_for_preset
from p3d.paths import app_dir, output_dir, resource_dir


APP_TITLE = "P3D"
OUTPUT_DIR = output_dir()
PRESETS = ("ultra_soft", "softer", "soft")

LANG_LABELS = {
    "zh": "简体中文",
    "en": "English",
}

LANG_FROM_LABEL = {label: key for key, label in LANG_LABELS.items()}

TEXT = {
    "zh": {
        "tagline": "单张照片生成平行眼 3D 左右图",
        "choose": "选择图片",
        "generate": "生成 3D",
        "open_output": "打开输出文件夹",
        "strength": "柔和程度",
        "ultra_soft": "最柔和",
        "softer": "较柔和",
        "soft": "柔和",
        "language": "界面语言",
        "hint": "输出为平行眼 SBS：\n左眼图在左边，\n右眼图在右边。",
        "no_image": "尚未选择图片。",
        "select_start": "请选择一张图片开始。",
        "preview": "预览会显示在这里。",
        "ready": "已选择图片，可以生成。",
        "generating": "正在生成 3D 图片...",
        "done": "已完成：{path}",
        "failed": "生成失败。",
        "choose_title": "选择图片",
        "image_files": "图片文件",
        "all_files": "所有文件",
        "need_image": "请先选择一张图片。",
    },
    "en": {
        "tagline": "2D photo to parallel-eye 3D SBS",
        "choose": "Choose Image",
        "generate": "Generate 3D",
        "open_output": "Open Output Folder",
        "strength": "Stereo Softness",
        "ultra_soft": "Softest",
        "softer": "Softer",
        "soft": "Soft",
        "language": "Language",
        "hint": "Output is parallel SBS:\nleft-eye image on the left,\nright-eye image on the right.",
        "no_image": "No image selected.",
        "select_start": "Select an image to start.",
        "preview": "Preview will appear here.",
        "ready": "Ready.",
        "generating": "Generating 3D image...",
        "done": "Done: {path}",
        "failed": "Failed.",
        "choose_title": "Choose image",
        "image_files": "Image files",
        "all_files": "All files",
        "need_image": "Please choose an image first.",
    },
}


def load_config() -> dict[str, object]:
    for path in (app_dir() / "config.json", resource_dir() / "config.json"):
        if not path.exists():
            continue
        try:
            with path.open("r", encoding="utf-8") as file:
                data = json.load(file)
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(data, dict):
            return data
    return {}


def default_language(config: dict[str, object]) -> str:
    value = config.get("default_language")
    if isinstance(value, str) and value in LANG_LABELS:
        return value
    return "zh"


def default_preset(config: dict[str, object]) -> str:
    value = config.get("default_preset")
    if isinstance(value, str) and value in PRESETS:
        return value
    return "soft"


class P3DApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("920x620")
        self.minsize(820, 540)

        self.input_path: Path | None = None
        self.result_path: Path | None = None
        self.preview_image: ImageTk.PhotoImage | None = None
        self.worker_queue: queue.Queue[tuple[str, object]] = queue.Queue()
        self.config = load_config()

        self.preset_var = tk.StringVar(value=default_preset(self.config))
        self.language_var = tk.StringVar(value=LANG_LABELS[default_language(self.config)])
        self.status_var = tk.StringVar()
        self.file_var = tk.StringVar()
        self.preview_var = tk.StringVar()

        self.tagline_label: ttk.Label | None = None
        self.choose_button: ttk.Button | None = None
        self.generate_button: ttk.Button | None = None
        self.open_output_button: ttk.Button | None = None
        self.strength_label: ttk.Label | None = None
        self.language_label: ttk.Label | None = None
        self.hint_label: ttk.Label | None = None
        self.preset_buttons: dict[str, ttk.Radiobutton] = {}

        self._build_ui()
        self._apply_language()
        self.after(150, self._poll_worker)

    def _build_ui(self) -> None:
        self.columnconfigure(0, weight=0)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        side = ttk.Frame(self, padding=16)
        side.grid(row=0, column=0, sticky="ns")

        main = ttk.Frame(self, padding=16)
        main.grid(row=0, column=1, sticky="nsew")
        main.columnconfigure(0, weight=1)
        main.rowconfigure(1, weight=1)

        ttk.Label(side, text="P3D", font=("Segoe UI", 22, "bold")).pack(anchor="w")
        self.tagline_label = ttk.Label(
            side,
            foreground="#555",
        )
        self.tagline_label.pack(anchor="w", pady=(0, 18))

        self.choose_button = ttk.Button(side, command=self.choose_image)
        self.choose_button.pack(fill="x", pady=(0, 8))
        self.generate_button = ttk.Button(side, command=self.generate)
        self.generate_button.pack(fill="x", pady=(0, 8))
        self.open_output_button = ttk.Button(side, command=self.open_output)
        self.open_output_button.pack(fill="x", pady=(0, 18))

        self.strength_label = ttk.Label(side)
        self.strength_label.pack(anchor="w")
        for value in PRESETS:
            button = ttk.Radiobutton(
                side,
                value=value,
                variable=self.preset_var,
            )
            button.pack(anchor="w")
            self.preset_buttons[value] = button

        ttk.Separator(side).pack(fill="x", pady=18)

        self.language_label = ttk.Label(side)
        self.language_label.pack(anchor="w")
        language_combo = ttk.Combobox(
            side,
            textvariable=self.language_var,
            values=list(LANG_LABELS.values()),
            state="readonly",
            width=18,
        )
        language_combo.pack(anchor="w", fill="x", pady=(4, 14))
        language_combo.bind("<<ComboboxSelected>>", lambda _event: self._apply_language())

        self.hint_label = ttk.Label(
            side,
            foreground="#555",
            justify="left",
        )
        self.hint_label.pack(anchor="w")

        ttk.Label(main, textvariable=self.file_var, foreground="#555").grid(
            row=0, column=0, sticky="ew", pady=(0, 10)
        )

        self.preview_label = ttk.Label(main, anchor="center", textvariable=self.preview_var)
        self.preview_label.grid(row=1, column=0, sticky="nsew")

        status = ttk.Label(main, textvariable=self.status_var, foreground="#555")
        status.grid(row=2, column=0, sticky="ew", pady=(10, 0))

    def choose_image(self) -> None:
        t = self._text()
        filetypes = [
            (t["image_files"], "*.jpg *.jpeg *.png *.webp *.bmp"),
            (t["all_files"], "*.*"),
        ]
        selected = filedialog.askopenfilename(title=t["choose_title"], filetypes=filetypes)
        if not selected:
            return

        self.input_path = Path(selected)
        self.file_var.set(str(self.input_path))
        self.status_var.set(t["ready"])
        self._show_preview(self.input_path)

    def generate(self) -> None:
        t = self._text()
        if not self.input_path:
            messagebox.showinfo(APP_TITLE, t["need_image"])
            return

        self.status_var.set(t["generating"])
        preset = self.preset_var.get()
        thread = threading.Thread(
            target=self._generate_worker,
            args=(self.input_path, preset),
            daemon=True,
        )
        thread.start()

    def _generate_worker(self, input_path: Path, preset: str) -> None:
        try:
            settings = settings_for_preset(preset)  # type: ignore[arg-type]
            result = create_parallel_3d(input_path, OUTPUT_DIR, settings)
            self.worker_queue.put(("done", result.sbs_path))
        except Exception as exc:
            self.worker_queue.put(("error", exc))

    def _poll_worker(self) -> None:
        try:
            kind, payload = self.worker_queue.get_nowait()
        except queue.Empty:
            self.after(150, self._poll_worker)
            return

        if kind == "done":
            self.result_path = Path(payload)
            self.status_var.set(self._text()["done"].format(path=self.result_path))
            self._show_preview(self.result_path)
        else:
            self.status_var.set(self._text()["failed"])
            messagebox.showerror(APP_TITLE, str(payload))

        self.after(150, self._poll_worker)

    def _show_preview(self, path: Path) -> None:
        image = Image.open(path).convert("RGB")
        image.thumbnail((640, 480), Image.Resampling.LANCZOS)
        self.preview_image = ImageTk.PhotoImage(image)
        self.preview_label.configure(image=self.preview_image)
        self.preview_var.set("")

    def open_output(self) -> None:
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        import os

        os.startfile(OUTPUT_DIR)

    def _language(self) -> str:
        return LANG_FROM_LABEL.get(self.language_var.get(), "zh")

    def _text(self) -> dict[str, str]:
        return TEXT[self._language()]

    def _apply_language(self) -> None:
        t = self._text()
        assert self.tagline_label is not None
        assert self.choose_button is not None
        assert self.generate_button is not None
        assert self.open_output_button is not None
        assert self.strength_label is not None
        assert self.language_label is not None
        assert self.hint_label is not None

        self.tagline_label.configure(text=t["tagline"])
        self.choose_button.configure(text=t["choose"])
        self.generate_button.configure(text=t["generate"])
        self.open_output_button.configure(text=t["open_output"])
        self.strength_label.configure(text=t["strength"])
        self.language_label.configure(text=t["language"])
        self.hint_label.configure(text=t["hint"])
        for key, button in self.preset_buttons.items():
            button.configure(text=t[key])

        if self.input_path is None:
            self.file_var.set(t["no_image"])
            self.status_var.set(t["select_start"])
        elif self.result_path is None:
            self.status_var.set(t["ready"])
        else:
            self.status_var.set(t["done"].format(path=self.result_path))

        if self.preview_image is None:
            self.preview_var.set(t["preview"])


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    app = P3DApp()
    app.mainloop()
