# Architecture

> Status: design agreed, implementation starting. Parts marked *(planned)* don't exist yet. The reasons behind each choice are in [decisions.md](decisions.md).

## What the system does

On every pull request, it runs a suite of tasks against an LLM agent several times. It compares the results with a stored baseline from `main` and blocks the merge when quality drops by a statistically significant amount. It also reports cost and latency for each task.

## Two contexts

```mermaid
flowchart TB
    subgraph CI["GitHub Actions · CPU · small model via Ollama"]
        PR["Pull request"] --> GATE["eval-gate.yml<br/>run suite on PR"]
        MAIN["merge to main / nightly"] --> BASE["baseline.yml<br/>run suite on main"]
        BASE -->|commit JSON| BR[("baselines branch")]
        BR -->|latest baseline| GATE
        GATE --> DEC{"significant<br/>regression?"}
        DEC -->|no| OK["✅ PR can merge"]
        DEC -->|yes| KO["❌ PR blocked"]
        GATE --> COMMENT["report as PR comment"]
    end
    subgraph LOCAL["Local machine · GPU · by hand"]
        EXP["experiments:<br/>compare models,<br/>quantization"] --> RES["docs/results/"]
    end
```

- **CI (the gate).** Free GitHub-hosted CPU runners and one small, fixed model. The goal is to tell whether *our code* got worse, not to measure how good the model is.
- **Local (experiments).** The same CLI, run by hand on a GPU, to compare bigger local models and hosted APIs. It is never wired to CI, so nothing from a pull request can run on a personal machine.

## Components *(planned)*

| Component | Responsibility |
|---|---|
| Suite | Tasks in YAML, each with a scorer |
| Agent under test | Python agent with tools, behind a small interface |
| Model adapters | Ollama / OpenAI-compatible endpoints, configured in YAML |
| Runner | Runs tasks × repeats and records output, tokens, latency and cost |
| Scorers | Deterministic checks first, a calibrated LLM judge for open-ended tasks |
| Statistics | Confidence intervals and the regression test |
| Gate | Pass/block decision against the baseline |
| Report | Markdown for the PR comment and the job summary |
| CLI (`lrg`) | Entry point for CI and for local experiments |

## Repository layout

```
llm-regression-gate/
├── src/llm_regression_gate/   # the harness
├── src/demo_agent/            # the agent under test   (planned)
├── suites/                    # tasks in YAML           (planned)
├── configs/                   # gate thresholds, models (planned)
├── tests/
├── docs/                      # ARCHITECTURE, decisions, results
├── .github/workflows/         # ci.yml now; eval-gate.yml and baseline.yml planned
└── pyproject.toml, uv.lock
```

The harness and the agent under test are separate packages on purpose. The harness must work with any agent, and the demo agent is just its first user.

## Workflows

| Workflow | Trigger | Permissions | Status |
|---|---|---|---|
| `ci.yml` | push to `main`, every PR | read | ✅ |
| `eval-gate.yml` | every PR | read + PR comment | planned |
| `baseline.yml` | merge to `main`, nightly | write (only to `baselines`) | planned |
