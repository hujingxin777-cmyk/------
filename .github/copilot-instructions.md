# Copilot Instructions for Negative Information Selection Experiment

## Project Overview

This is an **LLM-Agent experiment framework** studying how different personalities choose negative information under various social conditions. The codebase implements OASIS-style multi-agent simulations across three experimental platforms.

## Architecture: Three Core Layers

### 1. Experiment Design (`experiment_core/config.py` + `experiment_core/schemas.py`)

**Data Model**: Three independent Pydantic classes define the experiment:
- `Scenario`: Background + positive/negative narratives (e.g., mycoplasma pneumonia)
- `Persona`: Agent personalities via LLM system prompts (risk_sensitive, authority_trusting, neutral_prudent)
- `ExperimentConfig`: YAML config with plan switching (pilot/formal/custom)

**Key Pattern**: Personality is **purely prompt-based** — no persona weights. All agents start with NCI=2.0 (neutral).

### 2. Three Experimental Platforms (Conditions)

| Platform | Code | Implementation | Key Module |
|----------|------|-----------------|------------|
| **P1** | `independent` | Solo decisions, no social signals | `_run_parallel_condition()` |
| **P2** | `low_feedback` | Static snapshots of comments + atmosphere | `_run_parallel_condition()` |
| **P3** | `high_interaction` | Real-time multi-agent discussion threads | `_run_interactive_condition()` |

**Important**: P1/P2 use the same control flow; P3 has time-stepped simulation with consensus stopping.

### 3. Execution Flow (`experiment_core/runner.py`)

```
main.py → ExperimentRunner.run_experiment()
  ├─ Loop: scenario → condition → climate → repeats
  ├─ P1/P2: _run_parallel_condition() 
  │   └─ Concurrent Agent decisions (bounded semaphore)
  ├─ P3: _run_interactive_condition()
  │   └─ Time-stepped loop (t=1..T)
  │       ├─ Stratified agent activation (probability-based)
  │       ├─ LLM calls (with concurrency cap)
  │       └─ Stop signals: consensus (GCR≥0.90), stall, max_timestep
  └─ Save: results.jsonl + results.csv
```

## Critical Workflows

### Running Experiments

```bash
# Full experiment (slow, uses active_plan from config.yaml)
python main.py

# Visualization + stats only (no re-running)
python main.py --visualize  # Generates figures/
python main.py --stats      # Summary CSVs
```

### Experiment Configuration

**Golden Rule**: Modify `experiment_config.yaml` only (not `config.py`). Key switching points:

- `active_plan`: "pilot" (2 scenarios, 3 conditions, quick) vs "formal" (higher repeats)
- `model.name` + `model.api_style`: Daily model switching (e.g., glm-4 ↔ gpt-4o-mini)
- `concurrency`: Parallel Agent count per condition cell

### Debugging P3 (High Interaction)

Check **stopping conditions** in `runner.py`:
1. `high_consensus_threshold` (GCR ≥ 0.90 for N consecutive steps)
2. `discussion_stalled_steps` (no new comments for N timesteps)
3. `high_interaction_max_timestep` (hard limit)

If P3 runs too long: Lower `high_interaction_agent_count` or increase `high_interaction_step_timeout_seconds`.

## Key Code Patterns

### 1. Decision Encoding (ContentScore + SocialScore + GroupScore)

**File**: `experiment_core/coding.py`

```python
# Three-component decision formula
Stance = ContentScore + SocialScore + GroupScore
NCI = 2.0 + Stance × (4/3)  # [0-4 range]
```

**Each dimension**:
- `ContentScore`: From `credible_choice` (positive → -1, negative → +1)
- `SocialScore`: Average of `like_choice` + `share_choice`
- `GroupScore`: From `comment_choice`

**Metric exports**: `paper_nci.csv`, `paper_scm.csv`, `paper_pes.csv`, etc. (auto-generated in finalize)

### 2. LLM Response Parsing

**File**: `experiment_core/llm_client.py` + `experiment_core/coding.py`

Always wraps LLM calls in **JSON-only mode**. Parsing is strict:
- `LLMResponseParser.parse_json_response()` extracts structured fields
- Falls back to default neutral response if JSON is invalid
- Logs parsing errors for analysis

