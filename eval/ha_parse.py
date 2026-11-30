"""Run with the Python of an OHF-Voice/intents checkout, from inside it: sentences in (JSON list on stdin), the intent
each one matches out (JSON list on stdout, null for no match).

Matches the way `python -m script.intentfest parse` does, with the checkout's own test fixtures as entities, but
loads the intents once instead of once per sentence.
"""

import json
import sys

sys.path.insert(0, ".")

from hassil import Intents, recognize_best  # noqa: E402
from script.intentfest.util import load_fixtures, load_intents_dict  # noqa: E402
from shared import get_slot_lists  # noqa: E402

language = sys.argv[1]
intents = Intents.from_dict(load_intents_dict(language))
slot_lists = get_slot_lists(load_fixtures(language))
out = []
for sentence in json.load(sys.stdin):
    result = recognize_best(sentence, intents, slot_lists=slot_lists, best_slot_name="name")
    out.append(result.intent.name if result else None)
json.dump(out, sys.stdout)
