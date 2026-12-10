# Pre-registration: the graph as a map for an exploring agent

Written and committed before any answer in this test was produced. The commit
that adds this file is the record; later edits to the criteria void the test.
Tracking: hq#247. The run this follows is hq#108.

## Decision

Whether to adopt one adapter: graphify's report as a preamble plus a
`graphify_query` tool, given to an agent that already has read-only file tools
(mode `graphify-then-cce`), for questions about how subsystems relate. The
comparison is the same agent without the graph (mode `cce`). A pass adopts the
adapter at the pinned graphify version. It says nothing about graphify used any
other way.

Hypothesis: a graph makes relationships cheap to look up instead of
rediscovered per question.

## What had been seen when the thresholds were set

The thresholds are not blind. One run per cell on jsoup, relational class:

| question | map arm | plain exploration | cost ratio |
|---|---|---|---|
| r1 | 9 (1) at $2.71 | score pending, $1.58 | 1.71 |
| r2 | score pending, $5.19 | 9 (2) at $5.09, second attempt, cap 80 | 1.02 |
| r3 | 10 (0) at $1.39 | 11 (1) at $2.94 | 0.47 |

Those three questions are pilot data and are not reused.

## Design

- Arms: `graphify-then-cce` and `cce`. Same answer model, effort, file tools
  and iteration cap (80 for both).
- Six new questions in the `relational` class.
- Three runs per question per arm: 36 answers, all judged by the same judge
  model as the pilot.
- Per question and arm, take the median of the three runs for score (out of
  12) and for answer cost.
- A run that hits the iteration cap is a result, not a re-run: score 0, cost
  counted.
- The deciding cost metric is answer cost in the harness's dollars. The harness
  bills list price with no prompt caching and the map arm resends its report
  every turn, so this leans slightly against the map arm. Input tokens and tool
  calls are reported beside it.
- Reference arm: one full-dump run per question, judged. It does not enter the
  criteria.

Two numbers decide the outcome:

- `dS`: the mean over the six questions of (map arm's median score minus
  exploration's median score).
- `R`: the sum of the map arm's median costs divided by the sum of
  exploration's median costs.

## Criteria

Every result lands in exactly one of three.

**Keep** if either of these holds, and the map arm hits the cap no more often
than exploration, and its fabricated citations per answer are not higher by
more than 0.5:

- cheaper at the same quality: `R <= 0.75` and `dS >= -0.5`;
- better at about the same price: `dS >= +1.0` and `R <= 1.10`.

**Kill** if either of these holds:

- worse: `dS <= -1.0`, at any cost;
- no cheaper and not clearly better: `R >= 1.0` and `dS < +1.0`.

**Inconclusive** is everything else, and also any result where, on more than
half the questions, the gap between the arms' medians is smaller than the
larger range within an arm on the deciding metric. Inconclusive means not
adopted. No extra runs.

Graph queries are counted per run, separately from file reads. If the median
run makes fewer than two graph queries, the outcome stands for the adapter as
built, and the write-up says the result is about the report as a preamble and
not about the query tool.

## Repository

`opencmo/lot49` at `11d5a7bad792683f11ebd41f8185c0c303d9f1ea`. Measured before
any graph of it was built: 315 Java files and 3.39 MB under `src/main/java`, of
which 1.75 MB is one generated protobuf file,
`src/main/java/com/enremmeta/rtb/proto/brx/BrxRtb095.java`.

- The graph corpus is `src/main/java` as committed, generated file included,
  plus the repository's docs and diagrams.
- The full-dump reference arm runs on the same tree minus that one generated
  file, and is labelled as such.
- Tests stay in the repository the agents and the judge read, and out of the
  graph corpus.
- graphify sends docs and images to an LLM. This repository has both, so the
  graph has an LLM layer the exploring agent's text-only file tools cannot
  match. That is the tool's advantage to have.

## Guardrails

- Questions are written, and their premises checked against source without the
  graph, then committed, before the repository's graph is built or queried. A
  question that needs editing afterwards is dropped and replaced, on the
  record. No trims.
- One wording for both arms.
- Judge two cells first and compare their cost with the estimate before
  judging the rest.
- `dS` and `R` are computed from the scored file by a script.

## Addendum, 2026-12-10: which failed runs count

Added before any answer in this test existed, with the decision-maker's
agreement. The criteria above define one kind of failed run, the iteration
cap. For the rest:

- **Counts as a result, score 0, cost counted:** an answering run that hits
  the iteration cap, returns an empty answer, or overflows the model's context.
  These are the arm's own doing.
- **Does not count, and is repeated once the cause is fixed:** an API, credit
  or network error in an answering run, and any failure of the judge,
  including the judge reaching its own step cap. What the failed attempt cost
  is reported separately.
- A repeat is the same cell: same run index, wording and configuration.
  Nothing else is re-run.

## Addendum, 2026-12-10: questions and repository confirmed

The repository above and the six questions in
`questions-relational-lot49.jsonl` as of commit `ea7b1f5` were confirmed by the
decision-maker before any graph of the repository was built. From the graph
build onward the questions are frozen.
