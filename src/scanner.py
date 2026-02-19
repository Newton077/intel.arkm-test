"""Descubrimiento de direcciones sospechosas desde los feeds de Arkham."""

from datetime import datetime, timedelta, timezone

from src.client import ArkhamClient, ArkhamAPIError
from src.config import (
    SUSPICIOUS_TAG_FILTERS,
    SUSPICIOUS_ENTITY_TYPES,
    TAG_TO_BLACKLIST,
)
from src.models import DiscoveredAddress

BEFORE_EARLIEST = "before the earliest"


class Scanner:

    def __init__(self, client: ArkhamClient):
        self.client = client
        self._results: dict[str, DiscoveredAddress] = {}
        self._processed: int = 0
        self._errors: int = 0

    @property
    def results(self) -> list[DiscoveredAddress]:
        return list(self._results.values())

    @property
    def stats(self) -> dict:
        return {
            "processed": self._processed,
            "discovered": len(self._results),
            "errors": self._errors,
        }

    def _add(self, addr: DiscoveredAddress):
        self._results[addr.key] = addr

    # ── Encontrar fecha más antigua ──

    def find_earliest_date(self, start: datetime, end: datetime) -> datetime:
        """Búsqueda binaria para encontrar la fecha más antigua con datos."""
        print("  Buscando fecha más antigua disponible...")

        low = start
        high = end
        result = end

        while (high - low).days > 1:
            mid = low + (high - low) / 2
            from_str = mid.strftime("%Y-%m-%dT%H:%M:%SZ")
            to_str = (mid + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")

            try:
                self.client.get_tag_updates(from_ts=from_str, to_ts=to_str, limit=1)
                result = mid
                high = mid
            except ArkhamAPIError as e:
                if BEFORE_EARLIEST in str(e):
                    low = mid
                else:
                    result = mid
                    high = mid

        print(f"  Fecha más antigua: {result.strftime('%Y-%m-%d')}")
        return result

    # ── Histórico ──

    def discover_historical(
        self,
        start_date: str,
        end_date: str | None = None,
        chain: str | None = None,
        category: str | None = None,
        entity_type: str | None = None,
        tag_id: str | None = None,
        max_pages_per_window: int = 50,
    ):
        start = _parse_date(start_date)
        end = _parse_date(end_date) if end_date else datetime.now(timezone.utc)

        if start >= end:
            print("  [!] start_date debe ser anterior a end_date")
            return

        actual_start = self.find_earliest_date(start, end)

        total_days = (end - actual_start).days
        total_windows = max((total_days + 6) // 7, 1)
        window_num = 0

        current = actual_start
        while current < end:
            window_end = min(current + timedelta(days=7), end)
            window_num += 1

            from_str = current.strftime("%Y-%m-%dT%H:%M:%SZ")
            to_str = window_end.strftime("%Y-%m-%dT%H:%M:%SZ")

            print(f"\n  [{window_num}/{total_windows}] {from_str[:10]} -> {to_str[:10]}")

            prev_count = len(self._results)

            try:
                self.discover_from_tag_updates(
                    from_ts=from_str, to_ts=to_str,
                    chain=chain, category=category,
                    max_pages=max_pages_per_window,
                )
            except ArkhamAPIError as e:
                if BEFORE_EARLIEST not in str(e):
                    print(f"    [!] tags: {e}")

            try:
                self.discover_from_address_updates(
                    from_ts=from_str, to_ts=to_str,
                    chain=chain, entity_type=entity_type,
                    tag_id=tag_id, max_pages=max_pages_per_window,
                )
            except ArkhamAPIError as e:
                if BEFORE_EARLIEST not in str(e):
                    print(f"    [!] addr: {e}")

            new_in_window = len(self._results) - prev_count
            print(
                f"    +{new_in_window} nuevas | "
                f"Total: {len(self._results)} direcciones"
            )

            current = window_end

    # ── Feed 1: Tag updates ──
    # Respuesta real: { items: [...], pageToken, hasMore }
    # Cada item: { chain, address, tag_id, tag_params, tag_name, category, label, status }

    def discover_from_tag_updates(
        self,
        since: str | None = None,
        from_ts: str | None = None,
        to_ts: str | None = None,
        chain: str | None = None,
        category: str | None = None,
        max_pages: int = 50,
    ):
        page_token = None

        for page in range(1, max_pages + 1):
            resp = self.client.get_tag_updates(
                since=since, from_ts=from_ts, to_ts=to_ts,
                status="new", chain=chain, category=category,
                limit=1000, page_token=page_token,
            )

            items = resp.get("items", [])
            if not items:
                break

            for item in items:
                self._processed += 1
                self._process_tag_item(item)

            has_more = resp.get("hasMore", False)
            page_token = resp.get("pageToken")

            if page > 1 or len(items) >= 1000:
                print(f"    tags p{page}: {len(items)}")

            if not has_more or not page_token:
                break

    def _process_tag_item(self, item: dict):
        """Procesa un item del feed de tag updates.

        Campos: chain, address, tag_id, tag_params, tag_name, category, label, status
        """
        if item.get("status") != "new":
            return

        address = item.get("address", "")
        if not address:
            return

        tag_id = item.get("tag_id", "")
        tag_params = item.get("tag_params", "")
        tag_name = item.get("tag_name", "")
        category = item.get("category", "")
        label = item.get("label", "")
        chain = item.get("chain", "unknown")

        combined = f"{tag_id} {tag_params} {tag_name} {category} {label}".lower()
        blacklist_type = _match_blacklist_type(combined)

        if blacklist_type:
            self._add(DiscoveredAddress(
                address=address,
                chain=chain,
                blacklist_type=blacklist_type,
                event=f"{tag_name}: {tag_params}" if tag_params else tag_name,
                tag_id=tag_id,
                tag_label=label or tag_name,
            ))

    # ── Feed 2: Address updates ──
    # Respuesta real: { items: [...], pageToken, hasMore }
    # Cada item: { chain, address, label, entity_id, entity_name, entity_type,
    #              populated_tags: [{id, label, rank, tagParams, ...}], status }

    def discover_from_address_updates(
        self,
        since: str | None = None,
        from_ts: str | None = None,
        to_ts: str | None = None,
        chain: str | None = None,
        entity_type: str | None = None,
        tag_id: str | None = None,
        max_pages: int = 50,
    ):
        page_token = None

        for page in range(1, max_pages + 1):
            resp = self.client.get_address_updates(
                since=since, from_ts=from_ts, to_ts=to_ts,
                status="new", chain=chain, entity_type=entity_type,
                tag_id=tag_id, limit=1000, page_token=page_token,
            )

            items = resp.get("items", [])
            if not items:
                break

            for item in items:
                self._processed += 1
                self._process_address_item(item)

            has_more = resp.get("hasMore", False)
            page_token = resp.get("pageToken")

            if page > 1 or len(items) >= 1000:
                print(f"    addr p{page}: {len(items)}")

            if not has_more or not page_token:
                break

    def _process_address_item(self, item: dict):
        """Procesa un item del feed de address updates.

        Campos: chain, address, label, entity_id, entity_name, entity_type,
                populated_tags, status
        """
        address = item.get("address", "")
        if not address:
            return

        chain = item.get("chain", "unknown")
        entity_id = item.get("entity_id") or ""
        entity_name = item.get("entity_name") or ""
        entity_type = (item.get("entity_type") or "").lower()
        label = item.get("label") or ""

        # Revisar populated_tags
        populated_tags = item.get("populated_tags") or []
        tag_text = " ".join(
            f"{t.get('id', '')} {t.get('label', '')} {t.get('tagParams', '')}"
            for t in populated_tags if isinstance(t, dict)
        ).lower()

        combined = f"{entity_type} {entity_name} {entity_id} {label} {tag_text}".lower()
        blacklist_type = _match_blacklist_type(combined)

        if not blacklist_type and entity_type in SUSPICIOUS_ENTITY_TYPES:
            blacklist_type = TAG_TO_BLACKLIST.get(entity_type, "sanctioned")

        if blacklist_type:
            event_parts = []
            if entity_name:
                event_parts.append(entity_name)
            if entity_type:
                event_parts.append(f"type:{entity_type}")
            if label:
                event_parts.append(f"label:{label}")

            self._add(DiscoveredAddress(
                address=address,
                chain=chain,
                blacklist_type=blacklist_type,
                event=" | ".join(event_parts) or "address_update",
                entity_id=entity_id or None,
                entity_name=entity_name or None,
                entity_type=entity_type or None,
            ))

    # ── Enriquecer dirección ──

    def enrich_address(self, address: str) -> DiscoveredAddress | None:
        try:
            data = self.client.get_address_enriched_all(address)
        except ArkhamAPIError as e:
            print(f"  [!] {e}")
            self._errors += 1
            return None

        if not data:
            return None

        for chain_name, intel in data.items():
            if not intel or not isinstance(intel, dict):
                continue

            entity = intel.get("arkhamEntity") or intel.get("predictedEntity") or {}
            label = intel.get("arkhamLabel") or {}
            populated_tags = entity.get("populatedTags", []) if entity else []
            enriched_tags = intel.get("tags", [])

            all_tags = populated_tags + (enriched_tags if isinstance(enriched_tags, list) else [])

            tag_text = " ".join(
                f"{t.get('id', '')} {t.get('label', '')}"
                for t in all_tags if isinstance(t, dict)
            ).lower()

            entity_name = entity.get("name", "")
            entity_type = entity.get("type", "")
            label_name = label.get("name", "")

            combined = f"{entity_name} {entity_type} {label_name} {tag_text}".lower()
            blacklist_type = _match_blacklist_type(combined)

            if blacklist_type:
                result = DiscoveredAddress(
                    address=address,
                    chain=chain_name,
                    blacklist_type=blacklist_type,
                    event=f"{entity_name} | {label_name}".strip(" |"),
                    entity_id=entity.get("id"),
                    entity_name=entity_name or None,
                    entity_type=entity_type or None,
                )
                self._add(result)
                return result

        return None


# ── Helpers ──

def _match_blacklist_type(text: str) -> str | None:
    for kw in SUSPICIOUS_TAG_FILTERS:
        if kw in text:
            return TAG_TO_BLACKLIST.get(kw, "sanctioned")
    return None


def _parse_date(date_str: str) -> datetime:
    date_str = date_str.strip()
    for fmt in ("%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%d"):
        try:
            dt = datetime.strptime(date_str, fmt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt
        except ValueError:
            continue
    raise ValueError(f"Formato de fecha no reconocido: {date_str}")