**Common Issue**: If Agent's response is incomplete, check `reason_max_chars` in config (limits decision reason length).

### 3. Prompt Architecture (Condition-Specific)

**File**: `experiment_core/prompts.py`

Each platform has its own builder:
- `build_system_message()`: Persona profile (e.g., "You are risk-sensitive...")
- `build_independent_prompt()`: P1 (just info1 + info2)
- `build_low_feedback_prompt()`: P2 (adds static comment block + atmosphere label)
- `build_high_interaction_prompt()`: P3 (adds recent discussion thread + t=N indicator)

**Atmosphere Injection**: P2/P3 explicitly show "当前讨论氛围：" to steer Agent.

## Integration Points & Dependencies

### LLM Client Selection (`experiment_core/llm_client.py`)

**Single Model** (default):
```yaml
model:
  name: "glm-4"
  api_style: "zhipu"
```

**Model Pool** (comparison studies):
```yaml
model_assignment_strategy: "by_agent_hash"  # Stable per-Agent assignment
model_pool:
  - { name: "glm-4", api_style: "zhipu" }
  - { name: "gpt-4o-mini", api_style: "openai" }
```

### Output & Result Saving (`experiment_core/io_utils.py`)

**ExperimentResultWriter**: Dual output
- `results.jsonl`: Full records (one JSON per line) → `results.csv`
- Auto-export of paper metrics in `finalize()`

**ExperimentResultReader**: For post-hoc analysis
- `load()`: Load JSONL/CSV to DataFrame
- `get_dynamic_metrics_summary()`: P3 time-series aggregation
- `get_p3_nci_trajectory()`: Individual Agent trajectories

### Visualization (`experiment_core/visualize.py`)

Auto-generates 8+ plots:
- `plot_nci_comparison()`: P1 vs P2 vs P3 by platform
- `plot_climate_persona_heatmap()`: Persona × atmosphere interaction
- `plot_p3_nci_trajectory()`: Agent NCI over time in P3

Run via: `python main.py --visualize`

## Project-Specific Conventions

1. **Agent Naming**: `agent_XXXXXX` (6-digit counter) — stable for re-runs with same seed
2. **Condition Loop Order**: scenario → condition → climate → repeat (NOT condition → scenario)
3. **P3 Time-Step Format**: Agents receive `t=N` indicator in prompt for context
4. **Consensus Ratio (GCR)**: `max(positive_fraction, negative_fraction)` — stops at ≥0.90
5. **Stop Signal Precedence**: GCR + hold_steps > stalled > max_timestep
6. **Atmosphere Types**: `none` (neutral) | `positive_leaning` | `negative_leaning`
7. **CSV Export**: Always includes `p3_event_id`, `p3_participants_set` for higher-order analysis

## Common Modification Points

### Add a New Scenario
1. Add to `scenarios` list in `experiment_config.yaml`
2. Provide `background`, `positive_narrative`, `negative_narrative`
3. No code changes needed

### Change Decision Formula
- Edit `DecisionEncoder.compute_nci()` in `coding.py`
- Update formula, recalculate paper exports

### Extend P3 Agent Actions
- Base actions: `post_comment`, `reply`, `like`, `repost`, `observe`
- Modify `_normalize_planned_action()` in `runner.py` to alias new actions

## Testing & Validation

- **Unit tests**: `test_p3_prompt_flow.py` — validates prompt construction
- **Integration check**: `python main.py --stats` on sample outputs
- **Sanity checks**: `paper_nci.csv` NCI values should be in [0, 4] range

## File Dependency Map

```
main.py
  ├─ config.py (load YAML)
  ├─ runner.py (execute experiments)
  │   ├─ prompts.py (build LLM inputs)
  │   ├─ llm_client.py (call LLMs)
  │   ├─ coding.py (parse + encode decisions)
  │   ├─ io_utils.py (save results)
  │   └─ p3_oasis_like.py (P3 forum simulation)
  ├─ visualize.py (post-hoc analysis)
  └─ modeling.py (Agent factory, state tracking)
```

---

**Last Updated**: 2026-04-02  
**Primary Codebase**: `代码_v2_oasis/`
