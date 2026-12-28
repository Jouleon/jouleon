# Two chips on a drawn heat sink (junction temperature over time)

Status **`active`**: tool `circuit_losses` (V3.16) with `junction_over_time` (jouleon/jouleon#421): circuit,
network and derivation of the losses as in [`drawn-heatsink-two-chips`](../drawn-heatsink-two-chips/README.md),
but the run starts at ambient temperature and ends after 0.2 s, far from the steady state.

## Derivation

C·θ' = −(G − diag(s))·θ + p with θ(0) = 0, so θ(t) is a matrix exponential, and the mean over the last 10 ms
follows from its integral (block exponential after Van Loan): `drawn_two_chips` in `../thermal_oracle.py`. The
chips only heat up, so the peak is the value at the end.

## Tolerances

rel 5e-5 (about 3.5 mK): the losses follow T_j only every 1 ms (`update_interval`). In between they stay at
the value of the interval's start, which delays the feedback by half an interval. The rise is at first
about 0.4 K per 0.5 ms for a loop gain of a few percent, which leaves about 1 mK at the end.
