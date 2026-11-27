# Versioning and branches

| Ref | Purpose |
|-----|---------|
| tag `v2.0`, `v3.0` | Frozen release snapshots |
| `release/3.0` | Starts at tag `v3.0`. Only 3.0 fixes go here; tag them `v3.0.1`, `v3.0.2`, ... |
| `dev/3.1` | Where 3.1 work happens, hardware and software |
| `main` | Latest released state. `dev/3.1` merges here when 3.1 ships, and the merge is tagged `v3.1` |
| `v2-archive` | Legacy V2 code |

## Workflow

- A new 3.1 feature: branch from `dev/3.1` (e.g. `feat/3.1-mspm0-seesaw`)
  and merge back into `dev/3.1`.
- A fix 3.0 users need: commit it on `release/3.0`, then cherry-pick or
  merge it into `dev/3.1`.
- Shipping 3.1: merge `dev/3.1` into `main`, tag `v3.1`, create
  `release/3.1` from the tag, and open `dev/3.2`.
