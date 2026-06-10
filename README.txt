P3D Portable
============

简体中文
--------

P3D 可以把一张普通 2D 图片转换成平行眼观看的左右分屏 3D 图片。
界面默认简体中文，也可以切换为英文。

便携版目录：

  P3D.exe
  models/
  output/
  config.json
  README.txt

使用流程：

  1. 双击 P3D.exe。
  2. 选择一张图片。
  3. 选择“最柔和、较柔和、柔和”之一，默认是“柔和”。
  4. 点击“生成 3D”。
  5. 结果会保存到 output/。

命名规则：

  - 可执行文件名是 P3D.exe。
  - 项目和目录名保持英文。
  - 输出文件使用英文时间戳命名。
  - 程序可以打开中文路径里的图片，但生成文件名保持英文。
  - 界面文字可以是中文或英文，不影响文件名。

当前版本：

  如果 models/depth_vits_int8.onnx 存在，程序会使用这个模型生成深度图。
  如果模型缺失，程序会使用内置的非 AI 深度估算作为兜底，仍然可以运行。

打包目标：

  内置 ONNX INT8 深度模型使用 onnxruntime CPU 运行，避免依赖 PyTorch，
  让 Windows 便携包更小，也更适合低端电脑。

English
-------

P3D converts one normal 2D image into a parallel-eye side-by-side 3D image.
The UI defaults to Simplified Chinese and can be switched to English.

Portable folder layout:

  P3D.exe
  models/
  output/
  config.json
  README.txt

User workflow:

  1. Double-click P3D.exe.
  2. Choose an image.
  3. Select Softest, Softer, or Soft. The default is Soft.
  4. Click Generate 3D.
  5. Results are saved in output/.

Naming rules:

  - Executable name is P3D.exe.
  - Project and folder names are English.
  - Output files use English timestamp names.
  - The app can open images from Chinese paths, but generated file names stay English.
  - UI text can be Chinese or English without changing file names.

Current prototype:

  This version uses models/depth_vits_int8.onnx when it is available. If the
  model is missing, it falls back to a built-in non-AI depth estimator so the
  app can still run.

Production target:

  The bundled ONNX INT8 depth model runs with onnxruntime CPU. That avoids
  PyTorch and keeps the Windows portable package much smaller and easier for
  low-end PCs.
