# Compellio infrastructure

- `upstream/docker-compose.yml`: **unmodified** copy of DCAP.Web @ `341ddd7`, used for the Phase 1 proof. Host ports: Registry 6060, chain 8545, Otterscan 5100.
- `scripts/compellio_proof.py`: the real proof experiments CP-02…CP-17. Results are in [docs/testing/COMPELLIO_SMOKE_TEST.md](../../docs/testing/COMPELLIO_SMOKE_TEST.md).
- Day-to-day development uses the root `compose.dev.yaml`, which pins the same images by digest and binds them to 127.0.0.1. **Run only one of the two stacks at a time**, because they use the same host ports.

```bash
# proof stack (optional)
cd infrastructure/compellio/upstream && docker compose up -d
backend/.venv/Scripts/python infrastructure/compellio/scripts/compellio_proof.py   # from repo root
docker compose stop          # graceful: Anvil writes its state on shutdown. Never `down -v`.
```
