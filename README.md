# P3D

P3D is a portable Windows tool that converts one normal 2D image into a parallel-eye side-by-side 3D image.

The app is designed for non-technical users:

- English file and folder names for Windows compatibility.
- A simple desktop UI, defaulting to Simplified Chinese with an English switch.
- Offline CPU inference.
- Comfort-first stereo presets: Softest, Softer, and Soft.
- No Python installation needed in the packaged build.
- Output order is parallel SBS: left-eye image on the left, right-eye image on the right.

## Portable Layout

```text
P3D/
  P3D.exe
  models/
    depth_vits_int8.onnx
  output/
  README.txt
```

## Development

Install dependencies:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
.\.venv\Scripts\python.exe -m pip install -r requirements-ai.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

Run the app:

```powershell
.\.venv\Scripts\python.exe P3D.py
```

Run a command-line test:

```powershell
.\.venv\Scripts\python.exe p3d_cli.py path\to\image.jpg --output output --preset soft
```

Available presets are `ultra_soft`, `softer`, and `soft`. The desktop app defaults to `soft`.

Build the portable folder:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\build_portable.ps1
```

The result is:

```text
dist/P3D/P3D.exe
```

## UI Language

The UI defaults to Simplified Chinese (`zh`) and can be switched to English from the language selector in the main window.

The executable name, project folders, model files, output files, and config files stay English-only for Windows compatibility.

## Model

The bundled model is:

```text
models/depth_vits_int8.onnx
```

It is exported from Depth Anything V2 VITS and dynamically quantized to INT8 for a smaller CPU-only Windows package.

If the ONNX model is missing, P3D falls back to a built-in non-AI depth estimator so the app can still run.
