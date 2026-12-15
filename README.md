# llm-regression-gate

**Eval-as-CI for LLM agents:** run an evaluation suite on every pull request and block the merge when the agent gets *significantly* worse, with cost and latency reported for each task.

> 🚧 Work in progress, built in public, step by step. Every design choice and its reasons are in [docs/decisions.md](docs/decisions.md).

- Architecture: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- Decisions (ADRs): [docs/decisions.md](docs/decisions.md)

## Development

Requires [uv](https://docs.astral.sh/uv/).

```bash
uv sync                    # create .venv from uv.lock
uv run pytest              # tests
uv run ruff check .        # lint
uv run ruff format .       # format
uv run mypy                # type check
uv run lrg --version
```

## License

MIT
