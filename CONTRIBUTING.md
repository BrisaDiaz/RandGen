# Contributing

1. Use Python 3.12 and install the development dependencies with
   `python -m pip install -e ".[dev]"`.
2. Run `make check` before opening a pull request.
3. Install the hooks with
   `pre-commit install --hook-type pre-commit --hook-type commit-msg`.
4. Use Conventional Commit subjects, for example
   `fix(exports): handle expired sample`.
5. Add tests for behavior changes. Do not include secrets, `.env` files, or
   virtual-environment files.
