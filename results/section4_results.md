# 4. Results

Extended bullets. Drafted December 2026.

**Scope notes that apply to every figure in this chapter.**

1. **Moving-window SPI reference results appear in §4.2 only.** They are a
   sensitivity test on the current policy and are never used in the desalination
   policies or in any front.
2. **Corrections applied.** Every figure from §4.3 onward is drawn with the
   desalination capacity correction active (`DPS_DESAL_K=1`) and **the production
   level correction inactive**, for the reason established in §4.1.3: that
   correction is not applicable to an ensemble holding agricultural demand fixed,
   which this one does. Figures in §4.1 that *measure* the defects are drawn
   without any correction. Without this note the production figures cannot be
   reconciled across sections.
3. **GCMs are never averaged.** Each projection is a world. Where a single number
   summarizes the ensemble it is the robustness criterion of §2.3, not a mean
   over models.

---

## 4.1 What the surrogate can and cannot be trusted with

Answers the question posed in §1.4. **This section comes first because it fixes
the resolution of every axis used later.** Stated here rather than as a caveat
afterwards, it tells the reader which features of the fronts in §4.3 and §4.4 are
real and which are below the noise.

### 4.1.1 The speed-up, and the budget it buys

One run of the coupled model over the 46-year horizon costs 66 to 70 minutes.
The emulator reproduces the same trajectory in 1 to 2 seconds.

| mode | speed-up | what it enables |
|---|---|---|
| single-threaded | ≈ 2,200× | a single policy evaluated across one world |
| batch of 12 worlds, per world | ≈ 13,900× | one policy scored across the whole ensemble |

**The poster's figure of ~10³ understates this and should be corrected.** Batch
evaluation scales sub-linearly, which is why the per-world figure is below
12 × 2,200, and reporting both numbers is what makes the claim checkable.

Translated into the budget actually used: at 8500 evaluations across 12 worlds,
the search consumes what would have been roughly **12 years of sequential
WEAP runtime**. That is the sentence that makes the surrogate a precondition
rather than a convenience.

### 4.1.2 Performance by variable group

**Aggregate figures are not reported**, for the reason given in §2.1.6: the mean
surface NSE is dominated by variables whose mean is near zero and carries no
information.

- **Groundwater state is strong and, more importantly, stable across action
  regimes.** KGE from 0.828 to 0.864 and NSE from 0.881 to 0.912, whether the
  full desalination plant is on or off, the coastal plant on or off, or proration
  applied. **This is the direct answer to whether the surrogate degrades when the
  action regime changes. It does not.**
- **Agricultural production is the weakest head.** Year by year, KGE from 0.73 to
  0.89, NSE as low as 0.26, and PBIAS reaching −8.3 %. Since labour and value are
  both built on this head, its band is measured separately below rather than
  inherited from the groundwater figures.
- **Deliveries and unmet demand**, reported per settlement rather than pooled,
  because pooling hides the settlements with small absolute volumes.
- **Deterministic closure.** Allocation across the five sources against WEAP's
  own, run by run, over 949 runs.

### 4.1.3 The error band on the objective actually optimized

Measured on the 123 held-out runs under recursive rollout with the checkpoint the
search loads. **This is the measurement that licenses or forbids reading each
feature of the front, and it has to be conditioned on the ensemble rather than
pooled.**

**Pooled over all held-out runs:**

| quantity | value |
|---|---|
| correlation, predicted against observed | r = 0.993, R² = 0.987 |
| median error in level | −0.52 % |
| pooled regression slope | 0.879 |

Read on its own, that slope says the emulator compresses the production range to
87.9 % of the true range. **That reading is wrong, and the way it fails is worth
reporting because it is a general trap in surrogate validation.**

**The pooled slope mixes two sources of variation.** Taken scenario by scenario:

| agricultural demand scenario | n | slope | median level error |
|---|---|---|---|
| area −15 % | 44 | **1.042** | −0.06 % |
| area −50 % | 31 | 1.004 | +2.31 % |
| no change | 41 | 0.900 | −2.62 % |
| **pooled** | **123** | **0.879** | −0.52 % |

Within each scenario the slope is close to one. The pooled value of 0.879 arises
because the three scenarios carry different level offsets, which the joint
regression converts into a slope. **The defect is a level offset conditional on
the demand scenario, not a compression of the response to production**, and the
pooled regression was measuring the design of the training set rather than a
property of the emulator.

