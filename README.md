---
title: AR Glasses Support Triage
emoji: 🕶️
colorFrom: blue
colorTo: indigo
sdk: docker
app_port: 8000
pinned: false
license: mit
tags: [openenv, llm-agents, tool-use, support-triage]
---
# AR Glasses Support Triage

**Team Crytorch**

AR Glasses Support Triage is an environment for evaluating how well an agent can handle a realistic customer support workflow. The agent receives a support ticket, chooses which device checks to run, decides what the actual problem is, and commits to the next action. The environment scores both the final answer and the quality of the path taken to reach it.

This project is built around a job people actually do. A first line support agent rarely gets a clean description of the real issue. People describe symptoms, guess at causes, and sometimes ask for the wrong outcome. The environment is designed around that tension.

## What The Agent Is Doing

In plain language, the agent is acting like a support worker for AR glasses.

1. It reads a customer message.
2. It asks for more information only when needed.
3. It runs simulated device checks such as power, thermal, display, process, and bluetooth logs.
4. It chooses a diagnosis from a fixed set of issue types.
5. It chooses a next action from a fixed set of fixes.

Some of those fix names start with `rma_`. In normal language that means asking for a hardware replacement.

### Interactive Dashboard

The environment ships with a web dashboard at `/ui` that lets you step through episodes manually, inspect per-step rewards, and review the terminal rubric.

![Dashboard](assets/ui_dashboard.png)

## Why We Chose This Problem

We wanted a task that felt real from the first minute.

1. Customer support triage is a real workflow with clear stakes.
2. AR hardware adds ambiguity because symptoms can come from software, heat, battery health, or physical damage.
3. The task naturally supports tool use.
4. The task naturally supports partial progress rewards.
5. The task naturally punishes overconfident wrong actions such as requesting a replacement when the evidence points to a software issue.

## How The Environment Works

### Action Space

Each step is one JSON action.

```json
{"tool": "<tool_name>", "args": {...}}
```

| Tool               | What it means in plain language               | Example                                                                                        |
| ------------------ | --------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| `run_diagnostic` | Check one source of device telemetry          | `{"tool":"run_diagnostic","args":{"probe":"power_log"}}`                                     |
| `ask_user`       | Ask the customer a clarifying question        | `{"tool":"ask_user","args":{"question":"Did the device get hot before the issue started?"}}` |
| `classify`       | Commit to what type of problem this is        | `{"tool":"classify","args":{"label":"thermal_throttling"}}`                                  |
| `apply_fix`      | Commit to the next action to resolve the case | `{"tool":"apply_fix","args":{"fix":"firmware_update"}}`                                      |
| `escalate`       | Hand the case to a human                      | `{"tool":"escalate","args":{}}`                                                              |

Available diagnostics are `power_log`, `thermal_log`, `display_log`, `process_log`, `bluetooth_log`, `session_log`, and `privacy_log`.

### Observation Space

The agent sees a structured observation after reset and after every step.

```python
class TriageObservation(BaseModel):
    ticket: Ticket
    tool_log: list[dict[str, Any]]
    diagnostics_available: list[str]
    steps_remaining: int
    classification_committed: str | None
    fix_committed: str | None
```

In human terms, the observation contains the customer ticket, the full history of what the agent has already done, the checks it is allowed to run, and how many steps remain.

### Reward Design

The reward is intentionally dense so the agent gets feedback before the episode ends.

| Signal                        | Reward                                         |
| ----------------------------- | ---------------------------------------------- |
| Every step costs a little     | `-0.02` increasing as the episode progresses |
| First useful diagnostic       | `+0.10`                                      |
| First less useful diagnostic  | `+0.02`                                      |
| Repeating the same diagnostic | `-0.05`                                      |
| Malformed action              | `-0.10`                                      |
| Correct classification        | `+0.05` once                                 |
| Wrong replacement request     | `-0.30`                                      |

The step penalty grows quadratically over the episode so that wasting steps late costs more than exploring early. At step 1 the penalty is roughly `-0.021` and at step 12 it reaches `-0.04`.

At the end of the episode the grader adds a normalized terminal score clamped to the range `[0.01, 0.99]`.

