# Equipment Clip Assembly

A workshop videographer can assemble a synthetic equipment review from tagged clips. The MP4 plays front, side, then detail, substituting a right view for the missing left view.

[Run and verify the demo](#run-and-verify-the-demo)

## Run and verify the demo

Verified on Linux with CPython 3.12.3, pip 24.0, and setuptools 80.9.0. FFmpeg 6.1.1-3ubuntu5+esm15 with libx264 was used to generate and verify the MP4. The build interpreter needs setuptools 68 or newer.

Start in the checkout root in Bash. Install a wheel into a temporary environment and run the demo from outside the checkout.

```bash
PROJECT="$(pwd)"
RUN_DIR="$(mktemp -d)"
python3.12 -m pip wheel --no-build-isolation --no-deps --wheel-dir "$RUN_DIR" .
python3.12 -m venv "$RUN_DIR/venv"
. "$RUN_DIR/venv/bin/activate"
python -m pip install --no-index --no-deps "$RUN_DIR"/*.whl
cd "$RUN_DIR"
```

```bash
python "$PROJECT/tests/test_cli.py"
```

## Engineering decision

The program resolves every required slot before it invokes FFmpeg. It reserves exact matches first, then uses an allowed unused substitute. A missing slot yields a preview diagnostic before encoding or publication.

See the [implementation](src/equipment_clip_assembly.py) and the [regression tests](tests/test_cli.py).

## Run the tests

Run the full suite from the same temporary directory with its environment active.

```bash
python -m unittest discover -s "$PROJECT/tests" -v
```
