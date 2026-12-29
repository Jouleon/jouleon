# Surrogate-assisted optimisation

Since v2.13.0 Jouleon can optimise a project with a **surrogate model**: a cheap model learns
the project's objective and constraints from a few kernel runs and proposes where the kernel
should look next. The kernel is the normal project evaluation (`jouleon_io::evaluate_point`,
one electro-thermal run per parameter vector). Code: `crates/jouleon-surrogate`
(`surrogate_minimize`), `jouleon_io::surrogate_optimize` (feature `surrogate`).

**Surrogate values are estimates, never results.** Every number reported as a result (best
point, objective, constraints) comes from a kernel run. The surrogate's prediction at each
checked point is kept next to the kernel value (`SurrogateRecord::estimate`) so that a
caller can show "estimate vs kernel".

## Method

1. **Start sample.** A Latin hypercube (`jouleon_core::optimize::latin_hypercube`,
   McKay et al. 1979, SplitMix64-seeded, deterministic) of max(10, 20·d) points in the box of
   the d parameters. Parameters are normalised to [−1, 1]: linearly, or logarithmically when a
   continuous parameter spans more than one decade with a positive lower bound (f_sw, L);
   integer parameters (turns) get one cell per integer and are rounded. Duplicates are
   dropped. The kernel evaluates the sample as one batch (in parallel in `jouleon-io`).
2. **Fit.** The model is fitted to every successful kernel point: all objectives and
   constraints, values far above the median clipped (Regis & Shoemaker 2007: a few W near
   the optimum and kW in thermal runaway would make an interpolant oscillate), then
   standardised.
3. **Search on the surrogate.** The surrogate mean is evaluated on a Latin hypercube of
   20 000 candidates; `jouleon_core::optimize::minimize` refines the 3 best separated
   candidates and the best kernel point (continuous coordinates, integer ones fixed; more
   than 4 continuous coordinates in blocks of at most 4). Constraints use the predicted
   g_i ≤ 0 (reject) or the same quadratic penalty as `ConstraintMode::Penalty`.
4. **Kernel check.** The kernel evaluates the 10 best distinct surrogate points, the 5
   candidates with the largest predicted uncertainty and, only when the kernel returns two or
   more objectives, 5 points spread over the predicted Pareto front of objectives 0 and 1.
   New points keep a distance of 1e-3 (normalised) to every evaluated point.
5. **Stop.** When the kernel value at the surrogate's best point agrees with the prediction to
   1 % of max(|f|, 1e-3·range of the kernel values) and the best kernel merit improved by no
   more than that, the loop stops (`converged`); otherwise it repeats from 2, at most 5
   rounds.