| Terminal rubric         | Weight   | Notes                                                           |
| ----------------------- | -------- | --------------------------------------------------------------- |
| Correct diagnosis       | `0.50` | Partial credit for causally adjacent misclassifications         |
| Correct next action     | `0.30` | Only awarded when the diagnosis is also correct                 |
| Efficient path          | `0.10` | Scales with how early the agent committed, not just probe count |
| Used the right evidence | `0.10` | Proportional to the fraction of relevant probes checked         |

### Episode Boundaries

An episode ends when the agent applies a fix, escalates, or uses all 12 steps.

## Task Suite

The live environment includes 17 deterministic tasks.

### Core Benchmark Tasks

These are the three tasks used by default in `inference.py`. They provide the required easy, medium, and hard baseline path.

| Task ID                      | Difficulty | What makes it useful                                                                                 |
| ---------------------------- | ---------- | ---------------------------------------------------------------------------------------------------- |
| `easy_charging_fault`      | Easy       | One clear hardware fault in the power log                                                            |
| `medium_flicker_diagnosis` | Medium     | Display flicker that only makes sense once thermal and display evidence are combined                 |
| `hard_misleading_battery`  | Hard       | The customer insists the battery is defective even though telemetry points to a rogue background app |

### Extended Evaluation Tasks

These tasks broaden the environment so it feels like a small benchmark instead of three isolated demos.

| Task ID                                     | Difficulty | Summary                                                                                |
| ------------------------------------------- | ---------- | -------------------------------------------------------------------------------------- |
| `easy_bluetooth_failure`                  | Easy       | Straightforward pairing failure                                                        |
| `easy_false_alarm`                        | Easy       | New device battery concern that is actually normal setup behavior                      |
| `medium_firmware_regression`              | Medium     | Black screen freezes after a firmware update                                           |
| `medium_display_degradation`              | Medium     | Growing dead pixel cluster that really does need hardware replacement                  |
| `hard_sideload_thermal`                   | Hard       | Severe heat and flicker caused by a sideloaded app                                     |
| `hard_multi_symptom_redherring`           | Hard       | Many outward failures caused by one overloaded app                                     |
| `hard_real_hardware_noise`                | Hard       | A real hardware problem hidden behind misleading user guesses                          |
| `hard_thermal_firmware`                   | Hard       | Heat symptoms caused by aggressive firmware thermal policy                             |
| `easy_user_software_issue`                | Easy       | New device drain explained by normal first-day setup activity                          |
| `easy_pogo_contact_fault`                 | Easy       | Charging contacts corroded by sweat; IC is healthy but gets no current                 |
| `medium_privacy_led_fault`                | Medium     | Capture LED circuit opened by a drop; camera still recording with no visible indicator |
| `very_hard_dual_fault`                    | Very Hard  | Dead pixel cluster and rogue drain at the same time                                    |
| `very_hard_firmware_hardware_interaction` | Very Hard  | Firmware update surfaces a latent charging IC fault the user blames on software        |
| `hard_hey_meta_loop`                      | Hard       | Firmware wake-word bug fires 298 false activations a day; only visible in session_log  |

## Model Benchmarks

We ran the full 17-task suite across three open models via Ollama with deterministic guardrails enabled. Easy tasks cluster high for all models. Hard and very hard tasks produce a wide spread, confirming the difficulty calibration is working.

| Model          | Easy | Medium | Hard | Very Hard | Mean |
| -------------- | ---- | ------ | ---- | --------- | ---- |
| Qwen2.5 7B    | 0.97 | 0.99   | 0.56 | 0.55      | 0.78 |
| Mistral 7B    | 0.97 | 0.99   | 0.89 | 0.52      | 0.89 |
| Gemma2 9B     | 0.77 | 0.99   | 0.49 | 0.15      | 0.65 |

Key takeaways from the benchmark:

- All three models solve easy and medium tasks near-perfectly, which validates that the tasks are solvable and the guardrails work.
- Hard tasks separate the models clearly. Mistral 7B scores 0.89 while Gemma2 9B drops to 0.49.
- Very hard tasks are genuinely difficult. Gemma2 9B averages 0.15 on the two very hard tasks, while the other two models hover around 0.5.
- The spread from easy to very hard within a single model (e.g. Gemma2 going from 0.99 on medium to 0.15 on very hard) confirms the difficulty tiers are well calibrated.

