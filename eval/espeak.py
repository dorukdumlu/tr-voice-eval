"""espeak-ng from a build directory, without installing it."""

import functools
import os
import subprocess
from pathlib import Path

from common import git_commit


class Espeak:
    def __init__(self, build_dir: Path, voice: str = "tr"):
        self.build_dir = build_dir.resolve()
        self.exe = str(self.build_dir / "src/espeak-ng")
        self.voice = voice
        self.env = dict(os.environ, ESPEAK_DATA_PATH=str(self.build_dir))

    def _run(self, *args: str) -> str:
        out = subprocess.run([self.exe, *args], env=self.env, capture_output=True, text=True, check=True).stdout
        return " ".join(out.split())

    @functools.lru_cache(maxsize=None)
    def ipa(self, text: str) -> str:
        return self._run("-v", self.voice, "-q", "--ipa", "--", text)  # text may start with "-"

    @functools.lru_cache(maxsize=None)
    def mnemonics(self, text: str) -> str:
        """espeak-ng's own phoneme mnemonics (-x), which mark the ordinal suffix as "ndZ"."""
        return self._run("-v", self.voice, "-q", "-x", "--", text)

    def describe(self) -> dict:
        version = self._run("--version").split(" Data at:")[0]  # the rest is a local path
        return {"name": "espeak-ng", "version": version, "commit": git_commit(self.build_dir)}
