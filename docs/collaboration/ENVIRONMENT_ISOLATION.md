# Environment Isolation

Each developer runs their own PostgreSQL, Compellio Registry, Anvil chain and evidence folder. All use chain ID 31337, but **the chain states are different**.

- A TAR ID created on one machine does not resolve on the other. Never hardcode TAR IDs, contract addresses or profile IDs.
- Git syncs: code, schemas, migrations, OpenAPI, profile templates, compose files, seed scripts, tests and docs.
- Git does **not** sync: `.env`, Docker volumes, database dumps, uploaded files, chain state or private keys.
- To share a reproducible state, run the scripted init (seed, then publish the demo passports) on each machine.
- The demo machine is initialised from a clean state on Sat 12 Dec and **its volumes are not wiped after that**.
