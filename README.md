# Agent Cost Lab

**When is a more expensive AI workflow cheaper to run?**

This small Python CLI measures the cost of a task that passes review. It counts failed runs, retries, model and tool bills, and the time a human spends checking the work. It runs locally with the standard library. No API keys, installs or network calls.

## Try it offline

Open [index.html](index.html) in a browser after downloading the repository. Switch between English and 中文, adjust the hourly rate or either workflow’s total review time, and watch the cost curves cross. Reset restores the synthetic CSV totals. The page uses an embedded snapshot of those totals, so changes to your own CSV files only affect the CLI.

## The $12 question

Suppose two agents draft replies to the same ten support requests. A reviewer checks the policy, requested action and account details before accepting a draft. Both workflows pass nine tasks. One saves 270 seconds of review time.

The numbers below come from [a synthetic example](examples/synthetic.csv). They illustrate a decision, with no claims about real models.

| Across ten tasks | Lean | Guided |
|:--|--:|--:|
| Total attempts | 15 | 12 |
| First-pass acceptance | 60% | 80% |
| Final acceptance | 90% | 90% |
| Model and tool spend | $0.48 | $1.38 |
| Human review | 6 min | 1 min 30 sec |
| Cost per accepted task at $0/hour | $0.0533 | $0.1533 |
| **Cost per accepted task at $60/hour** | **$0.72** | **$0.32** |

Guided spends an extra $0.90 and saves 0.075 hours. Dividing the premium by the time saved gives **$12/hour**. At that rate both workflows cost $0.1867 per accepted task. Above it, Guided wins on cost, provided the saved time can be put to use.

## Reproduce the result

From the repository root, run with Python 3.9 or newer.

```bash
python3 agent_cost.py examples/synthetic.csv --hourly 60
python3 agent_cost.py examples/synthetic.csv --hourly 12
python3 -m unittest -v
```

## Evaluate your own workflow

1. Choose a fixed set of tasks. Define what counts as an acceptable result and how many retries are allowed before you run the experiment.
2. Record one CSV row per workflow and task. Sum all attempts in that row, including the failed ones. Keep every task that failed permanently.
3. Run the CLI with your CSV and a fully loaded hourly review rate in USD. Run again with a lower rate if saved reviewer time has limited value.

| Column | Meaning |
|:--|:--|
| `workflow` | Short name for the system or policy under test |
| `task_id` | Anonymous ID shared across workflows |
| `attempts` | Total attempts, including the first. Stop at the first acceptance. |
| `accepted` | 1 if the final result passed the rubric, 0 otherwise |
| `model_usd`, `tools_usd` | Separate cumulative costs in USD for that task |
| `review_seconds` | Active human time across all attempts, including checks on failures |

The CLI rejects duplicate task IDs within a workflow and mismatched task sets across workflows. Numeric costs and review time must be finite and nonnegative. Keep private logs outside the repository.

## Interpret the numbers

**Cost per accepted task** = (model spend + tool spend + review seconds × hourly rate / 3,600) ÷ accepted tasks. A workflow with zero accepted tasks returns `n/a`. The CLI rounds only for display.

First-pass acceptance is the share of all tasks accepted in one attempt. Final acceptance includes recoveries on retries. Set a minimum quality bar before comparing costs. Two workflows can have the same pass rate and fail on very different requests.

This sample is too small to estimate production reliability. In a real pilot, repeat runs, inspect expensive failures, and track latency and severity separately. The calculation leaves out infrastructure overhead, manual completion of failed tasks and the consequences of an incorrect acceptance. The simple break-even shortcut above assumes the same number of successes.

## 中文摘要

这组模拟数据里，两套流程都通过了 10 项任务中的 9 项。Guided 多花了 0.90 美元的模型和工具费，却节省了 4 分 30 秒的人工审核时间。按每小时 60 美元计算，每个通过验收的任务成本从 0.72 美元降至 0.32 美元。两者的成本平衡点是每小时 12 美元。实际评估时，先统一验收标准，再计入失败、重试和人工审核的全部消耗。