A kernel run that fails (outside a model's valid range, no convergence) is recorded with its
error, excluded from the fit and never the result.

## Models

| Model | What | Uncertainty |
|---|---|---|
| `Rbf` (default) | Cubic RBF φ(r) = r³ with linear tail, ridge 1e-8 (Buhmann 2003; Gutmann 2001) | Rippa leave-one-out residuals, inverse-distance weighted, scaled with the distance to the nearest data point |
| `Mlp` | 5 MLPs d → 32 → 32 → k (tanh), one network for all outputs, Burn (Flex CPU backend), full-batch Adam written out (lr 0.03 with cosine decay to 0.003, 1500 steps), Glorot init from per-member seeds | Population std over the 5 members |

Both are deterministic: the same data and seeds give bit-identical predictions. Burn is used
without its `std` feature (that would pull the MPL-2.0 crate `colored`), which is why Adam is
written by hand.

### RBF or MLP

Measured on the verification cases (`crates/jouleon-surrogate/tests/closed_form.rs`,
`crates/jouleon-io/tests/surrogate.rs`; release build, one thread, 4-core machine):

| Case | RBF: result, kernel runs, time | MLP: result, kernel runs, time |
|---|---|---|
| Shifted sphere 2D (min 0) | 1e-6, 85, 0.07 s | 4e-5, 115, 14 s |
| Shifted sphere 4D (min 0) | 1.8e-4, 140, 0.12 s | 6.8e-3, 155, 21 s |
| Branin (min 0.397887) | 0.397887, 100, 0.08 s | 0.398912 (+0.26 %), 115, 15 s |
| Constrained, optimum 0.5 on the boundary | 0.50000, 70, 0.04 s | 0.50347 (+0.7 %), 115, 15 s |
| Buck f_sw (kernel minimiser 5.92869 W) | 5.92869 W, 35, 0.02 s | 5.93027 W, 35, 2 s |
| Buck f_sw + L (5.02510 W) | 5.02562 W, 55, 0.02 s | 5.02530 W, 55, 2.5 s |
| Buck f_sw + L + T_a (4.60080 W) | 4.60081 W, 105, 0.09 s | 4.61412 W (+0.3 %), 90, 6.4 s |

The RBF is more accurate on every case, needs as many or fewer kernel runs, and fits in
milliseconds instead of seconds (an MLP fit of 5 members takes about 0.5 s per member at
~100 points). **The default is therefore the RBF**; the MLP stays selectable for larger data
sets and for comparison.

## Learning the deviation from the closed form

Since v3.17.1 the surrogate of a **simulated** full bridge or push-pull (modes `switching` and `shooting`) learns how far
the simulation is from the analytic mode (`surrogate_minimize_with_cheap_model`, multi-fidelity surrogate: Kennedy and
O'Hagan 2000, Forrester et al. 2007). The deviation is much smoother than the loss, so fewer simulations are enough.

- Per output (objective, constraints) the RBF learns the value, the difference or the ratio to the analytic mode, whichever
  has the smallest leave-one-out error.
- The start sample is a quarter: the max(10, 5·d) points of the full sample that are spread out best. If the analytic
  mode does not help for the objective, the rest of the sample follows. If it helps for no constraint either, the call then goes on
  exactly as before.
- A round checks 4 best and 2 uncertain points and ranks 1000 candidates, because each candidate needs an analytic run.

Measured on the example projects (4 threads, total loss, f_sw ± 50 %, V_in ± 10 %, I_out ± 30 %; same optimum in all cases):

| Project | Parameters | Simulations before → now | Time before → now |
|---|---|---|---|
| Full bridge | 2 | 70 → 22 | 0.90 s → 0.40 s |
| Full bridge | 3 | 120 → 27 | 1.03 s → 0.60 s |
| Push-pull | 2 | 70 → 22 | 0.99 s → 0.57 s |

The other converters stay as they were. A buck, boost, half bridge, flyback or DAB simulates in about 1 ms, less than the
analytic runs of the search take. For the CLLC and the bidirectional CLL fewer simulations are enough as well (22 instead of
70), but their exact analytic mode is not much faster than the simulation, and the whole run took four times longer.

## Limits

- 1 to 6 parameters (`MAX_PARAMETERS`), continuous or integer; the search stays inside the
  box given by the bounds (no extrapolation).
- The result is the best point the kernel has evaluated; a surrogate optimum is only ever a
  proposal for the kernel.
- The stop rule compares kernel and surrogate at the surrogate's best point; it does not
  prove global optimality. With very flat or very noisy objectives the loop may use all
  rounds (`converged = false`), and the best kernel point is still returned.
- The uncertainty estimates rank candidates; they are not calibrated error bars.
- The kernel budget is about max(10, 20·d) + 5 rounds × 15 points; a kernel minimiser
  (`jouleon_io::optimize`) can need fewer runs for a smooth 1-parameter problem, the surrogate
  pays off from 2 parameters on (buck with 2 and 3 parameters: 55 and 105 runs against 167
  and 313 of Nelder–Mead, and against 10 201 and 1 030 301 for a grid with 101 points per
  axis).

## Defaults (`SurrogateOptions`)

| Option | Default | Meaning |
|---|---|---|
| `model` | `Rbf` | `Rbf` or `Mlp` |
| `samples_per_parameter` / `min_samples` | 20 / 10 | start sample max(10, 20·d) |
| `candidates` | 20 000 | candidate points per round |
| `local_starts` | 3 | local refinements on the surrogate (plus the best kernel point) |
| `check_best` | 10 | best distinct points checked per round |
| `check_uncertain` | 5 | most uncertain points checked per round |
| `check_pareto` | 5 | Pareto points per round (only with ≥ 2 objectives) |
| `rel_tol` | 0.01 | stop tolerance |
| `max_rounds` | 5 | rounds |
| `min_separation` | 1e-3 | normalised distance of a new point to evaluated ones |
| `seed` | 1 | start sample and candidates |
| `mlp` | 5 members, 32 neurons, 1500 steps, lr 0.03, no weight decay | MLP options |

In `jouleon_io::surrogate_optimize` the objective and constraints come from the project's
`optimizer` settings (`penalty_weight` → penalty, else reject); `method`, `x_tol` and
`max_evaluations` of those settings do not apply.

## Interfaces

The assistant, the MCP server, the command line and the Python package run the surrogate
through the one tool `optimize_design` (`crates/jouleon-ai/src/tools/optimizer.rs`), which
calls `jouleon_io::surrogate_optimize` and computes nothing itself. `jouleon-ai` enables the
`surrogate` feature of `jouleon-io`, so every build that has the tool has the surrogate. The
app calls `jouleon_io::surrogate_optimize` through `jouleon-ffi` (see [App](#app)).

### Tool inputs (`optimize_design`)

Three optional inputs, in addition to the existing ones (all additive; without them the tool
behaves as before):

| Input | Type | Default | Meaning |
|---|---|---|---|
| `surrogate` | boolean | `false` | Mode `optimize` only: surrogate-assisted search over 1 to 6 parameters |
| `surrogate_model` | `"rbf"` or `"mlp"` | `"rbf"` | The model (`ModelKind`) |
| `max_rounds` | integer, 1 to 20 | 5 | Largest number of fit and kernel-check rounds (count) |

The other `SurrogateOptions` keep their defaults (table above). `surrogate_model` or
`max_rounds` without `surrogate: true`, and `surrogate: true` with `mode: "sweep"`, are tool
errors. Errors of `jouleon-io` (more than 6 parameters, a parameter the project does not
have, no usable kernel point) come back unchanged.

### Tool result

The result has the shape of the kernel optimizer's: `project` (the proposed project file),
`proposal` (best kernel point: `parameters` [{parameter, value, unit}], `objective`,
`objective_value`, `objective_unit`, `constraints` [{name, value, unit}], `feasible`,
`converged`, `evaluations` = kernel runs, `failed_evaluations`), `predicted` (the
`evaluate_project` result of the proposed project), `history` (last `max_history` kernel
records) and `note`. It adds `surrogate`:

```json
{
  "model": "rbf",
  "kernel_runs": 35,
  "failed_runs": 0,
  "rounds": 1,
  "max_rounds": 5,
  "converged": true,
  "initial_samples": 20,
  "best_round": 1,
  "best_role": "best",
  "checked": [
    {
      "round": 1,
      "role": "best",
      "x": [22267.853676605413],
      "objective": 5.928740229040576,
      "constraints": [-75.9191202626838],
      "feasible": true,
      "error": null,
      "estimate": {
        "objective": 5.927835042511772,
        "objective_std": 0.007882013719499528,
        "constraints": [-75.92049701772991],
        "constraints_std": [0.014921800085513998]
      }
    }
  ],
  "note": "every number is a kernel run except estimate: ..."
}
```

(buck example, `examples/projects/buck-optimizer.jouleon`, only the first checked point.)
`checked` holds every kernel-checked point of rounds 1 and later (roles `best`, `uncertain`,
`pareto`) in call order; the start sample (role `initial`) is counted in `initial_samples`
and is in `history` with `max_history`. `x` follows the order and units of
`proposal.parameters`, `objective` is in `objective_unit`, `constraints` in the units of
`proposal.constraints` (g ≤ 0 feasible). **`estimate` is the surrogate's prediction (mean and
std) made before the kernel run: an estimate, never a result**; every other number is a
kernel run. Numbers are raw SI values with unit fields, like the rest of `optimize_design`;
the assistant's engineering-unit display (v2.12.0) leaves them unchanged, as it does for the
kernel optimizer's proposal.

The compact tool set of small local models keeps `optimize_design` without the three inputs
(its text stays at 23 763 bytes, below the 24 000-byte budget); the surrogate is offered with
the full tool set (cloud models, `--tools full`) and over MCP.

### Command line

```bash
jouleon optimize --surrogate examples/projects/buck-optimizer.jouleon
jouleon optimize --surrogate --surrogate-model mlp --max-rounds 3 project.jouleon
jouleon optimize --surrogate --json project.jouleon      # the tool result
```

`--surrogate` conflicts with `--sweep`; `--surrogate-model` and `--max-rounds` need
`--surrogate` (usage errors, exit code 2). The summary prints the proposal, the run and a
table of the kernel-checked points:

```
Surrogate rbf: 35 kernel runs (0 failed), 20 start points, 1 of at most 5 rounds, converged = true; best point from round 1 (best)
Kernel-checked points (kernel: a project run; estimate: the surrogate's prediction before the run, not a result):
  round  role       switching_frequency [Hz]  kernel total_loss [W]  estimate ± std [W]
      1  best       2.226785e4                5.928740               5.927835 ± 7.882e-3
      ...
      1  best       2.238491e4                5.928687               5.927892 ± 6.358e-3  <- best
      1  uncertain  1.600013e4                6.185516               6.149881 ± 6.607e-2
```

### MCP and Python

The MCP server lists the inputs in the `optimize_design` schema and passes the result through
unchanged. Python (`crates/jouleon-py`, no change needed, it runs every tool by name):
`jouleon.optimize_design(project=p, surrogate=True)` or
`jouleon.call("optimize_design", {"project": p, "surrogate": True})`.

### App

The optimizer page (desktop and Android; the web demo has no optimizer page) has the switch
**"Surrogate-assisted (fast)"** next to "Optimize", with the
model (RBF, default, or MLP) and the largest number of rounds (1 to 20, default 5). With the
switch on the page takes up to 6 parameters (without it the kernel optimizer keeps its 4).
The switch is a setting of the page, not of the project file (format unchanged).

- **Run.** `project_surrogate_optimize_controlled(file, optimizer, options, control)` in
  `jouleon-ffi/src/optimizer.rs` (repo jouleon-app) runs `jouleon_io::surrogate_optimize` with the
  project's optimizer settings and `SurrogateOptionsDto { model, max_rounds }` (the other
  options at their defaults). Its `SurrogateControl` cancels and reports
  `SurrogateProgressDto`: phase, round, kernel runs against their upper bound
  max(10, 20·d) + rounds × 15, failed runs. The page shows "Round 2 of 5: kernel check ·
  40 kernel runs (at most 95)" and a cancel button; on Android the run keeps the
  foreground service like the other long runs.
- **Result.** `SurrogateOutputDto`: the best kernel point (x, objective, constraints,
  feasible, converged, kernel runs, rounds), every kernel run as `SurrogatePointDto` (round,
  role, the kernel's `OptimizerPointDto`, the estimate mean and σ of objective and
  constraints, `None` for the start sample) and the proposed project file of the best kernel
  point.
- **Table** "Kernel-checked points": number in calculation order, round, role, parameters,
  kernel value of the objective and the estimate "± σ" (one standard deviation, italic); the
  best kernel point is starred. The start sample is hidden until "Startstichprobe zeigen".
- **Plot** "Estimate and kernel value per checked point": per checked point (calculation
  order, rounds separated) the estimate with a band of **± 2σ** (two standard deviations),
  the estimate (open circle) and the kernel value (filled dot); the best kernel point is
  ringed. The y range follows kernel values and estimates; bands beyond it are clipped. As
  noted under [Limits](#limits), σ ranks candidates and is not a calibrated error bar.
- **Apply.** "Apply best point …" shows the diff of the proposed project file (the
  best kernel point) and applies it only after confirmation. Estimates are never applied,
  exported or put in a report (the optimizer page has no report export).
