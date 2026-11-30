"""What Home Assistant answers in Turkish when entities look like real ones.

The intents repository checks its Turkish responses against fixture states, where a thermostat's state is a number
("21"). A real thermostat's state is its HVAC mode ("heat") and the room temperature is an attribute, often with a
decimal; covers have a device class. Here the question comes from a voice satellite in the living room, the way
most of these sentences expect it (`context_area`), and the entities are registered in that room. Each case sets
the states, asks through the conversation agent and records the answer. Nothing is asserted about the wording:
eval/ha_responses.py scores the answers.

The answers are written as JSON to $TVE_OUT when it is set.
"""

import json
import os

import pytest
from homeassistant.components import conversation
from homeassistant.components.climate import intent as climate_intent
from homeassistant.components.cover import intent as cover_intent
from homeassistant.const import __version__ as ha_version
from homeassistant.core import Context, HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

ENTITIES = {
    # object id: (domain, friendly name)
    "salon_termostati": ("climate", "Salon Termostatı"),
    "salon_perdesi": ("cover", "Salon Perdesi"),
    "garaj_kapisi": ("cover", "Garaj Kapısı"),
}


def thermostat(mode, current, target=22):
    return {
        "climate.salon_termostati": (
            mode,
            {
                "hvac_modes": ["off", "heat", "cool", "auto"],
                "current_temperature": current,
                "temperature": target,
                "min_temp": 7,
                "max_temp": 35,
                "supported_features": 1,
            },
        )
    }


def cover(object_id, device_class, state):
    return {f"cover.{object_id}": (state, {"device_class": device_class, "supported_features": 3})}


CASES = [
    ("r01", "Sıcaklık kaç derece?", thermostat("heat", 21.5)),
    ("r02", "Sıcaklık kaç derece?", thermostat("cool", 24)),
    ("r03", "Sıcaklık kaç derece?", thermostat("off", 19.0)),
    ("r04", "sıcaklığı 22 dereceye ayarla", thermostat("heat", 20.5, 20)),
    ("r05", "perdeleri kapat", cover("salon_perdesi", "curtain", "open")),
    ("r06", "perdeleri aç", cover("salon_perdesi", "curtain", "closed")),
    ("r07", "garaj kapısını kapat", cover("garaj_kapisi", "garage", "open")),
    ("r08", "garaj kapısını aç", cover("garaj_kapisi", "garage", "closed")),
    ("r09", "perdeleri kapat", {}),
    ("r10", "ışıkları kapat", {}),
]


@pytest.fixture
async def tr_hass(hass: HomeAssistant) -> HomeAssistant:
    await hass.config.async_update(language="tr", time_zone="Europe/Istanbul")
    assert await async_setup_component(hass, "homeassistant", {})
    assert await async_setup_component(hass, "intent", {})
    assert await async_setup_component(hass, "conversation", {})
    # the climate and cover intents without their integrations: their services are mocked below
    await climate_intent.async_setup_intents(hass)
    await cover_intent.async_setup_intents(hass)
    for domain, service in [
        ("climate", "set_temperature"),
        ("cover", "open_cover"),
        ("cover", "close_cover"),
        ("light", "turn_off"),
    ]:
        async_mock_service(hass, domain, service)
    return hass


async def setup_room(hass: HomeAssistant) -> str:
    """The living room, a voice satellite in it and the entities; returns the satellite's device id."""
    entry = MockConfigEntry(domain="test")
    entry.add_to_hass(hass)
    room = ar.async_get(hass).async_create("Salon")
    satellite = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={("test", "satellite")}, name="Salon asistanı"
    )
    dr.async_get(hass).async_update_device(satellite.id, area_id=room.id)
    entities = er.async_get(hass)
    for object_id, (domain, name) in ENTITIES.items():
        entry_ = entities.async_get_or_create(
            domain, "test", object_id, suggested_object_id=object_id, config_entry=entry, original_name=name
        )
        entities.async_update_entity(entry_.entity_id, area_id=room.id)
    return satellite.id


async def test_responses(tr_hass) -> None:
    hass = tr_hass
    satellite = await setup_room(hass)
    answers = []
    for case_id, question, states in CASES:
        for entity_id in hass.states.async_entity_ids():
            hass.states.async_remove(entity_id)
        for entity_id, (state, attrs) in states.items():
            domain, object_id = entity_id.split(".")
            hass.states.async_set(entity_id, state, {"friendly_name": ENTITIES[object_id][1], **attrs})
        await hass.async_block_till_done()
        result = await conversation.async_converse(hass, question, None, Context(), language="tr", device_id=satellite)
        r = result.response
        answer = {
            "id": case_id,
            "question": question,
            "states": {e: {"state": s, **a} for e, (s, a) in states.items()},
            "intent": r.intent.intent_type if r.intent else None,
            "response_type": r.response_type.value,
            "speech": " ".join(r.speech.get("plain", {}).get("speech", "").split()),
        }
        print(json.dumps({k: answer[k] for k in ["id", "question", "intent", "speech"]}, ensure_ascii=False))
        answers.append(answer)
    if os.environ.get("TVE_OUT"):
        with open(os.environ["TVE_OUT"], "w", encoding="utf-8") as fh:
            json.dump({"homeassistant": ha_version, "answers": answers}, fh, ensure_ascii=False, indent=1)
