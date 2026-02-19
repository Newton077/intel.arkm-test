"""
Arkham Scanner - Descubrimiento de direcciones sospechosas

Descubre direcciones ligadas a identidades sospechosas (OFAC, hackers, etc.)
desde los feeds de Arkham Intelligence e inserta en Supabase (blacklists).

Endpoints:
  - GET /intelligence/address_tags/updates
  - GET /intelligence/addresses/updates
  - GET /intelligence/address_enriched/{addr}/all
"""

import argparse
import sys

from rich.console import Console

from src.client import ArkhamClient
from src.config import API_KEY, SUPABASE_URL, SUPABASE_KEY
from src.db import SupabaseDB, to_blacklist_rows
from src.exporters import print_summary, to_csv, to_json
from src.scanner import Scanner

console = Console()


def parse_args():
    parser = argparse.ArgumentParser(
        description="Descubre direcciones sospechosas desde Arkham Intelligence"
    )

    # Modos
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--historical",
        metavar="START_DATE",
        help="Recorrer histórico desde START_DATE (YYYY-MM-DD) hasta hoy en ventanas de 7 días",
    )
    mode.add_argument(
        "--tags",
        action="store_true",
        help="Feed de tag updates (ventana única)",
    )
    mode.add_argument(
        "--addresses",
        action="store_true",
        help="Feed de address updates (ventana única)",
    )
    mode.add_argument(
        "--enrich",
        metavar="ADDRESS",
        help="Consultar una dirección específica",
    )

    # Tiempo (para --tags / --addresses)
    parser.add_argument("--since", help="Desde cuándo (RFC3339 o Unix)")
    parser.add_argument("--from-ts", help="Inicio ventana (max 7 días)")
    parser.add_argument("--to-ts", help="Fin ventana")
    parser.add_argument(
        "--end-date",
        help="Para --historical: fecha fin (YYYY-MM-DD). Default: hoy",
    )

    # Filtros
    parser.add_argument("--chain", help="Filtrar por chain")
    parser.add_argument("--category", help="Filtrar por categoría de tag")
    parser.add_argument("--entity-type", help="Filtrar por tipo de entidad")
    parser.add_argument("--tag-id", help="Filtrar por tag ID")
    parser.add_argument(
        "--max-pages", type=int, default=50,
        help="Páginas máximas por ventana (default: 50)",
    )

    # Output
    parser.add_argument("--dry-run", action="store_true", help="No insertar en Supabase")
    parser.add_argument("--no-export", action="store_true", help="No exportar a archivos")

    return parser.parse_args()


def main():
    args = parse_args()

    if not API_KEY:
        console.print("[red]ERROR: Configura ARKHAM_API_KEY en .env[/red]")
        sys.exit(1)

    if not args.dry_run and (not SUPABASE_URL or not SUPABASE_KEY):
        console.print("[red]ERROR: Configura SUPABASE_URL y SUPABASE_KEY en .env[/red]")
        console.print("[dim]Usa --dry-run para descubrir sin Supabase[/dim]")
        sys.exit(1)

    client = ArkhamClient(API_KEY)
    scanner = Scanner(client)

    # ── Ejecutar ──

    if args.historical:
        console.print(
            f"\n[cyan]Histórico desde {args.historical} "
            f"hasta {args.end_date or 'hoy'}...[/cyan]"
        )
        scanner.discover_historical(
            start_date=args.historical,
            end_date=args.end_date,
            chain=args.chain,
            category=args.category,
            entity_type=args.entity_type,
            tag_id=args.tag_id,
            max_pages_per_window=args.max_pages,
        )

    elif args.enrich:
        console.print(f"\n[cyan]Consultando: {args.enrich}[/cyan]")
        scanner.enrich_address(args.enrich)

    elif args.addresses:
        console.print("\n[cyan]Feed de address updates...[/cyan]")
        scanner.discover_from_address_updates(
            since=args.since, from_ts=args.from_ts, to_ts=args.to_ts,
            chain=args.chain, entity_type=args.entity_type,
            tag_id=args.tag_id, max_pages=args.max_pages,
        )

    else:
        # Default: tag updates
        console.print("\n[cyan]Feed de tag updates...[/cyan]")
        scanner.discover_from_tag_updates(
            since=args.since, from_ts=args.from_ts, to_ts=args.to_ts,
            chain=args.chain, category=args.category, max_pages=args.max_pages,
        )

    # ── Resultados ──

    results = scanner.results
    print_summary(results, scanner.stats)

    if not results:
        return

    # ── Supabase ──

    if not args.dry_run:
        console.print("\n[cyan]Insertando en Supabase...[/cyan]")
        db = SupabaseDB()

        existing = db.get_existing_addresses()
        new_results = [r for r in results if r.key not in existing]

        if new_results:
            rows = to_blacklist_rows(new_results, db)
            inserted = db.insert_rows(rows)
            console.print(
                f"[green]{inserted} nuevas insertadas "
                f"({len(results) - len(new_results)} ya existían)[/green]"
            )
        else:
            console.print("[yellow]Todas ya existían en blacklists[/yellow]")

    # ── Exportar ──

    if not args.no_export:
        json_path = to_json(results)
        csv_path = to_csv(results)
        console.print(f"[green]Exportado: {json_path}, {csv_path}[/green]")


if __name__ == "__main__":
    main()
