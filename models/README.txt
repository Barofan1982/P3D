P3D model folder
================

Future AI depth model files go here.

Recommended production model name:

  depth_vits_int8.onnx

The current prototype can run without this file using a built-in fallback depth
estimator. The final low-end Windows version should use an ONNX INT8 depth model
with onnxruntime CPU.
