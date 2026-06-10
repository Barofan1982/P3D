from __future__ import annotations

import argparse
import sys
from pathlib import Path

import torch
from safetensors.torch import load_file as load_safetensors


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export Depth Anything V2 VITS to ONNX")
    parser.add_argument(
        "--sbs-repo",
        default=r"D:\Test\SBS-2DTo3D",
        help="Path to the SBS-2DTo3D repository containing depth_anything_v2.",
    )
    parser.add_argument(
        "--weights",
        default=r"D:\Test\SBS-2DTo3D\models\depthanything\depth_anything_v2_vits_fp32.safetensors",
        help="Path to the VITS safetensors weights.",
    )
    parser.add_argument(
        "--output",
        default=r"D:\Test\P3D\models\depth_vits_fp32.onnx",
        help="Output ONNX path.",
    )
    parser.add_argument("--input-size", type=int, default=392)
    parser.add_argument("--opset", type=int, default=17)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    sbs_repo = Path(args.sbs_repo)
    weights = Path(args.weights)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)

    sys.path.insert(0, str(sbs_repo))
    from depth_anything_v2.dpt import DepthAnythingV2

    model = DepthAnythingV2(
        encoder="vits",
        features=64,
        out_channels=[48, 96, 192, 384],
    )
    state = load_safetensors(str(weights), device="cpu")
    model.load_state_dict(state)
    model.eval()

    dummy = torch.randn(1, 3, args.input_size, args.input_size, dtype=torch.float32)

    torch.onnx.export(
        model,
        dummy,
        str(output),
        input_names=["image"],
        output_names=["depth"],
        opset_version=args.opset,
        do_constant_folding=True,
        dynamo=False,
    )

    print(f"ONNX={output.resolve()}")
    print(f"SIZE={output.stat().st_size}")


if __name__ == "__main__":
    main()
