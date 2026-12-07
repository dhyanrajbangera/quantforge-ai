# Contributing

QUANTFORGE AI is an open research framework. Contributions should preserve reproducibility,
chronological evaluation and simulation-only operation.

## Development

1. Use Python 3.11 or newer and create a virtual environment.
2. Install development dependencies with `python -m pip install -e .[dev]`.
3. Make a focused change with type hints and docstrings for public interfaces.
4. Run `python -m pytest` before submitting.
5. Update documentation and `CHANGELOG.md` when behavior changes.

Do not add broker connectivity, credentials, or claims of reliable future price prediction.
Include deterministic examples and tests where practical. Keep datasets out of version control
unless they are small, synthetic, and licensed for redistribution.
