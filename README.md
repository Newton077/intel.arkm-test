# Arkham Scanner

Descubre direcciones blockchain sospechosas desde los feeds de [Arkham Intelligence](https://intel.arkm.com) y las inserta en Supabase (`public.blacklists`).

## Setup

```bash
pip install -e .
cp .env.example .env
# Editar .env con tus credenciales
```

## Uso

```bash
# Descubrir desde feed de tag updates (default)
python main.py --since 2025-01-01T00:00:00Z

# Descubrir desde feed de address updates
python main.py --addresses --since 2025-01-01T00:00:00Z

# Ambos feeds
python main.py --both --since 2025-01-01T00:00:00Z

# Ventana de tiempo específica (max 7 días)
python main.py --from-ts 2025-02-01T00:00:00Z --to-ts 2025-02-07T00:00:00Z

# Filtrar por chain
python main.py --chain ethereum --since 2025-01-01T00:00:00Z

# Enriquecer una dirección específica
python main.py --enrich 0x1234...

# Solo descubrir, sin insertar en Supabase
python main.py --dry-run --since 2025-01-01T00:00:00Z

# Más páginas de resultados
python main.py --max-pages 50 --since 2025-01-01T00:00:00Z
```

## Fuentes de datos

| Endpoint | Qué descubre |
|----------|-------------|
| `address_tags/updates` | Direcciones que reciben tags sospechosos (OFAC, hacker, etc) |
| `addresses/updates` | Direcciones con entidades/labels sospechosos |
| `address_enriched/{addr}/all` | Enriquecimiento multi-chain de una dirección |

## Configuración

Editar `src/config.py` para ajustar:
- `CHAIN_MAP` - IDs de tu tabla `chains`
- `SUSPICIOUS_TAG_FILTERS` - Keywords para filtrar tags
- `TAG_TO_BLACKLIST` - Mapeo keyword -> enum blacklist
