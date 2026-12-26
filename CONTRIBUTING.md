# Contributing

Thanks for your interest in funding-odds-radar.

## Ground rules

- **Public data only.** No API keys, no account endpoints, no order
  placement — ever. PRs adding authenticated access will be declined.
- **Never fabricate data.** If an endpoint fails, return `None`/`null`
  and explain in `notes`.
- **Not financial advice.** Wording in code, docs and output must stay
  descriptive (positioning/geometry), never predictive or promotional.
- **Zero runtime dependencies.** The standard library is enough; keep it
  that way unless there is a very strong reason.

## Development setup

```bash
git clone https://github.com/vfwbkbsob6bti-ai/funding-odds-radar.git
cd funding-odds-radar
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
python -m pytest -q
```

The test suite is fully offline (pure functions + an injected fake
`fetch`), so it must pass without network access.

## Making changes

1. Open an issue first for anything beyond a small fix, so the approach
   can be discussed.
2. Add or update tests for behaviour changes — especially funding-band
   boundaries, which are the heart of this tool.
3. Keep heuristics transparent: any new score component must appear in
   the breakdown and be documented in the README methodology section.
4. Update `CHANGELOG.md` under "Unreleased".

## Reporting bugs

Include the command you ran, the symbol, your Python version, and the
full output (including `notes`). Market data changes constantly, so a
timestamp (UTC) helps reproduce data-related issues.
