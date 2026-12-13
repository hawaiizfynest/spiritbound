"""Check startup and bundled audio. Written by LJ "HawaiizFynest" Eblacas."""

import argparse
import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

EXPECTED_AUDIO = {
    'overworld', 'battle', 'title', 'ending', 'hit', 'levelup', 'catch', 'select',
    'back', 'faint', 'heal', 'echo_west', 'echo_heart', 'echo_east',
}


def check_audio(status):
    if 'mixer enabled: True' not in status:
        raise RuntimeError('The packaged audio mixer did not start')
    # The log pads short labels, but a full-width label has only one space before OK.
    found = set()
    for line in status.splitlines():
        fields = line.split(maxsplit=2)
        if len(fields) == 3 and fields[1] == 'OK' and Path(fields[2]).name == fields[0] + '.wav':
            found.add(fields[0])
    missing = EXPECTED_AUDIO - found
    if missing:
        raise RuntimeError('Missing bundled audio: ' + ', '.join(sorted(missing)))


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
                        check_audio(status)
                        time.sleep(1)
                        if process.poll() is not None:
                            raise RuntimeError("Game stopped after startup")
                        print(f"Packaged game started and found all {len(EXPECTED_AUDIO)} WAV files.")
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
