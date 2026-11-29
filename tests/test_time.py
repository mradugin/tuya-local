"""Tests for the time entity."""

from datetime import time
from unittest.mock import AsyncMock, Mock

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.tuya_local.const import (
    CONF_DEVICE_ID,
    CONF_PROTOCOL_VERSION,
    CONF_TYPE,
    DOMAIN,
)
from custom_components.tuya_local.helpers.device_config import TuyaEntityConfig
from custom_components.tuya_local.time import TuyaLocalTime, async_setup_entry


@pytest.mark.asyncio
async def test_init_entry(hass):
    """Test the initialisation."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            CONF_TYPE: "mustool_mt15mt29_airbox",
            CONF_DEVICE_ID: "dummy",
            CONF_PROTOCOL_VERSION: "auto",
        },
    )
    m_add_entities = Mock()
    m_device = AsyncMock()

    hass.data[DOMAIN] = {
        "dummy": {"device": m_device},
    }

    await async_setup_entry(hass, entry, m_add_entities)
    assert type(hass.data[DOMAIN]["dummy"]["time_alarm_1"]) is TuyaLocalTime
    m_add_entities.assert_called_once()


@pytest.mark.asyncio
async def test_init_entry_fails_if_device_has_no_time(hass):
    """Test initialisation when device has no matching entity"""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            CONF_TYPE: "simple_switch",
            CONF_DEVICE_ID: "dummy",
            CONF_PROTOCOL_VERSION: "auto",
        },
    )
    m_add_entities = Mock()
    m_device = AsyncMock()

    hass.data[DOMAIN] = {
        "dummy": {"device": m_device},
    }
    try:
        await async_setup_entry(hass, entry, m_add_entities)
        assert False
    except ValueError:
        pass
    m_add_entities.assert_not_called()


@pytest.mark.asyncio
async def test_init_entry_fails_if_config_is_missing(hass):
    """Test initialisation when device has no matching entity"""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            CONF_TYPE: "non_existing",
            CONF_DEVICE_ID: "dummy",
            CONF_PROTOCOL_VERSION: "auto",
        },
    )
    m_add_entities = Mock()
    m_device = AsyncMock()

    hass.data[DOMAIN] = {
        "dummy": {"device": m_device},
    }
    try:
        await async_setup_entry(hass, entry, m_add_entities)
        assert False
    except ValueError:
        pass
    m_add_entities.assert_not_called()


def _hms_time(dps, dp_config):
    mock_device = AsyncMock()
    mock_device.get_property = Mock()
    mock_device.get_property.side_effect = lambda arg: dps.get(arg)
    config = TuyaEntityConfig(
        Mock(),
        {"entity": "time", "name": "Test", "dps": [dp_config]},
    )
    return TuyaLocalTime(mock_device, config), mock_device


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "current,expected",
    [
        ("02:00", "23:45"),
        ("02:00:00", "23:45:30"),
        ("0200", "2345"),
        ("020000", "234530"),
        (None, "23:45"),
    ],
)
async def test_set_hms_follows_current_format(current, expected):
    """Setting an hms time keeps the string layout the device uses."""
    entity, device = _hms_time(
        {"1": current}, {"id": "1", "name": "hms", "type": "string"}
    )
    await entity.async_set_value(time(23, 45, 30))
    device.async_set_properties.assert_called_once_with({"1": expected})


@pytest.mark.asyncio
async def test_set_hms_in_writable_json_field():
    """An hms time stored in a json field is written back into the json."""
    entity, device = _hms_time(
        {"1": '{"m":2,"dt":0,"ss":"02:00","se":"06:00"}'},
        {
            "id": "1",
            "name": "hms",
            "type": "string",
            "json_path": "ss",
            "json_writable": True,
        },
    )
    assert entity.native_value == time(2, 0)
    await entity.async_set_value(time(22, 30))
    device.async_set_properties.assert_called_once_with(
        {"1": '{"m":2,"dt":0,"ss":"22:30","se":"06:00"}'}
    )
