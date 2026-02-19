"""Exportadores de resultados."""

import csv
import json
from pathlib import Path

from src.models import DiscoveredAddress

OUTPUT_DIR = Path("output")


def _ensure_dir():
    OUTPUT_DIR.mkdir(exist_ok=True)


def to_json(results: list[DiscoveredAddress], filename: str = "discovered.json") -> Path:
    _ensure_dir()
    path = OUTPUT_DIR / filename
    data = [
        {
            "address": r.address,
            "chain": r.chain,
            "blacklist_type": r.blacklist_type,
            "event": r.event,
            "entity_id": r.entity_id,
            "entity_name": r.entity_name,
            "entity_type": r.entity_type,
            "tag_id": r.tag_id,
            "tag_label": r.tag_label,
        }
        for r in results
    ]
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False))
    return path


def to_csv(results: list[DiscoveredAddress], filename: str = "discovered.csv") -> Path:
    _ensure_dir()
    path = OUTPUT_DIR / filename
    if not results:
        return path

    fields = [
        "address", "chain", "blacklist_type", "event",
        "entity_id", "entity_name", "entity_type", "tag_id", "tag_label",
    ]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for r in results:
            writer.writerow({
                "address": r.address,
                "chain": r.chain,
                "blacklist_type": r.blacklist_type,
                "event": r.event,
                "entity_id": r.entity_id,
                "entity_name": r.entity_name,
                "entity_type": r.entity_type,
                "tag_id": r.tag_id,
                "tag_label": r.tag_label,
            })
    return path


def print_summary(results: list[DiscoveredAddress], stats: dict):
    from rich.console import Console
    from rich.table import Table

    console = Console()

    console.print(
        f"\n  Procesados: {stats['processed']}  "
        f"Descubiertas: [red]{stats['discovered']}[/red]  "
        f"Errores: {stats['errors']}"
    )

    if not results:
        console.print("[yellow]No se descubrieron direcciones sospechosas.[/yellow]")
        return

    by_type: dict[str, int] = {}
    for r in results:
        by_type[r.blacklist_type] = by_type.get(r.blacklist_type, 0) + 1

    t1 = Table(title="Por tipo de blacklist")
    t1.add_column("Tipo", style="red")
    t1.add_column("Cantidad", justify="right", style="cyan")
    for bl, count in sorted(by_type.items(), key=lambda x: -x[1]):
        t1.add_row(bl, str(count))
    console.print(t1)

    t2 = Table(title=f"Direcciones descubiertas ({len(results)})")
    t2.add_column("Dirección", style="dim")
    t2.add_column("Chain")
    t2.add_column("Blacklist", style="red")
    t2.add_column("Evento", style="yellow")

    for r in results[:50]:
        t2.add_row(
            f"{r.address[:8]}...{r.address[-6:]}" if len(r.address) > 14 else r.address,
            r.chain,
            r.blacklist_type,
            r.event[:60],
        )

    if len(results) > 50:
        t2.add_row("...", f"+{len(results) - 50}", "", "")

    console.print(t2)
