from __future__ import annotations

import argparse
import logging
import time

from app.config import settings
from app.services.affiliation_telegram import process_affiliation_telegram_once
from app.services.booking_whatsapp_reminders import process_booking_communications_once
from app.services.communications_email_usage import (
    process_monthly_communications_overage_report_once,
)
from app.services.email_campaigns import process_scheduled_campaigns_once
from app.services.email_outbox import process_outbox_once
from app.services.whatsapp_sync import process_queued_outbound_messages_once

logger = logging.getLogger(__name__)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Persistent email outbox worker")
    parser.add_argument(
        "--once",
        action="store_true",
        help="Process one batch and exit.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=settings.EMAIL_OUTBOX_BATCH_SIZE,
        help="Max emails to claim per batch.",
    )
    return parser.parse_args()


def run_email_worker_cycle(limit: int) -> tuple[dict[str, dict], dict[str, float]]:
    """Run the shared worker cycle and measure every phase independently."""
    phases = (
        ("booking_communications", process_booking_communications_once),
        ("scheduled_campaigns", process_scheduled_campaigns_once),
        ("monthly_communications_overage", process_monthly_communications_overage_report_once),
        (
            "whatsapp_outbound",
            lambda: process_queued_outbound_messages_once(
                limit=settings.WHATSAPP_OUTBOUND_BATCH_SIZE
            ),
        ),
        ("email", lambda: process_outbox_once(limit=limit)),
        ("affiliation_telegram", process_affiliation_telegram_once),
    )
    stats: dict[str, dict] = {}
    timings_ms: dict[str, float] = {}
    for name, phase in phases:
        started = time.perf_counter()
        stats[name] = phase()
        timings_ms[name] = round((time.perf_counter() - started) * 1000, 2)
    logger.info("email_worker_phase_timings %s", timings_ms)
    return stats, timings_ms


def main() -> int:
    args = _parse_args()
    logger.info(
        "email_worker_start once=%s batch_size=%s poll_seconds=%s",
        args.once,
        args.limit,
        settings.EMAIL_OUTBOX_POLL_SECONDS,
    )

    if args.once:
        stats, _timings = run_email_worker_cycle(args.limit)
        logger.info("email_worker_cycle %s", stats)
        return 0

    while True:
        stats, _timings = run_email_worker_cycle(args.limit)
        logger.info("email_worker_cycle %s", stats)
        sleep_seconds = max(1, int(settings.EMAIL_OUTBOX_POLL_SECONDS))
        if (
            stats["email"]["claimed"] > 0
            or stats["whatsapp_outbound"]["sent"] > 0
            or stats["affiliation_telegram"]["sent"] > 0
        ):
            sleep_seconds = 1
        time.sleep(sleep_seconds)


if __name__ == "__main__":
    raise SystemExit(main())
