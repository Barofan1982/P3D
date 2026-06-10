from __future__ import annotations

import argparse
from pathlib import Path

from onnxruntime.quantization import QuantType, quantize_dynamic


def main() -> None:
    parser = argparse.ArgumentParser(description="Quantize P3D depth ONNX model")
    parser.add_argument(
        "--input",
        default=r"D:\Test\P3D\models\depth_vits_fp32.onnx",
    )
    parser.add_argument(
        "--output",
        default=r"D:\Test\P3D\models\depth_vits_int8.onnx",
    )
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    quantize_dynamic(
        model_input=str(input_path),
        model_output=str(output_path),
        weight_type=QuantType.QInt8,
    )

    print(f"INT8={output_path.resolve()}")
    print(f"SIZE={output_path.stat().st_size}")


if __name__ == "__main__":
    main()
