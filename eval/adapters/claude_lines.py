"""Claude as a text normalizer, as a line filter for eval/tn_command.py: one text per line in, one out.

Each text is a separate request with the same short instruction: write numbers, dates, times, amounts, units and
abbreviations the way they are read aloud in Turkish, and keep the rest. The model is not told the suites'
conventions ("ka" for K, "lira" for TL), so a reading the suite does not accept counts as a failure even where it
is defensible; the failures are kept in the run so they can be read.

Credentials come from the environment (ANTHROPIC_API_KEY) as the Anthropic SDK reads them; nothing is stored
here. Every run is billed. The models that answered are written to stderr.

  python eval/adapters/claude_lines.py [--model claude-opus-5-5] [--effort medium] < texts.txt
"""

import argparse
import sys
from concurrent.futures import ThreadPoolExecutor

import anthropic

SYSTEM = (
    "Sen bir Türkçe ses sentezleyicinin önündeki metin normalleştiricisin. Sana verilen metinde sayıları, tarihleri, "
    "saatleri, para tutarlarını, yüzdeleri, birimleri, telefon ve hesap numaralarını, kısaltmaları ve sembolleri bir "
    "Türkçe konuşanın yüksek sesle okuyacağı gibi yazıyla yaz; ekleri okunuşa göre çekimle. Metnin geri kalanını "
    "değiştirme, açıklama ekleme. Yalnızca dönüştürülmüş metni yaz."
)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--model", default="claude-opus-5-5")
    p.add_argument("--effort", default="medium", choices=["low", "medium", "high", "xhigh", "max"])
    p.add_argument("--workers", type=int, default=8)
    args = p.parse_args()
    client = anthropic.Anthropic()

    def normalize(text: str) -> tuple[str, str]:
        response = client.beta.messages.create(
            model=args.model,
            max_tokens=2048,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",  # a declined request is re-run on a fallback model; the model that answered is kept
            output_config={"effort": args.effort},
            system=SYSTEM,
            messages=[{"role": "user", "content": text}],
        )
        if response.stop_reason == "refusal":
            return "", f"{response.model} (refused)"
        said = "".join(block.text for block in response.content if block.type == "text")
        return " ".join(said.split()), response.model  # one line out per line in

    texts = sys.stdin.buffer.read().decode("utf-8").splitlines()
    with ThreadPoolExecutor(args.workers) as pool:
        results = list(pool.map(normalize, texts))
    sys.stdout.reconfigure(encoding="utf-8")
    for said, _ in results:
        print(said)
    models = sorted({model for _, model in results})
    print(f"answered by: {', '.join(models)}", file=sys.stderr)


if __name__ == "__main__":
    main()
