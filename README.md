# Jana Utilities

Shared utility scripts and collateral for the Jana platform.

## Structure

- `linear/` — Linear GraphQL API scripts ([`linear/README.md`](linear/README.md))
- `Sales/` — Sales documents and templates
- `scripts/` — Document tooling and batch utilities

## Linear (quick start)

```bash
export LINEAR_API_KEY="lin_api_..."   # required; do not commit keys
python linear/update_linear_issues.py
```

Read operations run by default. Write operations are commented out in `main()` — uncomment to use.

## Requirements

- Python 3.9+ for `linear/` (stdlib only; see `linear/requirements.txt`)
