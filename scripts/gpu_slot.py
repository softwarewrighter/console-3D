"""Run a command while holding one of a few GPU slots, so several agents can
build and render at once without starting more Blender jobs than the GPU
holds. Waits for a free slot.

  uv run --no-project python -I scripts/gpu_slot.py uv run scripts/build.py 3279 --device METAL --candidate-only

GPU_SLOTS (default 2) sets how many commands run at once.
"""
import fcntl
import os
import subprocess
import sys
import time
from pathlib import Path

LOCKS = Path(__file__).resolve().parents[1]/'work/gpu-slots'


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    LOCKS.mkdir(parents=True, exist_ok=True)
    slots = int(os.environ.get('GPU_SLOTS', '2'))
    waited = False
    while True:
        for i in range(slots):
            handle = open(LOCKS/f'slot-{i}.lock', 'w')
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                handle.close()
                continue
            if waited:
                print(f'gpu_slot: got slot {i}', flush=True)
            sys.exit(subprocess.run(sys.argv[1:]).returncode)  # the lock is released when the process ends
        if not waited:
            print(f'gpu_slot: all {slots} slots busy, waiting', flush=True)
            waited = True
        time.sleep(5)


if __name__ == '__main__':
    main()
