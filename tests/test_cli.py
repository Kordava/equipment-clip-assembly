"""Verify equipment-clip-assembly through its installed CLI."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path



def command(*args, expected=0, input=None, cwd=None):
    """Run the installed command and require the expected exit status."""
    result = subprocess.run(["equipment-clip-assembly", *args], input=input, text=True, cwd=cwd,
                            capture_output=True, timeout=12)
    if result.returncode != expected:
        raise AssertionError(f"status {result.returncode}: {result.stderr}")
    return result


class CommandTests(unittest.TestCase):
    """Exercise the external command and its resulting state."""


    def test_video_order_and_missing_view(self):
        """Check frame colors in the encoded MP4 and require a diagnostic for a missing slot."""
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            clips = {"detail": "blue.mp4", "right": "green.mp4", "front": "red.mp4"}
            for file in clips.values():
                subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i",
                                f"color={Path(file).stem}:s=32x32:d=0.5:r=24", "-threads", "1",
                                "-c:v", "libx264", str(root / file)], check=True, timeout=6)
            manifest = root / "scene.json"
            recipe = ["front", "left", "detail"]
            manifest.write_text(json.dumps({"recipe": recipe, "clips": clips}))
            output = root / "review.mp4"
            returned = json.loads(command(manifest, "--output", output).stdout)
            self.assertEqual([clip["clip"] for clip in returned["clips"]], ["front", "right", "detail"])
            for index, time in enumerate(("0.2", "0.7", "1.2")):
                pixel = subprocess.check_output([
                    "ffmpeg", "-nostdin", "-v", "error", "-ss", time, "-i", str(output), "-frames:v", "1",
                    "-vf", "scale=1:1,format=rgb24", "-threads", "1", "-f", "rawvideo", "-"], timeout=8)
                self.assertEqual(len(pixel), 3)
                self.assertGreater(pixel[index], max(value for i, value in enumerate(pixel) if i != index) + 60)
            del clips["right"]
            manifest.write_text(json.dumps({"recipe": recipe, "clips": clips}))
            absent = root / "missing.mp4"
            failed = json.loads(command(manifest, "--output", absent, expected=3).stdout)
            self.assertEqual(failed["missing"], ["left"])
            self.assertFalse(absent.exists())


if __name__ == "__main__":
    unittest.main()
