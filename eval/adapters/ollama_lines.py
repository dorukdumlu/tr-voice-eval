"""A local model served by Ollama as a text normalizer, for eval/tn_command.py: one text per line in, one out.

The same instruction as the Claude adapters (tn_prompt.py), temperature 0, one request at a time, as a voice agent
makes them during a call. The time each request takes is written to --timings as JSON, with the GPU noted by the
caller; it includes Ollama's prompt processing and generation, not the network.

  python eval/adapters/ollama_lines.py --model qwen2.5:7b-instruct --timings timings.json < texts.txt
"""

import argparse
import json
import statistics
import sys
import time
import urllib.request
from pathlib import Path

from tn_prompt import SYSTEM


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--model", required=True)
    p.add_argument("--url", default="http://127.0.0.1:11434/api/chat")
    p.add_argument("--timings", type=Path, help="append the time of each request here")
    args = p.parse_args()

    def normalize(text: str) -> tuple[str, float]:
        body = {
            "model": args.model,
            "stream": False,
            "options": {"temperature": 0},
            "keep_alive": "30m",
            "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": text}],
        }
        request = urllib.request.Request(
            args.url,
            json.dumps(body).encode("utf-8"),
            # a proxy in front of a hosted server (RunPod's) refuses urllib's default User-Agent
            {"Content-Type": "application/json", "User-Agent": "tr-voice-eval"},
        )
        start = time.perf_counter()
        with urllib.request.urlopen(request, timeout=300) as response:
            said = json.loads(response.read().decode("utf-8"))["message"]["content"]
        return " ".join(said.split()), time.perf_counter() - start  # one line out per line in

    texts = sys.stdin.buffer.read().decode("utf-8").splitlines()
    normalize(texts[0])  # load the model before timing
    results = [normalize(t) for t in texts]
    sys.stdout.reconfigure(encoding="utf-8")
    for said, _ in results:
        print(said)
    if args.timings:
        seconds = [s for _, s in results]
        old = json.loads(args.timings.read_text(encoding="utf-8")) if args.timings.exists() else []
        old.append({"model": args.model, "n": len(seconds), "seconds": [round(s, 3) for s in seconds]})
        args.timings.write_text(json.dumps(old) + "\n", encoding="utf-8")
        print(f"median {statistics.median(seconds):.2f} s over {len(seconds)} requests", file=sys.stderr)


if __name__ == "__main__":
    main()
