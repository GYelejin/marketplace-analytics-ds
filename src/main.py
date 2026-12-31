import asyncio
from pathlib import Path

from catalog import fetch_catalog
from config import load_config
from pipeline import build_report_items, load_valid_events
from reporting import save_report

ROOT_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT_DIR / "src"
CONFIG_PATH = SRC_DIR / "config.yaml"
EVENTS_PATH = SRC_DIR / "data" / "events.csv"
REPORT_PATH = ROOT_DIR / "report.csv"


async def run() -> None:
    config = load_config(CONFIG_PATH)
    catalog = await fetch_catalog()
    events = load_valid_events(EVENTS_PATH, catalog, config.valid_event_types)
    report_items = build_report_items(events, catalog, config)
    save_report(report_items, REPORT_PATH)


def main() -> None:
    asyncio.run(run())


if __name__ == "__main__":
    main()
