"""Small client for the public MyggeWetter API (https://wetter.mygge.de/v1)."""

from __future__ import annotations

from typing import Any

import aiohttp

USER_AGENT = "HomeAssistant-MyggeWetter/0.1.0"
TIMEOUT = aiohttp.ClientTimeout(total=20)


class MyggeError(Exception):
    """The API could not be reached or answered with an error."""


class MyggeRateLimited(MyggeError):
    """429: too many requests from this address."""


class MyggeOutOfArea(MyggeError):
    """404 for the place: no MOSMIX station near enough (e.g. outside Germany)."""


class MyggeNotSupported(MyggeError):
    """404 for the route itself: the server does not have this endpoint (yet)."""


class MyggeApi:
    """Read-only access to the endpoints the integration needs."""

    def __init__(self, session: aiohttp.ClientSession, base_url: str) -> None:
        self._session = session
        self._base = base_url.rstrip("/")

    async def _get(self, path: str, params: dict[str, Any]) -> Any:
        url = f"{self._base}{path}"
        try:
            async with self._session.get(
                url, params=params, timeout=TIMEOUT, headers={"User-Agent": USER_AGENT}
            ) as resp:
                if resp.status == 429:
                    raise MyggeRateLimited(
                        f"{path}: 429, Retry-After {resp.headers.get('Retry-After')}"
                    )
                if resp.status == 404:
                    body = await _json_or_none(resp)
                    code = body.get("code") if isinstance(body, dict) else None
                    detail = body.get("detail") if isinstance(body, dict) else None
                    # FastAPI answers an unknown route with {"detail": "Not Found"};
                    # a place without forecast has its own text (v14) or code (v15).
                    if code is None and detail == "Not Found":
                        raise MyggeNotSupported(path)
                    raise MyggeOutOfArea(code or detail or path)
                if resp.status >= 400:
                    raise MyggeError(f"{path}: HTTP {resp.status}")
                return await resp.json()
        except (TimeoutError, aiohttp.ClientError, ValueError) as exc:
            raise MyggeError(f"{path}: {exc!r}") from exc

    @staticmethod
    def _point(lat: float, lon: float) -> dict[str, Any]:
        return {"lat": round(lat, 4), "lon": round(lon, 4)}

    async def forecast(self, lat: float, lon: float) -> dict[str, Any]:
        """GET /v1/forecast: now, 48 hours, about 10 days, radar nowcast."""
        return await self._get("/v1/forecast", {**self._point(lat, lon), "hours": 48})

    async def notices(self, lat: float, lon: float) -> dict[str, Any]:
        """GET /v1/notices: "Mygge meldet" hints and official DWD warnings."""
        return await self._get("/v1/notices", self._point(lat, lon))

    async def alltag(self, lat: float, lon: float, wake: str, depart: str) -> dict[str, Any]:
        """GET /v1/alltag (API v15): Streu-Wecker and Scheibe kratzen."""
        return await self._get(
            "/v1/alltag", {**self._point(lat, lon), "wake": wake, "depart": depart}
        )

    async def places(self, query: str, limit: int = 8) -> list[dict[str, Any]]:
        """GET /v1/places: place search (GeoNames, Germany)."""
        data = await self._get("/v1/places", {"q": query, "limit": limit})
        return list(data.get("places", []))


async def _json_or_none(resp: aiohttp.ClientResponse) -> Any:
    try:
        return await resp.json(content_type=None)
    except (aiohttp.ClientError, ValueError):
        return None
