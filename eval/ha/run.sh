#!/bin/bash
# End to end: build a home-assistant-intents package from an OHF-Voice/intents checkout, install it next to
# Home Assistant's own test fixtures (pytest-homeassistant-custom-component) and ask the conversation agent the
# Turkish questions in test_tr_*.py. Runs in python:3.14, nothing on the host is changed:
#
#   docker run --rm -v /path/to/intents:/intents:ro -v "$PWD/eval/ha":/e2e:ro python:3.14 bash /e2e/run.sh
#
# Arguments pick test files (default: all). With a directory mounted at /out, test_tr_responses.py writes the
# answers it recorded to /out/ha_responses.json.
set -e
TESTS=${*:-test_tr_*.py}
# pinned so a rerun measures the same Home Assistant: 0.13.375 ships homeassistant 2026.10.4
HA_TEST_PACKAGE=pytest-homeassistant-custom-component==0.13.375
INTENTS_PACKAGE=ce0742af2ce3bd6ee0f09b3232051d41995106ed
apt-get -qq update > /dev/null && apt-get -qq install -y git > /dev/null
git init -q /tmp/intents-package
cd /tmp/intents-package
git fetch -q --depth 1 https://github.com/OHF-Voice/intents-package.git "$INTENTS_PACKAGE"
git -c advice.detachedHead=false checkout -q FETCH_HEAD
rm -rf intents && cp -r /intents intents
pip install -q --root-user-action=ignore "$HA_TEST_PACKAGE" build black 2>&1 | grep -v notice || true
if [ -f requirements.txt ]; then
    pip install -q --root-user-action=ignore -r requirements.txt 2>&1 | grep -v notice || true
fi
REQS=$(python3 -c "
import json, pathlib, homeassistant
base = pathlib.Path(homeassistant.__file__).parent / 'components'
reqs = set()
for c in ['conversation', 'intent', 'homeassistant', 'http']:
    reqs |= set(json.loads((base / c / 'manifest.json').read_text()).get('requirements', []))
print(' '.join(sorted(r for r in reqs if not r.startswith('home-assistant-intents'))))
")
pip install -q --root-user-action=ignore $REQS 2>&1 | grep -v notice || true
# the package built from the checkout replaces the released one
python3 script/merged_output.py home_assistant_intents/data
python3 script/write_languages.py home_assistant_intents/data > home_assistant_intents/languages.py
pip install -q --root-user-action=ignore --no-deps --force-reinstall . 2>&1 | grep -v notice || true
cd /tmp
python3 -c "import homeassistant.const as c; print('homeassistant', c.__version__)"
cp /e2e/test_tr_*.py /tmp/
if [ -d /out ]; then export TVE_OUT=/out/ha_responses.json; fi
python3 -m pytest -q -s -p no:cacheprovider --asyncio-mode=auto $TESTS 2>&1 | grep -v notice | tail -40
