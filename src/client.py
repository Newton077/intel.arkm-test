"""Cliente HTTP para Arkham Intelligence API."""

import time
import requests
from src.config import API_BASE


class ArkhamAPIError(Exception):
    pass


class ArkhamClient:

    def __init__(self, api_key: str, rate_limit_delay: float = 0.3):
        self.session = requests.Session()
        self.session.headers.update({"API-Key": api_key})
        self.delay = rate_limit_delay

    def _get(self, path: str, params: dict | None = None) -> dict | list:
        url = f"{API_BASE}{path}"
        time.sleep(self.delay)

        try:
            resp = self.session.get(url, params=params, timeout=30)

            if resp.status_code == 429:
                retry = int(resp.headers.get("Retry-After", 5))
                print(f"  [!] Rate limited, esperando {retry}s...")
                time.sleep(retry)
                return self._get(path, params)

            resp.raise_for_status()
            return resp.json()

        except requests.HTTPError as e:
            raise ArkhamAPIError(
                f"HTTP {e.response.status_code}: {path} -> {e.response.text[:200]}"
            ) from e
        except requests.RequestException as e:
            raise ArkhamAPIError(f"Request error: {path} -> {e}") from e

    def get_address_enriched_all(self, address: str) -> dict:
        """GET /intelligence/address_enriched/{address}/all
        Dirección + identidad + tags en todas las chains.
        """
        return self._get(
            f"/intelligence/address_enriched/{address}/all",
            params={"includeTags": "true", "includeEntityPredictions": "true"},
        )

    def get_tag_updates(
        self,
        since: str | None = None,
        from_ts: str | None = None,
        to_ts: str | None = None,
        status: str = "all",
        chain: str | None = None,
        tag_id: str | None = None,
        category: str | None = None,
        limit: int = 1000,
        page_token: str | None = None,
    ) -> dict:
        """GET /intelligence/address_tags/updates"""
        params = {"status": status, "limit": min(limit, 1000)}
        if since:
            params["since"] = since
        if from_ts:
            params["from"] = from_ts
        if to_ts:
            params["to"] = to_ts
        if chain:
            params["chain"] = chain
        if tag_id:
            params["tagId"] = tag_id
        if category:
            params["category"] = category
        if page_token:
            params["pageToken"] = page_token
        return self._get("/intelligence/address_tags/updates", params)

    def get_address_updates(
        self,
        since: str | None = None,
        from_ts: str | None = None,
        to_ts: str | None = None,
        status: str = "all",
        chain: str | None = None,
        entity_type: str | None = None,
        tag_id: str | None = None,
        limit: int = 1000,
        page_token: str | None = None,
    ) -> dict:
        """GET /intelligence/addresses/updates"""
        params = {"status": status, "limit": min(limit, 1000)}
        if since:
            params["since"] = since
        if from_ts:
            params["from"] = from_ts
        if to_ts:
            params["to"] = to_ts
        if chain:
            params["chain"] = chain
        if entity_type:
            params["entityType"] = entity_type
        if tag_id:
            params["tagId"] = tag_id
        if page_token:
            params["pageToken"] = page_token
        return self._get("/intelligence/addresses/updates", params)
