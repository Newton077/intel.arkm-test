"""Capa de persistencia con Supabase."""

from supabase import create_client, Client

from src.config import SUPABASE_URL, SUPABASE_KEY, CHAIN_MAP
from src.models import BlacklistRow, DiscoveredAddress


class SupabaseDB:
    """Operaciones contra la tabla public.blacklists."""

    BATCH_SIZE = 500

    def __init__(self, url: str = "", key: str = ""):
        self.client: Client = create_client(url or SUPABASE_URL, key or SUPABASE_KEY)
        self._chain_cache: dict[str, int] = {}

    def get_chain_id(self, chain_name: str) -> int | None:
        if chain_name in self._chain_cache:
            return self._chain_cache[chain_name]

        try:
            resp = (
                self.client.table("chains")
                .select("id")
                .ilike("name", chain_name)
                .limit(1)
                .execute()
            )
            if resp.data:
                self._chain_cache[chain_name] = resp.data[0]["id"]
                return self._chain_cache[chain_name]
        except Exception:
            pass

        return CHAIN_MAP.get(chain_name)

    def get_existing_addresses(self) -> set[str]:
        """Obtiene direcciones ya en blacklists para evitar duplicados."""
        existing = set()
        try:
            offset = 0
            while True:
                resp = (
                    self.client.table("blacklists")
                    .select("address,blacklist")
                    .range(offset, offset + 999)
                    .execute()
                )
                if not resp.data:
                    break
                for row in resp.data:
                    existing.add(f"{row['address'].lower()}:{row['blacklist']}")
                if len(resp.data) < 1000:
                    break
                offset += 1000
        except Exception as e:
            print(f"  [!] Error leyendo existentes: {e}")
        return existing

    def insert_rows(self, rows: list[BlacklistRow]) -> int:
        if not rows:
            return 0

        inserted = 0
        for i in range(0, len(rows), self.BATCH_SIZE):
            batch = [r.to_insert() for r in rows[i : i + self.BATCH_SIZE]]
            try:
                resp = self.client.table("blacklists").insert(batch).execute()
                inserted += len(resp.data) if resp.data else 0
            except Exception as e:
                print(f"  [!] Error insertando batch: {e}")

        return inserted


def to_blacklist_rows(
    addresses: list[DiscoveredAddress], db: SupabaseDB
) -> list[BlacklistRow]:
    """Convierte DiscoveredAddress a BlacklistRow."""
    return [
        BlacklistRow(
            blacklist=a.blacklist_type,
            address=a.address,
            chain_id=db.get_chain_id(a.chain),
            block=0,
            event=a.event,
            timestamp=a.timestamp,
        )
        for a in addresses
    ]
