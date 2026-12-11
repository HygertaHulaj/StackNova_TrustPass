"""The ONLY Registry writer (ADR-006). Run exactly one: `python -m app.workers.publication`.

A PostgreSQL session advisory lock guarantees a second worker refuses to start, so Registry writes are
never parallel (KI-06). Jobs left PROCESSING by a crash become UNKNOWN; nothing is retried automatically.
"""

import logging
import signal
import sys
import time
from types import FrameType

from sqlalchemy import text

from app.core.config import get_settings
from app.database.session import get_engine, get_sessionmaker
from app.integrations.compellio.blockchain import ChainReader
from app.integrations.compellio.registry import RegistryClient
from app.modules.passports.publication import mark_interrupted, process_next

LOCK_KEY = 7_340_021  # arbitrary constant shared by all TrustPass workers
log = logging.getLogger("trustpass.worker")
_stop = False


def _handle(signum: int, _frame: FrameType | None) -> None:
    global _stop
    _stop = True
    log.info("signal %s: stopping after the current job", signum)


def main(poll_seconds: float = 1.0) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    s = get_settings()
    lock_conn = get_engine().connect()
    if not lock_conn.execute(text("SELECT pg_try_advisory_lock(:k)"), {"k": LOCK_KEY}).scalar():
        log.error("another publication worker holds the lock; refusing to start (Registry writes must be serial)")
        return 1
    lock_conn.commit()
    signal.signal(signal.SIGINT, _handle)
    signal.signal(signal.SIGTERM, _handle)
    sessions = get_sessionmaker()
    with sessions() as db:
        if n := mark_interrupted(db):
            log.warning("%d interrupted job(s) marked UNKNOWN; reconcile them in the app", n)
    registry = RegistryClient(s.registry_url, timeout=s.registry_timeout_seconds)
    chain = ChainReader(s.blockchain_rpc_url, timeout=s.blockchain_timeout_seconds)
    log.info("worker ready (registry=%s chain_id=%s)", s.registry_url, s.blockchain_chain_id)
    try:
        while not _stop:
            try:
                job = process_next(sessions, registry, chain, s.blockchain_chain_id)
            except Exception:  # DB hiccup: log and keep the loop alive; job state stays consistent
                log.exception("worker loop error")
                job = None
            if job is None:
                time.sleep(poll_seconds)
            else:
                log.info("job %s -> %s %s", job.id, job.status, job.error_code or "")
    finally:
        registry.close()
        lock_conn.close()  # releases the advisory lock
    return 0


if __name__ == "__main__":
    sys.exit(main())
