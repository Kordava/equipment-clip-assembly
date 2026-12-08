"""Plan a tagged equipment review and render its MP4 locally."""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

SUBSTITUTES = {"left": "right", "right": "left"}


def plan(manifest):
    """Resolve exact slots before using unmatched side views as substitutes."""
    order = manifest["recipe"]
    if not order or len(order) != len(set(order)):
        raise ValueError("recipe must contain distinct slots")
    available = manifest["clips"]
    reserved = set(order).intersection(available)
    resolved, missing = [], []
    for slot in order:
        match = slot if slot in available else SUBSTITUTES.get(slot)
        if match not in available or (match != slot and match in reserved):
            missing.append(slot)
        else:
            reserved.add(match)
            resolved.append({"slot": slot, "clip": match, "file": available[match]})
    return {"clips": resolved, "missing": missing}


def render(selection, base, destination):
    """Encode the planned video and publish it only on successful completion."""
    command = ["ffmpeg", "-nostdin", "-v", "error", "-y"]
    for clip in selection:
        command.extend(["-i", str((base / clip["file"]).resolve())])
    transforms = ";".join(
        f"[{index}:v]scale=320:180,setsar=1,fps=24,format=yuv420p,setpts=PTS-STARTPTS[v{index}]"
        for index in range(len(selection)))
    feeds = "".join(f"[v{index}]" for index in range(len(selection)))
    graph = f"{transforms};{feeds}concat=n={len(selection)}:v=1:a=0[out]"
    staged = None
    try:
        with NamedTemporaryFile(dir=destination.parent, suffix=".mp4", delete=False) as placeholder:
            staged = Path(placeholder.name)
        command += ["-filter_complex_threads", "1", "-filter_complex", graph, "-map", "[out]",
                    "-c:v", "libx264", "-threads", "1", str(staged)]
        subprocess.run(command, check=True, timeout=60, stdin=subprocess.DEVNULL)
        os.link(staged, destination)
    finally:
        if staged is not None:
            staged.unlink(missing_ok=True)


def main():
    """Print the clip plan or render it when all recipe slots are filled."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        result = plan(json.loads(args.manifest.read_text()))
        print(json.dumps(result), flush=True)
        if result["missing"]:
            return 3
        if args.output is not None:
            render(result["clips"], args.manifest.parent, args.output)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        print(error, file=sys.stderr)
        return 2
    return 0
