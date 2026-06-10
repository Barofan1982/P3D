# P3D

## 简体中文

P3D 是一个 Windows 便携工具，可以把一张普通 2D 图片转换成平行眼观看的左右分屏 3D 图片。

这个项目面向不太熟悉电脑操作的用户：

- 文件名和目录名保持英文，减少 Windows 兼容问题。
- 桌面界面默认简体中文，也可以切换为英文。
- 离线 CPU 推理，不需要联网生成。
- 立体强度以舒适为优先，只保留“最柔和、较柔和、柔和”三档。
- 打包后不需要单独安装 Python。
- 输出格式是平行眼 SBS：左眼图在左边，右眼图在右边。

### 便携版目录

```text
P3D/
  P3D.exe
  models/
    depth_vits_int8.onnx
  output/
  README.txt
```

### 使用流程

1. 双击 `P3D.exe`。
2. 点击“选择图片”。
3. 选择“最柔和、较柔和、柔和”之一，默认是“柔和”。
4. 点击“生成 3D”。
5. 生成结果会保存到 `output/` 目录。

### 开发

安装依赖：

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
.\.venv\Scripts\python.exe -m pip install -r requirements-ai.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

运行桌面程序：

```powershell
.\.venv\Scripts\python.exe P3D.py
```

命令行测试：

```powershell
.\.venv\Scripts\python.exe p3d_cli.py path\to\image.jpg --output output --preset soft
```

可用参数是 `ultra_soft`、`softer`、`soft`。桌面程序默认使用 `soft`。

构建便携版：

```powershell
powershell -ExecutionPolicy Bypass -File scripts\build_portable.ps1
```

构建结果：

```text
dist/P3D/P3D.exe
```

### 模型

内置模型文件：

```text
models/depth_vits_int8.onnx
```

它来自 Depth Anything V2 VITS，并经过 INT8 动态量化，适合 CPU-only 的 Windows 便携包。

如果 ONNX 模型缺失，P3D 会使用内置的非 AI 深度估算作为兜底，程序仍然可以运行。

## English

P3D is a portable Windows tool that converts one normal 2D image into a parallel-eye side-by-side 3D image.

The app is designed for non-technical users:

- English file and folder names for Windows compatibility.
- A simple desktop UI, defaulting to Simplified Chinese with an English switch.
- Offline CPU inference.
- Comfort-first stereo presets: Softest, Softer, and Soft.
- No Python installation needed in the packaged build.
- Output order is parallel SBS: left-eye image on the left, right-eye image on the right.

### Portable Layout

```text
P3D/
  P3D.exe
  models/
    depth_vits_int8.onnx
  output/
  README.txt
```

### User Workflow

1. Double-click `P3D.exe`.
2. Choose an image.
3. Select Softest, Softer, or Soft. The default is Soft.
4. Click Generate 3D.
5. Results are saved in `output/`.

### Development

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

### Model

The bundled model is:

```text
models/depth_vits_int8.onnx
```

It is exported from Depth Anything V2 VITS and dynamically quantized to INT8 for a smaller CPU-only Windows package.

If the ONNX model is missing, P3D falls back to a built-in non-AI depth estimator so the app can still run.
