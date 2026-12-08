"""Liveness and readiness. Readiness reports the REAL state of the Registry and chain (no simulated success)."""

from typing import Literal

import httpx
from fastapi import APIRouter, Response
from pydantic import BaseModel

from app.core.config import get_settings
from app.integrations.compellio.blockchain import ChainReader
from app.integrations.compellio.exceptions import ChainUnavailable

router = APIRouter(prefix="/health", tags=["operations"])


class Live(BaseModel):
    status: Literal["ok"] = "ok"


class Dependency(BaseModel):
    name: str
    ok: bool
    detail: str


class Ready(BaseModel):
    status: Literal["ready", "degraded"]
    dependencies: list[Dependency]


@router.get("/live", response_model=Live)
def live() -> Live:
    return Live()


@router.get("/ready", response_model=Ready, responses={503: {"model": Ready}})
def ready(response: Response) -> Ready:
    s = get_settings()
    deps: list[Dependency] = []
    try:
        chain_id = ChainReader(s.blockchain_rpc_url, timeout=3).chain_id()
        deps.append(
            Dependency(
                name="blockchain",
                ok=chain_id == s.blockchain_chain_id,
                detail=f"chain id {chain_id}, expected {s.blockchain_chain_id}",
            )
        )
    except ChainUnavailable:
        deps.append(Dependency(name="blockchain", ok=False, detail="RPC unreachable"))
    try:  # the Registry has no health endpoint; GET of a non-existent TAR must answer 404
        r = httpx.get(f"{s.registry_url.rstrip('/')}/api/v1/TAR/urn:tar:eip155.0:0x{'0' * 40}", timeout=3)
        deps.append(Dependency(name="registry", ok=r.status_code == 404, detail=f"HTTP {r.status_code}"))
    except httpx.TransportError:
        deps.append(Dependency(name="registry", ok=False, detail="unreachable"))
    ok = all(d.ok for d in deps)
    if not ok:
        response.status_code = 503
    return Ready(status="ready" if ok else "degraded", dependencies=deps)
