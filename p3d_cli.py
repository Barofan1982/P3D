from __future__ import annotations

import argparse
from pathlib import Path

from p3d.engine import create_parallel_3d, settings_for_preset


def main() -> None:
    parser = argparse.ArgumentParser(description="P3D command line test runner")
    parser.add_argument("image", help="Input image path")
    parser.add_argument("--output", default="output", help="Output directory")
    parser.add_argument(
        "--preset",
        choices=["ultra_soft", "softer", "soft"],
        default="soft",
        help="Stereo softness preset",
    )
    args = parser.parse_args()

    settings = settings_for_preset(args.preset)
    result = create_parallel_3d(Path(args.image), Path(args.output), settings)
    print(f"SBS={result.sbs_path}")
    print(f"DEPTH={result.depth_path}")
    print(f"LEFT={result.left_path}")
    print(f"RIGHT={result.right_path}")


if __name__ == "__main__":
    main()
