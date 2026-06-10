from __future__ import annotations

import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageTk

from p3d.engine import create_parallel_3d, settings_for_preset
from p3d.paths import output_dir


APP_TITLE = "P3D"
OUTPUT_DIR = output_dir()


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

        self.preset_var = tk.StringVar(value="normal")
        self.status_var = tk.StringVar(value="Select an image to start.")
        self.file_var = tk.StringVar(value="No image selected.")

        self._build_ui()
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
        ttk.Label(
            side,
            text="2D photo to parallel-eye 3D SBS",
            foreground="#555",
        ).pack(anchor="w", pady=(0, 18))

        ttk.Button(side, text="Choose Image", command=self.choose_image).pack(
            fill="x", pady=(0, 8)
        )
        ttk.Button(side, text="Generate 3D", command=self.generate).pack(
            fill="x", pady=(0, 8)
        )
        ttk.Button(side, text="Open Output Folder", command=self.open_output).pack(
            fill="x", pady=(0, 18)
        )

        ttk.Label(side, text="Stereo Strength").pack(anchor="w")
        for text, value in [("Soft", "soft"), ("Normal", "normal"), ("Strong", "strong")]:
            ttk.Radiobutton(
                side,
                text=text,
                value=value,
                variable=self.preset_var,
            ).pack(anchor="w")

        ttk.Separator(side).pack(fill="x", pady=18)
        ttk.Label(
            side,
            text=(
                "Output is parallel SBS:\n"
                "left-eye image on the left,\n"
                "right-eye image on the right."
            ),
            foreground="#555",
            justify="left",
        ).pack(anchor="w")

        ttk.Label(main, textvariable=self.file_var, foreground="#555").grid(
            row=0, column=0, sticky="ew", pady=(0, 10)
        )

        self.preview_label = ttk.Label(main, anchor="center", text="Preview will appear here.")
        self.preview_label.grid(row=1, column=0, sticky="nsew")

        status = ttk.Label(main, textvariable=self.status_var, foreground="#555")
        status.grid(row=2, column=0, sticky="ew", pady=(10, 0))

    def choose_image(self) -> None:
        filetypes = [
            ("Image files", "*.jpg *.jpeg *.png *.webp *.bmp"),
            ("All files", "*.*"),
        ]
        selected = filedialog.askopenfilename(title="Choose image", filetypes=filetypes)
        if not selected:
            return

        self.input_path = Path(selected)
        self.file_var.set(str(self.input_path))
        self.status_var.set("Ready.")
        self._show_preview(self.input_path)

    def generate(self) -> None:
        if not self.input_path:
            messagebox.showinfo(APP_TITLE, "Please choose an image first.")
            return

        self.status_var.set("Generating 3D image...")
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
            self.status_var.set(f"Done: {self.result_path}")
            self._show_preview(self.result_path)
        else:
            self.status_var.set("Failed.")
            messagebox.showerror(APP_TITLE, str(payload))

        self.after(150, self._poll_worker)

    def _show_preview(self, path: Path) -> None:
        image = Image.open(path).convert("RGB")
        image.thumbnail((640, 480), Image.Resampling.LANCZOS)
        self.preview_image = ImageTk.PhotoImage(image)
        self.preview_label.configure(image=self.preview_image, text="")

    def open_output(self) -> None:
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        import os

        os.startfile(OUTPUT_DIR)


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    app = P3DApp()
    app.mainloop()
