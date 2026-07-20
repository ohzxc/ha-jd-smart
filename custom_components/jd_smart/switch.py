"""Switch platform for JD Smart."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import JdSmartConfigEntry
from .entity import JdSmartEntity


@dataclass(frozen=True, kw_only=True)
class JdSmartSwitchDescription(SwitchEntityDescription):
    """JD Smart switch description."""

    stream_id: str


AC_SWITCHES: tuple[JdSmartSwitchDescription, ...] = (
    JdSmartSwitchDescription(
        key="bglight", stream_id="bglight", translation_key="backlight"
    ),
    JdSmartSwitchDescription(
        key="scrdispaly", stream_id="scrdispaly", translation_key="display"
    ),
    JdSmartSwitchDescription(
        key="ecomode", stream_id="ecomode", translation_key="powerful"
    ),
)

PLUG_SWITCH = JdSmartSwitchDescription(
    key="smart_plug",
    stream_id="Power",
    translation_key="smart_plug",
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: JdSmartConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up JD Smart switches."""
    entities: list[JdSmartSwitch] = []
    for coordinator in entry.runtime_data.coordinators.values():
        if coordinator.is_air_conditioner:
            entities.extend(
                JdSmartSwitch(coordinator, description)
                for description in AC_SWITCHES
            )
        elif coordinator.is_plug:
            entities.append(JdSmartSwitch(coordinator, PLUG_SWITCH))
    async_add_entities(entities)


class JdSmartSwitch(JdSmartEntity, SwitchEntity):
    """JD Smart stream switch."""

    entity_description: JdSmartSwitchDescription

    def __init__(
        self,
        coordinator,
        description: JdSmartSwitchDescription,
    ) -> None:
        """Initialize switch."""
        super().__init__(coordinator, description.key)
        self.entity_description = description
        self._attr_translation_key = description.translation_key
        self._cached_is_on: bool | None = None

    @property
    def is_on(self) -> bool | None:
        """Return switch state."""
        value = self.streams.get(self.entity_description.stream_id)
        if value == "1":
            self._cached_is_on = True
            return True
        if value == "0":
            self._cached_is_on = False
            return False
        # Stream value is empty or missing — return last known state
        # to avoid flickering when the API does not consistently
        # report Power on every poll.
        return self._cached_is_on

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn switch on."""
        await self._control(1)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn switch off."""
        await self._control(0)

    async def _control(self, value: int) -> None:
        """Control helper."""
        try:
            await self.coordinator.async_control_streams(
                {self.entity_description.stream_id: value}
            )
        except Exception as err:
            raise HomeAssistantError("Unable to control JD Smart") from err
