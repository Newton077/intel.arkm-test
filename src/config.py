"""Configuración del proyecto."""

import os
from dotenv import load_dotenv

load_dotenv()

# Arkham API
API_BASE = "https://api.arkhamintelligence.com"
API_KEY = os.getenv("ARKHAM_API_KEY", "")

# Supabase
SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")

# Mapeo chain name -> chain_id en tu tabla chains
# Ajustar según tus IDs reales
CHAIN_MAP: dict[str, int] = {
    "ethereum": 1,
    "bsc": 56,
    "polygon": 137,
    "arbitrum": 42161,
    "optimism": 10,
    "avalanche": 43114,
    "base": 8453,
}

# ── Filtros de tags sospechosos ──
# Si el tagId, tagParams, label o category contiene alguno de estos -> sospechoso
SUSPICIOUS_TAG_FILTERS = [
    "ofac", "sanctioned", "hacker", "exploit", "theft",
    "scam", "phishing", "mixer", "ransomware", "lazarus",
    "north-korea", "drainer", "tornado", "fraud", "stolen",
    "bridge-hack", "rug-pull", "malicious", "blacklisted",
]

# Mapeo keyword -> valor del enum public.blacklist
TAG_TO_BLACKLIST: dict[str, str] = {
    "ofac": "ofac",
    "sanctioned": "ofac",
    "hacker": "hacker",
    "lazarus": "hacker",
    "north-korea": "hacker",
    "exploit": "exploit",
    "bridge-hack": "exploit",
    "theft": "hacker",
    "stolen": "hacker",
    "scam": "scam",
    "rug-pull": "scam",
    "phishing": "phishing",
    "drainer": "drainer",
    "mixer": "mixer",
    "tornado": "mixer",
    "ransomware": "ransomware",
    "fraud": "fraud",
    "malicious": "hacker",
    "blacklisted": "sanctioned",
}

# Entidades sospechosas para filtrar en address updates
SUSPICIOUS_ENTITY_TYPES = [
    "hacker", "exploit", "scam", "mixer", "sanctioned",
    "phishing", "drainer", "ransomware",
]
