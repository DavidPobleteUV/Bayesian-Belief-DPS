# 1. Introduction

Extended bullets. Revised December 2026.

---

## 1.1 Coastal systems under stress

Semi-arid coastal basins where growing urban demand and export agriculture draw
on the same aquifer.

**Seawater intrusion enters as a constraint on extraction through a salinity
reduction factor applied well by well, rather than as a basin-wide limit.** The
mechanism exercised here is the per-well factor computed from the
freshwater/saltwater interface simulated by SWI2, and the figures report the
settlements supplied from inland wells. Stating the scope at this point keeps
the claim aligned with what the results deliver, since a reader told that
intrusion acts as an extraction limit would otherwise look for a basin-scale
limit that this work does not present.

## 1.2 Managing short- and long-term uncertainty jointly

The distinction between temporary drought and structural scarcity. Reversible
and cheap operational responses on one side, irreversible and expensive works on
the other, decided in different institutions and over different horizons.

> *How well does the drought rule currently in force perform, and does its
> weakness lie in the indicator it observes or in the functional form of its
> trigger?*

This question is falsifiable and the paper answers it. **The conditionality gap
is 24.7 percentage points, of which the rule written into the scarcity decree
captures 2.8 %. The failure is in the functional form of the trigger and not in
the observable it reads.**

## 1.3 Adaptive policy tools

Dynamic Adaptive Policy Pathways, Robust Decision Making, Direct Policy Search
and MORDM. The gap is that almost all Direct Policy Search work operates on
surface-reservoir models rather than on groundwater-dominated systems
represented by a computationally expensive integrated model.

> *When operational and structural levers are searched jointly, what trade-offs
> emerge, and does each lever end up playing the role its institutional design
> assumes?*

**The second half of that question carries the substantive claim: the instrument
designed as a drought response is used by the optimized policies as a permanent
purchase rather than as a contingent one.** The interaction between the short-
and long-term levers is quantified three independent ways. The marginal value of
the short-term lever roughly halves as the works grow. A policy that expands the
plant buys irrigation water about half as often as one that does not. And the
installed capacity is itself an input to the rule, so the rule conditions the
short-term action on the long-term state.

## 1.4 Fast surrogate models

Two distinct literatures bear on this, and only the first is usually engaged.

- **Emulators of hydrological models** overwhelmingly target natural streamflow.
  Far fewer address coupled groundwater state, and essentially none jointly
  emulate groundwater, crop production, supply cost and labour.
- **Surrogate-assisted many-objective optimization** is a separate and populated
  literature, which includes work in *Water Resources Research* warning that a
  surrogate whose training design is insufficiently sampled can mislead
  decision-makers. **That warning is adopted here as part of the argument rather
  than treated as an objection to be answered later**, and it is what motivates
  the sampling design and the conditional validation reported in §2.1. An earlier
  abstract by the same authors (EGU 2026), which approximated this coupled model
  with an LSTM, is the direct precedent. **The architecture has since changed to a
  recursive MLP, so memory is now carried by the autoregressive groundwater state
  rather than by a recurrent cell.**

**The gap is one of difficulty rather than of absence.** Emulating a *management*
model is not the same problem as emulating streamflow, because allocation is
governed by **active constraints with corner solutions**. Delivery is zero, or
capped at capacity, or equal to demand, and which of those branches is active
switches from one timestep to the next. That class of function is precisely what
smooth networks approximate worst, for three reasons that compound:

- Universal approximation guarantees are stated for **continuous** targets, and
  the extensions covering discontinuous targets hold in **L^p**, meaning correct
  on average and free to be wrong exactly at the break. **The same mathematical
  fact explains why a series-wide KGE cannot certify threshold behaviour, since a
  rare cliff contributes almost nothing to the aggregate error. The limitation of
  the approximation and the limitation of the metric are one phenomenon, not
  two.**
- **Spectral bias** makes the break the last component learned and the most
  fragile under parameter perturbation, because a discontinuity carries energy at
  all frequencies.
- Smooth activations in shallow networks show Gibbs-like overshoot near
  interfaces, reported as magnified relative to ReLU. **The emulator used here is
  shallow and uses `tanh`, which is the least favourable case on both counts.
  This is a known property of the model class rather than a defect discovered
  after the fact.**

The established remedy is to impose the rule rather than to learn it, through
hybrid architectures that retain the operating logic of the process model and
replace only its expensive continuous core. The closest precedents are
"submodule replacement" in the physics-aware hydrology literature, and
closed-form projection for constraints that are affine in the output. **Framing
the limitation first means the hybrid design is motivated before it is
described.**

> *Which parts of an integrated model's state can be learned, which must be
> imposed as exact rules, and how do you tell the two apart?*

**This replaces the earlier question of whether a surrogate can reproduce the
state closely and fast enough.** That question admitted a yes or no answer, and
the honest answer would have been "partly", since the aquifer is reproduced very
well and agricultural production weakly. A question whose answer is "partly"
makes for a weak contribution. The reformulation above is what the paper
actually answers, and it generalizes beyond this basin.

## 1.5 Research question

> **How can adaptive water management policies that jointly address temporary
> drought and structural scarcity be identified under deep uncertainty, when the
> system can only be represented by a coupled model too expensive to search
> directly?**

The earlier version carried the surrogate in the single word "efficiently",
which reads as plumbing. **Naming the computational obstacle inside the main
question is what makes §1.4 a contribution rather than infrastructure.**

---

## Key references for §1.4

To be verified against the full papers before citing. These were located by
search, and the specific claims attributed to them still need checking.

| claim | source |
|---|---|
| Networks fit low frequencies first, and high-frequency components are fragile | Rahaman et al., *On the Spectral Bias of Neural Networks*, ICML 2019 (PMLR 97:5301 to 5310) |
| Frequency principle, high-dimensional confirmation | Xu et al., arXiv 1901.06523 |
| UAT is stated for continuous targets, and discontinuous extensions are L^p | arXiv 2408.16389, Springer 10.1007/s10472-020-09723-1 |
| Gibbs-like overshoot near interfaces, magnified with smooth activations | arXiv 2604.17549 |
| Smooth and ReLU networks cannot uniformly approximate a derivative jump | arXiv 2405.14110 |
| Shallow networks act as a low-pass filter, with width exponential in dimension for discontinuous targets in L² | arXiv 2306.17301 |
| Physics-aware ML in process-based hydrology, submodule replacement | arXiv 2310.05227, arXiv 2506.06308 |
| Hard constraints by closed-form projection, affine case, universal approximation retained | arXiv 2410.10807 (HardNet), 2402.07251, 2507.08124 |
| Insufficiently sampled surrogates can mislead decision-makers | *Water Resources Research* 2025, surrogate-assisted multi-objective optimization in groundwater |
| Own precedent, same coupled model with an LSTM | EGU 2026 abstract EGU26-14370 |

**The Kolmogorov-Arnold claims are left out deliberately. They are the most
contested of the set and add nothing the others do not already carry.**
