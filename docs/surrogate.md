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
