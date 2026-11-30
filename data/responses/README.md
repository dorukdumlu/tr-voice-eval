# Response suite (Home Assistant)

What Home Assistant says back in Turkish, asked through its conversation agent the way a voice satellite asks:
the question comes from a device in the living room ("Salon"), and the thermostat and covers are registered there.
`eval/ha/test_tr_responses.py` sets up each situation and records the answer; `eval/ha_responses.py` scores it.

The entities are shaped like real ones, unlike the fixtures in OHF-Voice/intents:

- a thermostat's state is its HVAC mode (`heat`, `cool`, `off`) and the room temperature is the
  `current_temperature` attribute, which can have a decimal (21.5);
- covers have a device class (`curtain`, `garage`).

`accepted` lists the answers that count as right, separated by `|`. Case and punctuation are ignored. The wording
was chosen by a native speaker; it follows what the Turkish responses already say elsewhere (for example
"{{ area }} alanında ... yok" for missing devices).

The ten cases are a check on the response templates, not a sample of what users ask.
