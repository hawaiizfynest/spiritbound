"""Check startup and bundled audio. Written by LJ "HawaiizFynest" Eblacas."""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time


def smoke(executable):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        install = Path(folder)
        game = install / executable.name
        shutil.copy2(executable, game)
        env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
        process = subprocess.Popen([str(game)], cwd=install, env=env)
        try:
            log = install / "audio_status.txt"
            deadline = time.monotonic() + 30
            while time.monotonic() < deadline:
                if process.poll() is not None:
                    raise RuntimeError(f"Game exited during startup ({process.returncode})")
                if log.exists():
                    status = log.read_text(encoding="utf-8")
                    if "Read me:" in status:
                        if "mixer enabled: True" not in status or status.count("  OK  ") != 11:
                            raise RuntimeError("The mixer or bundled WAV files failed validation")
                        time.sleep(1)
                        if process.poll() is not None:
                            raise RuntimeError("Game stopped after startup")
                        print("Packaged game started and found all 11 WAV files.")
                        return
                time.sleep(0.1)
            raise RuntimeError("The game did not reach startup logging")
        finally:
            if process.poll() is None:
                subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"],
                               capture_output=True, check=False)
                process.wait(timeout=10)
                time.sleep(0.25)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path)
    smoke(parser.parse_args().executable.resolve(strict=True))
