# Architecture Decision Records

Each record states the context, the decision, the alternatives that were considered, and the consequences we accept. Records are never edited after they are accepted. A changed decision gets a new record that supersedes the old one.

| # | Decision | Status |
|---|---|---|
| [ADR-001](#adr-001-the-agent-under-test-is-python-code) | The agent under test is Python code | Accepted |
| [ADR-002](#adr-002-compare-pull-requests-against-a-stored-baseline) | Compare pull requests against a stored baseline | Accepted |
| [ADR-003](#adr-003-store-baselines-in-an-orphan-baselines-branch) | Store baselines in an orphan `baselines` branch | Accepted |
| [ADR-004](#adr-004-ci-runs-a-small-local-model-on-github-hosted-cpu-runners) | CI runs a small local model on GitHub-hosted CPU runners | Accepted |
| [ADR-005](#adr-005-tooling-python-312-uv-ruff-mypy-pytest) | Tooling: Python 3.12, uv, ruff, mypy, pytest | Accepted |
| [ADR-006](#adr-006-three-github-actions-workflows) | Three GitHub Actions workflows | Accepted |
| [ADR-007](#adr-007-public-repository-with-generic-content-only) | Public repository with generic content only | Accepted |

---

## ADR-001: The agent under test is Python code

**Context.** The harness needs a "system under test" that pull requests change. It can be a declarative config (model, system prompt, parameters) or real code (an agent loop with tools and several steps).

**Decision.** The agent under test is Python code with tools. We build it in layers: first one tool and a simple loop, then more tools and steps. The harness talks to the agent through a small interface, so the harness does not depend on how the agent is built.

**Alternatives.**
- *Config-only agent.* Easier to compare base and head, because the old version is just an old YAML file. But it is not credible: the agents teams actually need to evaluate call tools and take several steps.

**Consequences.**
- Tool-using agents have more run-to-run variance than single calls, so we need repeated runs and statistics (see the open decisions).
- We cannot rebuild the "old" agent from a YAML file. That is one of the reasons for ADR-002.

## ADR-002: Compare pull requests against a stored baseline

**Context.** To decide whether a PR made things worse, the gate needs reference results for `main`.

**Decision.** Every merge to `main` and a nightly schedule produce a baseline: the results of the suite on `main`. A PR runs only its own version and is compared with the latest baseline.

**Alternatives.**
- *Run base and head in the same PR job.* Both sides would see the same provider state and the same machine. But the job costs twice as much, and with an agent written as code we would need to check out and install the base version in every PR.

**Consequences.**
- Things can change between the baseline run and the PR run: model weights, the Ollama version, the runner hardware. Each baseline records its conditions (commit SHA, suite hash, model, server version), and the gate refuses to compare runs whose conditions don't match.
- The nightly refresh limits how old a baseline can get.
- On `pull_request` events, `actions/checkout` checks out the *merge commit* (the PR applied to the latest `main`). Comparing it with the latest `main` baseline isolates the effect of the PR, even if `main` has moved on.
- The baseline is a single sample of a noisy process. The statistical test has to account for noise on both sides.

## ADR-003: Store baselines in an orphan `baselines` branch

**Context.** Baselines must outlive the job that produced them and be easy to find.

**Decision.** Baselines are JSON files committed to an orphan branch named `baselines`, which shares no history with `main`. Only the baseline workflow can write to it (`contents: write`), and its runs are serialized with a `concurrency` group.

**Alternatives.**
- *GitHub Actions artifacts.* Simpler, but they expire after 90 days and you cannot browse them in the repository.
- *Files committed to `main`.* Bot commits would clutter the code history and show up in PR diffs.

**Consequences.**
- The full history of quality over time is versioned and visible to anyone browsing the repo.
- Workflows that run on PRs are read-only, so a PR cannot change the baseline it is judged against.
- Results must stay small (KBs) to keep the branch light.

## ADR-004: CI runs a small local model on GitHub-hosted CPU runners

**Context.** The PR gate needs an LLM on every PR. The options were a paid API model, a small model on the free CPU runners, or the author's GPU attached as a self-hosted runner.

**Decision.** The gate runs a small model (around 1.5B–3B parameters, quantized) with Ollama on GitHub-hosted `ubuntu-latest` runners. Model weights are cached between runs. There is no self-hosted runner. The local GPU is used only by hand, outside CI, for model-comparison experiments. Hosted API models can be added later as one more model config.

**Why a small model is enough.** In CI the model is a probe, not the product. The gate must detect whether *our code* got worse while the model stays fixed. What it needs is a model that is the same on every run, free, and available on every PR.

**Alternatives.**
- *Self-hosted GPU runner.* Rejected for security: on a public repository, a pull request from a fork can change a workflow and run arbitrary code on the runner, which here would be the author's personal machine. GitHub advises against self-hosted runners on public repositories.
- *Hosted API model.* Roughly $0.20–0.75 per PR at current small-model price tiers, plus secret management. Kept as an option for later.

**Consequences.**
- Small models use tools unreliably, so their variance is high and the gate has less statistical power. We pick the largest model that fits the CPU time budget.
- With temperature 0 and a fixed seed, outputs are nearly deterministic and repeats would show no variance. The gate uses a moderate temperature so that variance is measured realistically.
- Absolute quality numbers from CI say nothing about strong models. They live in the experiment results instead.
- Latency measured on shared runners is noisy, so latency budgets must be loose.

## ADR-005: Tooling: Python 3.12, uv, ruff, mypy, pytest

**Decision.**
- **Python 3.12**: widely supported by ML and LLM libraries.
- **uv**: environments, dependencies and Python versions, with a committed `uv.lock`. CI installs with `--locked`, which fails if the lockfile is out of date. A regression gate needs reproducible dependencies: a quality drop must come from our change, not from a library that was silently upgraded.
- **ruff**: linter and formatter in one fast tool.
- **mypy**: static type checking. We start in a moderate mode and make it stricter over time.
- **pytest**: tests.

**Alternatives.** pip + venv (slower, and no lockfile without extra tools); poetry (slower, more ceremony); pyright (good, but mypy is the more common reference).

## ADR-006: Three GitHub Actions workflows

| Workflow | Trigger | Job |
|---|---|---|
| `ci.yml` | every push and PR | lint, type check, unit tests. Fast, no LLM. |
| `eval-gate.yml` | every PR | run the suite on the PR, compare it with the baseline, block the PR on a regression, post the report as a PR comment |
| `baseline.yml` | merge to `main`, nightly | run the suite on `main` and commit the result to `baselines` |

**Why separate.** Each workflow has its own job, trigger and permissions. Only `baseline.yml` can write. `ci.yml` gives feedback in about a minute, while the eval takes minutes.

## ADR-007: Public repository with generic content only

**Decision.** The repository is public from day one and named `llm-regression-gate`. The Python package is `llm_regression_gate` and the CLI is `lrg`. All tasks and data are synthetic and generic: no company data, customer names, proprietary IP or proprietary hardware references.

**Why.** A commit history built in small steps shows the engineering process, which is part of the portfolio. The name says what the project does without anyone having to open it.

---

## Open decisions

To be settled as the project grows, each in its own ADR:

- The statistical unit (task or trial), the regression test, and the rule that blocks a PR.
- The number of repeats per task, given the CPU time budget.
- The exact CI model and temperature.
- Deterministic scorers vs the LLM judge, and the protocol for calibrating the judge against human labels.
- The schema of the baseline files.
