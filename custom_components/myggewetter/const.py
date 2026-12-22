"""Constants for the MyggeWetter integration."""

from __future__ import annotations

from datetime import timedelta
from typing import Final

DOMAIN: Final = "myggewetter"

DEFAULT_BASE_URL: Final = "https://wetter.mygge.de"

CONF_ADVANCED: Final = "advanced"
CONF_BASE_URL: Final = "base_url"
CONF_SEARCH: Final = "search"
CONF_PLACE: Final = "place"
CONF_WAKE: Final = "wake"
CONF_DEPART: Final = "depart"

DEFAULT_WAKE: Final = "06:30"
DEFAULT_DEPART: Final = "07:30"

#: One refresh reads /v1/forecast, /v1/notices and (when the server has it)
#: /v1/alltag: three requests per place every 10 minutes. The API allows 120
#: requests per minute and client address, so this stays far below the limit.
UPDATE_INTERVAL: Final = timedelta(minutes=10)

#: /v1/alltag is new with API v15. When the server answers 404 without an error
#: code, ask again only after this long instead of on every refresh.
ALLTAG_RETRY: Final = timedelta(hours=6)

#: The forecast's local day boundaries (MOSMIX days are German days).
LOCAL_TZ: Final = "Europe/Berlin"

MANUFACTURER: Final = "Moonquito"
