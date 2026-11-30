"""Turkish date questions through Home Assistant's conversation agent, using Home Assistant's own test fixtures."""

import datetime
from unittest.mock import patch

import pytest
from homeassistant.components import conversation
from homeassistant.core import Context, HomeAssistant
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util

QUESTIONS = [
    "Bugün ayın kaçı?",
    "Bugün günlerden ne?",
    "Bugün hangi gün?",
    "Bugünün tarihi ne?",
    "Lütfen tarihi söyler misin?",
    "günlerden ne bugün",
]
DATES = {
    (2013, 9, 17): "Bugün 17 Eylül, Salı",
    (2024, 2, 29): "Bugün 29 Şubat, Perşembe",
    (2026, 1, 1): "Bugün 1 Ocak, Perşembe",
    (2026, 11, 30): "Bugün 30 Kasım, Pazartesi",
}


@pytest.fixture
async def tr_hass(hass: HomeAssistant) -> HomeAssistant:
    await hass.config.async_update(language="tr", time_zone="Europe/Istanbul")
    assert await async_setup_component(hass, "homeassistant", {})
    assert await async_setup_component(hass, "intent", {})
    assert await async_setup_component(hass, "conversation", {})
    return hass


async def ask(hass, text, y, m, d):
    now = datetime.datetime(y, m, d, 10, 0, tzinfo=dt_util.get_time_zone("Europe/Istanbul"))
    with patch("homeassistant.components.intent.dt_util.now", return_value=now):
        result = await conversation.async_converse(hass, text, None, Context(), language="tr")
    speech = " ".join(result.response.speech["plain"]["speech"].split())
    return result.response.intent.intent_type if result.response.intent else None, speech


async def test_questions(tr_hass) -> None:
    for q in QUESTIONS:
        intent, speech = await ask(tr_hass, q, 2013, 9, 17)
        print(f"{q:30s} {intent} -> {speech}")
        assert intent == "HassGetCurrentDate", q
        assert speech == "Bugün 17 Eylül, Salı", q


async def test_answers(tr_hass) -> None:
    for (y, m, d), expected in DATES.items():
        intent, speech = await ask(tr_hass, "Bugün ayın kaçı?", y, m, d)
        print(f"{y}-{m:02d}-{d:02d} {speech}")
        assert speech == expected