### Score Heatmap

The heatmap below shows per-task scores for each model. Green cells are near-perfect scores and red cells are failures.

![Benchmark Heatmap](benchmark_results/benchmark_assisted_heatmap.png)

## Benchmark Work We Did

We wanted the environment to show more than just task variety. We also wanted to show that we tested how agents behave inside it.

### Baseline Prompt Selection

We compared eight prompt styles on the three core benchmark tasks. The final prompt in `inference.py` is based on the strongest prompt family from that sweep.

The `baseline` prompt is neutral. It doesn't tell the model to be suspicious or fast. It just tells it to be a "Tier 1 support engineer" This allows you to measure if these specific biases actually add value or just cause the model to overlook evidence.

| Prompt family              | Mean terminal score on core tasks |
| -------------------------- | --------------------------------- |
| `tool_efficient`         | `0.73`                          |
| `minimal_steps`          | `0.73`                          |
| `baseline`               | `0.62`                          |
| `differential_diagnosis` | `0.63`                          |
| `skeptical_investigator` | `0.47`                          |
| `structured_reasoning`   | `0.47`                          |
| `chain_of_evidence`      | `0.50`                          |
| `bayesian_updater`       | `0.45`                          |

We chose the tool efficient style for the shipped baseline because it tied for the highest mean score and solved both the easy and medium core tasks perfectly in our prompt sweep. In practice it gave the cleanest behavior on the most common diagnostic branches.

### Reward Weight Review

We also reviewed alternate weight settings for the terminal rubric and for penalties. That exercise helped confirm that the current weights strike the balance we wanted.

1. Diagnosis should matter most.
2. The final action should matter a lot, but slightly less than diagnosis.
3. Evidence and efficiency should influence the score without dominating it.
4. Wrong replacement requests should be meaningfully costly.

### Baseline Inference Settings

The shipped baseline uses deterministic settings intended to be easy to reproduce.

| Setting               | Value                                           |
| --------------------- | ----------------------------------------------- |
| Model client          | OpenAI Python client                            |
| API key variable      | `OPENAI_API_KEY` (falls back to `HF_TOKEN`) |
| API base variable     | `API_BASE_URL`                                |
| Model variable        | `MODEL_NAME`                                  |
| Default model         | `Qwen/Qwen2.5-72B-Instruct`                   |
| Temperature           | `0.0`                                         |
| Max steps per episode | `12`                                          |
| Default task set      | Core 3 tasks                                    |
| Optional task set     | All 17 tasks with `AR_TRIAGE_TASK_SET=all`    |

## How We Thought About The Design

This project did not start from the question, “What can we do to make look clever” It started from the question, “What would a support agent actually struggle with?". This was the foundation for our project.

### 1. Start From Real Work

We picked customer support triage because it is concrete, common, and easy to judge. Real support work is rarely just about spotting one obvious signal. It is about deciding which evidence matters, resisting bad assumptions, and making a safe next move.

### 2. Keep The Action Space Small But Useful

We avoided a huge menu of fake tools. Real support workflows often boil down to a small number of meaningful actions. Read the case. Check the right telemetry. Ask a question only when it buys information. Commit to a diagnosis. Commit to a next action.

### 3. Reward Good Process, Not Just Good Luck

A sparse pass fail score would hide too much. We wanted the environment to tell an agent whether it was making progress, wasting time, or repeating itself. That is why reward shaping exists for useful diagnostics, repeated probes, malformed actions, and unsafe replacement requests.

### 4. Include Customers Who Are Confidently Wrong

This was an important design choice. Helpful sounding models often mirror the user’s story instead of checking the evidence. Several tasks deliberately push against that weakness.

### 5. Expand Beyond The Minimum

The required three tasks are present and remain the official baseline path. We expanded the live environment to seventeen tasks across four difficulty tiers so the repository feels like a small evaluation suite rather than a narrow demo.

## Repository Guide

### Root Files