**Why this changes what gets corrected.** A level offset cancels when policies
are compared inside one ensemble. The ensemble used by the search holds demand
fixed, so applying the pooled coefficient there would **inject between 45 and 143
person-days of bias** against a noise floor of ±63, which is more error than it
removes. The correction is retained for an ensemble that varies demand, with that
scenario's own coefficient.

**The band that applies to the fronts in §4.3 and §4.4**, measured on the 44
held-out runs sharing the search ensemble's demand scenario:

| quantity | value | in person-days |
|---|---|---|
| median level error | −0.06 % | ≈ 0 |
| slope | 1.042 | no compression |
| total dispersion | 1.10 % | ±65 |
| residual after removing the slope | 1.06 % | **±63** |

**This is tighter than the pooled figure and it is the one to quote**, because
the pooled band is inflated by scenarios the search never visits.

### 4.1.4 What this licenses on the employment axis

Converting the residual of the search ensemble to the units of the objective, at
2.268 person-days per short ton, the resolution is **±63 person-days per
policy**. Averaging over the twelve worlds cannot be assumed to reduce it by the
usual factor, since all twelve share one emulator and their errors are not
independent, so ±63 is treated as the working figure rather than a bound to be
divided.

**Read against that resolution:**

| feature of the front | size | verdict |
|---|---|---|
| the elbow, a slope change by a factor of 18 | hundreds of person-days | **resolved** |
| the flat arm beyond it, 19 person-days over 6 MUSD | 19 | **below the noise floor, not interpretable** |
| spurious desalination gradient over the front's capacity range | 35 | below the floor |
| the ε tolerance chosen for the search | 50 | just below the floor, so the search did not resolve distinctions it could not measure |

**The claim that the front's labour axis is compressed does not survive the
conditional analysis** and is not made. Within the search ensemble the slope is
1.042, so the axis is if anything very slightly stretched rather than narrowed.

### 4.1.5 A measured response to an input that cannot affect the output

The test defined in §2.1.6, and the one that found the correction coefficients
of §2.1.7.

Sweeping plant capacity from 10 to 70 L/s with the Agreement forced off,
production falls **1.74 % monotonically in 12 of 12 worlds**, while every water
variable moves the other way:

| quantity | change, 10 to 70 L/s |
|---|---|
| agricultural production | **−1.74 %** |
| agricultural extraction | +0.87 % |
| delivery to agriculture | +0.61 % |
| agricultural deficit | −2.28 % |
| actual evapotranspiration | −0.44 %, non-monotone |

**Production moves against the water, and its own physical driver barely moves at
all.** Evapotranspiration is the quantity from which the crop model computes
yield, so a yield response without an evapotranspiration response has no
mechanism inside the model.

**The structural argument of §2.1.5 is what makes this attributable to the
emulator.** Because the settlements' own wells are served first at their full
rule-based availability, desalination cannot displace groundwater pumping, and
because the plant draws seawater it never touches the aquifer. No channel exists.
The probable origin is the one already documented in this model for the
Agreement: the action was scheduled in the dry scenarios, so its indicator became
correlated with drought during training.

---

## 4.2 The system under the policy in force

Answers the question posed in §1.2. **One figure carries this section**: the
decree's own threshold marked inside a curve whose shape shows how much
conditionality is left unused.

- **The no-adaptation baseline as the left edge of the same sweep**, rather than
  as a separate panel, so the reader sees the current policy's distance from
  doing nothing on the same axis as its distance from doing better.
- **Response of the three metrics to the activation threshold**, swept from dry
  to wet.
- **Sensitivity to the SPI reference**, fixed against moving window. This is the
  only place moving-window results appear.
- **The headline result: the conditionality gap is 24.7 percentage points and the
  decree's rule captures 2.8 % of it.** The deficiency lies in the functional
  form of the trigger rather than in the observable it reads, which is exactly
  the distinction the sweep was built to separate, and which sets up the shape
  constraints of §4.5.

---

## 4.3 Trade-offs when both levers are searched jointly

First half of the question posed in §1.3.

- **The front**, and the version carrying robustness whiskers across the
  ensemble, so that the spread across worlds is visible rather than collapsed
  into the criterion.
