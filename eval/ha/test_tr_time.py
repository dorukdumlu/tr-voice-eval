"""Turkish "saat kaç" through Home Assistant's conversation agent, using Home Assistant's own test fixtures."""

import datetime
from unittest.mock import patch

import pytest
from homeassistant.components import conversation
from homeassistant.core import Context, HomeAssistant
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util

QUESTIONS = [
    "Saat kaç?",
    "Şu anda saat kaç?",
    "Saat kaç olmuş?",
    "Saatin kaç olduğunu biliyor musun?",
    "Lütfen saati söyler misin?",
    "kaç oldu saat",
]
EXPECTED = {
    (1, 2): "Gece biri iki geçiyor",
    (9, 15): "Sabah dokuzu çeyrek geçiyor",
    (9, 35): "Sabah dokuz otuz beş",
    (9, 45): "Sabah ona çeyrek var",
    (12, 30): "Öğlen yarım",
    (0, 0): "Gece yarısı",
    (0, 30): "Gece on iki buçuk",
    (23, 45): "Gece on ikiye çeyrek var",
}


@pytest.fixture
async def tr_hass(hass: HomeAssistant) -> HomeAssistant:
    await hass.config.async_update(language="tr", time_zone="Europe/Istanbul")
    assert await async_setup_component(hass, "homeassistant", {})
    assert await async_setup_component(hass, "intent", {})
    assert await async_setup_component(hass, "conversation", {})
    return hass


async def ask(hass, text, hour, minute):
    now = datetime.datetime(2013, 9, 17, hour, minute, tzinfo=dt_util.get_time_zone("Europe/Istanbul"))
    with patch("homeassistant.components.intent.dt_util.now", return_value=now):
        result = await conversation.async_converse(hass, text, None, Context(), language="tr")
    speech = " ".join(result.response.speech["plain"]["speech"].split())
    return result.response.intent.intent_type if result.response.intent else None, speech


async def test_questions(tr_hass) -> None:
    for q in QUESTIONS:
        intent, speech = await ask(tr_hass, q, 1, 2)
        print(f"{q:38s} {intent} -> {speech}")
        assert intent == "HassGetCurrentTime", q
        assert speech == "Gece biri iki geçiyor", q


async def test_answers(tr_hass) -> None:
    for (h, m), expected in EXPECTED.items():
        intent, speech = await ask(tr_hass, "Saat kaç?", h, m)
        print(f"{h:02d}:{m:02d} {speech}")
        assert speech == expected