| Path                   | Purpose                                                      |
| ---------------------- | ------------------------------------------------------------ |
| `Dockerfile`         | Builds the container used locally and on Hugging Face Spaces |
| `.env.example`       | Example local configuration for inference                    |
| `openenv.yaml`       | Environment metadata and task listing                        |
| `pyproject.toml`     | Package metadata and entry points                            |
| `requirements.txt`   | Python dependencies                                          |
| `README.md`          | Project documentation                                        |
| `inference.py`       | Baseline agent runner with strict structured logs            |
| `task_repository.py` | Extended task definitions                                    |

### Server Package

| Path                  | Purpose                                                     |
| --------------------- | ----------------------------------------------------------- |
| `server/app.py`     | Application entry point                                     |
| `server/main.py`    | FastAPI routes                                              |
| `server/env.py`     | Environment state and step logic                            |
| `server/models.py`  | Pydantic models for actions, observations, and API payloads |
| `server/tasks.py`   | Core tasks and shared vocabularies                          |
| `server/graders.py` | Deterministic grading logic                                 |

### Tests

| Path                        | Purpose                               |
| --------------------------- | ------------------------------------- |
| `tests/test_api.py`       | API contract coverage                 |
| `tests/test_env.py`       | Environment behavior checks           |
| `tests/test_graders.py`   | Grader validation                     |
| `tests/test_inference.py` | Inference parsing and guardrail tests |

## Local Setup

### Run The Server

```bash
pip install -r requirements.txt
uvicorn server.app:app --host 0.0.0.0 --port 8000
```

### Run Baseline Inference

```bash
export API_BASE_URL=https://router.huggingface.co/v1
export MODEL_NAME=Qwen/Qwen2.5-72B-Instruct
export HF_TOKEN=hf_xxx
python inference.py
```

### Run The Full 17-Task Suite

```bash
export AR_TRIAGE_TASK_SET=all
python inference.py
```

## Docker

Build and run locally with Docker.

```bash
docker build -t ar-triage-env .
docker run -p 8000:8000 ar-triage-env
```

Run inference against the running container.

```bash
export API_BASE_URL=https://router.huggingface.co/v1
export MODEL_NAME=Qwen/Qwen2.5-72B-Instruct
export HF_TOKEN=hf_xxx
export ENV_BASE_URL=http://127.0.0.1:8000
python inference.py
```

Useful endpoints:

| Endpoint          | Purpose                     |
| ----------------- | --------------------------- |
| `POST /reset`   | Start a fresh episode       |
| `POST /step`    | Apply one action            |
| `GET /state`    | Inspect current state       |
| `GET /tasks`    | List all tasks              |
| `GET /metadata` | Metadata payload            |
| `GET /schema`   | JSON schema for core models |
| `GET /health`   | Health check                |
| `POST /mcp`     | JSON RPC tool bridge        |

## Run Tests

Use the full test suite with:

```bash
python -m pytest -q
```

This covers environment behavior, API shape, grader behavior, and inference parsing.

## MCP Server Notes

This project also exposes a small MCP compatible endpoint at `POST /mcp`.

In simple terms, MCP is a standard way for an agent system to discover tools and call them in a structured way. Instead of hard coding direct HTTP calls, a client can ask the server what tools exist, inspect their input shape, and then invoke them through one consistent protocol.

The important point is that the MCP endpoint is not a separate product feature bolted on top. It is another clean interface to the same environment. The same core actions are available there:

1. `reset`
2. `state`
3. `run_diagnostic`
4. `ask_user`
5. `classify`
6. `apply_fix`
7. `escalate`

Why this matters:

1. It makes the environment easier to plug into agent frameworks that already speak MCP.
2. It shows that the environment is not tied to one custom client.
3. It makes tool discovery and tool calling explicit and machine readable.

## Additional Notes

The `ask_user` action uses synonym-aware matching so agents do not need to guess the exact
keyword the task was authored with. Asking about a "charger" matches the same response as
asking about "charging" or "cable". Word boundary matching is also applied so partial word
collisions do not accidentally trigger the wrong response.

The terminal grader uses a causal adjacency map for classification scoring. An agent that
identifies `display_panel_degradation` when the correct answer is `thermal_throttling` gets
partial credit because thermal issues genuinely cause display failures. Completely unrelated
guesses still score zero.

In the real world the user could provide updated inputs mid-episode and telemetry data
often contains noise. Both are worth accounting for in future iterations.

## License

MIT
