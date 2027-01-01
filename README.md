# Jarvis: a private AI voice assistant on my own server

Jarvis runs on a Linux server with a graphics card in my home. I talk to it from a phone or a laptop. It can read my calendar and reminders, change files and run code in a sandbox. There is no public port, every device has its own key, and anything that changes something needs my clear order or my yes. Code enforces that, not the AI.

**Live since December 2026.** This is a showcase. The system itself is in a private repository, because that one holds the addresses, security details and notes of a real home. Everything here is a shortened or cleaned copy, and it has its own tests.

[![Checks](https://github.com/PretomSaha12/jarvis-voice-assistant/actions/workflows/checks.yml/badge.svg)](https://github.com/PretomSaha12/jarvis-voice-assistant/actions/workflows/checks.yml)

```mermaid
flowchart LR
  phone["Phone or browser"] -- "private network,<br/>one key per device" --> gateway
  subgraph server["Ubuntu GPU server (Docker Compose)"]
    gateway --> orchestrator
    gateway --> voice["speech in and out"]
    orchestrator --> model["local model (Gemma)"]
    orchestrator --> sandbox["sandbox for code,<br/>no network"]
  end
  subgraph mac["Mac"]
    tools["tools over MCP:<br/>calendar, reminders, files"]
  end
  subgraph second["Second machine"]
    watchdog["watchdog"]
    grafana["Prometheus, Tempo, Grafana"]
  end
  orchestrator -- "one key per connection" --> tools
  server -- "timings, never words" --> grafana
  watchdog -- "are you there?" --> gateway
```

## Where to look

| Topic | File |
|---|---|
| How a risky action is stopped: one function that answers run, ask or refuse | [policy/risk.py](policy/risk.py), [its tests](tests/test_risk.py) |
| Trust between services: a key per connection, no wildcard address, no start with a weak setting | [auth/service_auth.py](auth/service_auth.py) |
| Noticing an outage from a second machine, without false alarms | [watchdog/watchdog.py](watchdog/watchdog.py) |
| Containers that are read-only, without root and without extra rights | [Compose](deploy/compose/docker-compose.yml), [Kubernetes](deploy/k3s/gateway.yaml), [network rules](deploy/k3s/network-policies.yaml) |
| AWS with a cost limit, no stored keys and a CI role that can only read | [Terraform](infra/terraform/) |
| Deployment rules written as tests | [tests/test_deploy.py](tests/test_deploy.py) |
| Why it is built this way, and what each choice costs | [docs/decisions.md](docs/decisions.md) |
| What could go wrong, and what stops it | [docs/security.md](docs/security.md) |

## Measured

| What | Result |
|---|---|
| Time to the first spoken word of a long answer, before and after streaming (medians of 12 question pairs) | 12.2 s → 2.5 s |
| Restart during an update | 17 s, with one command to go back |
| Automated tests in the private repository, on GitHub Actions | 5,488 run, 42 of them skipped, none failed (2026-12-31) |
| Sandbox escape tests on the real server | 17 of 17 passed |

A short answer gains less from streaming, and an answer of one sentence gains nothing.

## Three faults, and what changed

1. **A spoken "no" left the question open.** A later "yes" could have approved it. A review found this before it did harm. Now a no, a goodbye and a lost connection all close the question. *Lesson: test the refusal as hard as the approval.*
2. **"Complete my reminders" asked again and again, then forgot.** The model was copying the assistant's own question instead of calling the tool. Now code asks one question that names all of them. *Lesson: do not let a model run the approval.*
3. **A test run that was stopped halfway was reported as passed.** The sandbox now says how a run ended, and only a finished run can pass. *Lesson: "no failures" and "success" are different facts.*

## How it was built

I set the goals, make the design decisions, and approve each release and each step on the server. AI coding agents (Claude Code and Codex) wrote most of the code. What keeps that safe is the process around it: one branch per step, tests in CI, a review by a fresh agent that did not write the code, new features off by default, and one command to go back.

## Not finished

- Terraform and the Kubernetes manifests are written and checked, **not deployed**. Jarvis runs on Docker Compose.
- No smart-home device is connected yet.
- The model sometimes says it did something that it did not. A check catches part of these claims and still misses close to half in tests on new conversations. The approval step is the guarantee, not this check.

## Run the tests

```sh
pip install -r requirements-test.txt
python -m unittest discover -s tests -t . -v
```
