## Setup

```bash
pip install -e .
cp .env.example .env
# Editar .env con tus credenciales
```

## Uso

```bash
# Histórico desde una fecha (ventanas de 7 días, ambos feeds)
python main.py --historical 2025-01-01

# default
python main.py --since 2025-01-01T00:00:00Z

# Address updates
python main.py --addresses --since 2025-01-01T00:00:00Z

# Enriquecer una dirección
python main.py --enrich 0x1234...

# Solo descubrir, sin insertar en Supabase
python main.py --dry-run --since 2025-01-01T00:00:00Z
```

Flags opcionales: `--chain`, `--category`, `--entity-type`, `--max-pages`, `--no-export`.

## Config

Editar `src/config.py` para ajustar filtros, keywords sospechosos y mapeo de chains.
