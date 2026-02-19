"""Modelos de datos."""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class DiscoveredAddress:
    """Dirección sospechosa descubierta desde los feeds de Arkham."""
    address: str
    chain: str
    blacklist_type: str
    event: str
    entity_id: Optional[str] = None
    entity_name: Optional[str] = None
    entity_type: Optional[str] = None
    tag_id: Optional[str] = None
    tag_label: Optional[str] = None
    timestamp: Optional[int] = None

    @property
    def key(self) -> str:
        return f"{self.address.lower()}:{self.blacklist_type}"


@dataclass
class BlacklistRow:
    """Fila para public.blacklists en Supabase."""
    blacklist: str
    address: str
    chain_id: Optional[int]
    block: int = 0
    event: str = ""
    timestamp: Optional[int] = None

    def to_insert(self) -> dict:
        row = {
            "blacklist": self.blacklist,
            "address": self.address.lower(),
            "block": self.block,
            "event": self.event,
        }
        if self.chain_id is not None:
            row["chain_id"] = self.chain_id
        if self.timestamp is not None:
            row["timestamp"] = self.timestamp
        return row