- **Cost against labour**, which is the informative pair for the reason given in
  §2.1.3: value credits the compensation the Agreement pays and labour does not,
  so the two separate where production and labour would not.
- **The elbow, and what it costs.** 95 % of the deficit is removed by works
  alone. The last 5 % is what the Agreement is bought for, and its price in
  person-days is the trade-off the front exists to show.
- **Read against §4.1.4.** State explicitly which features of this front survive
  the measurement resolution and which do not, rather than leaving the reader to
  apply the caveat. The elbow survives. The flat arm does not.

---

## 4.4 What each lever actually does

Second half of the question posed in §1.3, and **the substantive claim the paper
announces in the introduction.** It comes before the audit because it is the
result, not the diagnostic.

- **The headline: the instrument designed as a drought response is used by the
  optimized policies as a permanent purchase rather than as a contingent one.**
  Quantified by how many decisions activate the Agreement, and by the finding
  that policies buy in essentially every decision period rather than in the dry
  ones. **The institutional design assumes contingency and the optimized
  behaviour does not deliver it.**
- **Implemented pathways under contrasting climates**: the year each plant step
  is committed, traced world by world, so the reader sees a pathway rather than a
  summary statistic.
- **The delivery-share table**, by source and by settlement.
- **Arquetypes at the ends of the front**: the extremes are fixed policies,
  buying always or never, and the axis between them is how much irrigation water
  to purchase. Saying this plainly prevents the front from being read as a
  continuum of adaptive strategies when most of it is not.
- **Lumpiness: 93 of 100 policies cannot request more than 40 L/s in any state**,
  because raising the request across one expansion step demands a larger
  excursion of the pre-activation than the network's reachable range allows.
  **Infrastructure granularity rather than the optimizer decides the capacity
  that gets built**, which is a result about the problem rather than about the
  method.
- **Why the seasonal structure matters here.** Trucked water is driven by summer
  population rather than by drought, and the policy state carries no seasonal
  term, so a policy that reads drought cannot distinguish the two. State this
  where the pathways are read, since it explains a purchase pattern that would
  otherwise look like a defect in the optimizer.

---

## 4.5 Policy audit

The protocol of §2.3, applied. **This is the contribution that does not depend on
the emulator being novel**, and it is the one to lead with if the literature
review shows that the surrogate itself is not.

- **The rule actually implemented, recovered by sweeping the state space**,
  rather than inferred from the policy's position on the front. A policy is a
  network, and its position on a front says nothing about what decision it takes
  in a given state.
- **Monotonicity in the drought index.** Without the shape constraint, **88 of
  100** Pareto policies purchase less irrigation water as drought deepens. The
  monotone envelope eliminates the violation in **100 of 100** at a cost of
  **5.22 %** of hypervolume, against **14.25 %** for repairing the weights
  directly. **The cheaper remedy is also the one that leaves the
  parameterization untouched**, which is the same result found on the emulator
  side: constrain the decision, not the representation.
- **Response to inputs that cannot physically affect the objective**, which is
  the test reported in §4.1.5.
- **Hidden-unit saturation. 163 of 400 units are saturated over more than half
  the state space**, with a median absolute bias of 2.32 against a median weight
  of 0.15. **The saturation originates in the biases rather than in the weights**,
  which means a large part of the parameterization is inert: those units return
  the same value whatever the state, so the effective policy is far smaller than
  its parameter count suggests.
- **Convergence.** At 1000 evaluations the final population remains as dispersed
  as random initialization, which is 20 generations for 42 weights. **Reporting
  the budget that failed, and not only the one adopted**, is what makes the choice
  of 8500 a measurement rather than a convention.

---

## Open items before this chapter can be written

- **§4.3 and §4.4 wait on the corrected run** with the four fixes, which closes
  24 December. The published front uses SPI12 for both levers, and the corrected
  one separates the indicators as §2.3 specifies, so the figures should be drawn
  from the corrected run.
- **Version B of the error band**, re-simulating Pareto policies in the coupled
  model rather than inferring the band from held-out runs. At 13.2 hours per
  policy across 12 worlds, a reduced design of 6 policies across 3 worlds is
  about 20 hours. **This is the measurement that would narrow the 26-to-91
  interval**, and it should be launched after the corrected run closes so the
  policies come from the corrected front.
- **The literature check for §1.4** before the claims attributed to those sources
  enter the manuscript.
