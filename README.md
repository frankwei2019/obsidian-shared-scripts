# obsidian-shared-scripts

Two Obsidian vaults (`Obsidian-idiom` + `Obsidian-code`) share these scripts via git submodule.

## Usage

Each vault links to this repo as `99-System/`:

```bash
git submodule add git@github.com:frankwei2019/obsidian-shared-scripts.git 99-System
```

## Scripts

- `ingest.py` — Raw file → Inbox skeleton
- `lint.py` — vault health check (orphans / missing related / stale)
- `card_splitter.py` — Inbox text → atomic cards (Phase 3)
- `verifier.py` — claim → multi-source verification (Phase 3)
- `topic_clusterer.py` — cards → topic notes (Phase 4)

## Environment

All scripts read `OBSIDIAN_ROOT` env var to find the vault root. Falls back to current working directory.

## Updating

```bash
# In either vault:
git submodule update --remote 99-System
```
