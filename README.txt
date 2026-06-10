P3D Portable
============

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
