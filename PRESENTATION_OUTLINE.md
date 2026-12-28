# Presentation outline — 15 slides

**Adaptive water policies need fast models. Semi-arid basins need detailed ones.**
*Surrogate-based Direct Policy Search over a coupled WEAP–MODFLOW model*

Audience: scientific.

Structure:

| slides | part |
|---|---|
| 1–5 | **Introduction** — what DPS is, what it costs, and why semi-arid basins break the usual model choice |
| 6–9 | **The problem and the surrogate** — the basin, the design of experiments, the emulator, and how it is used |
| 10 | **Does it work?** — surrogate vs. original model |
| 11–15 | **The DPS** — structure, objectives, observational variables, results |

Numbers in **bold** are measured; items marked *(TBC)* still need to be filled in.
A glossary of recurring terms is at the end.

---

# Part 1 — Introduction (slides 1–5)

## Slide 1 — Title and the central tension

**Adaptive water policies need fast models. Semi-arid basins need detailed ones.**

Opening line — the thesis of the whole talk:

> Direct Policy Search requires hundreds of thousands of simulations. Models that
> properly represent a semi-arid aquifer deliver one simulation every few minutes. Both
> statements are true, and for years the field resolved the conflict by sacrificing the
> second one.

This talk is about not sacrificing it: what that costs, and what it buys.

---

## Slide 2 — What DPS is, and why adaptive beats static

- The classical formulation optimizes **a plan**: what to build and in which year. The
  result is optimal for the future that was assumed and arbitrary for any other.
- Direct Policy Search (DPS) optimizes **a function**: `action = π(observed state | θ)`.
  We are not searching for the plan; we are searching for the parameters `θ` of the rule
  that will *generate* the plan as conditions unfold.
- The policy is given a parametric form and its parameters are searched by a
  multi-objective evolutionary algorithm against simulated performance. The two standard
  forms in the literature are **RBF** policies and small neural networks; this work uses
  the latter.

> **RBF — Radial Basis Function policy.** The action is a weighted sum of bell-shaped
> kernels placed at points in the state space: each kernel "fires" when the observed
> state is close to its centre. The searchable parameters are the centres, the widths and
> the weights. It is the most common policy parameterization in the DPS literature
> (Giuliani, Quinn, Reed and co-authors). A neural network does the same job — map state
> to action through a flexible function — with a different basis.

- What it buys: **one policy serves many futures**, because it reacts. And the output is
  not a single decision but a **Pareto front of rules**, each with its own trade-off
  between objectives.
- What it costs: the policy must be simulated, many times, in many futures. That is where
  the problem starts.

*Suggested figure:* static plan vs. policy function, driven by the same climate series.

---

## Slide 3 — The arithmetic nobody escapes

**Three units, not one.** Keeping them apart is what makes the budget legible:

- **Policy evaluation** — one candidate policy receives its score. This is what the
  evolutionary algorithm counts as its **NFE**.
- **Horizon simulation** — one full run of the planning horizon in **one** world.
- A policy evaluation *contains* as many simulations as the ensemble has worlds.

> **NFE — Number of Function Evaluations.** The count of candidate solutions the
> evolutionary algorithm has scored so far. It is the standard budget unit for
> multi-objective evolutionary algorithms, because it is the only cost that does not
> depend on the implementation: `NFE = population × generations`. Convergence is reported
> against NFE, not against wall-clock time.

```
policy evaluations   =  population × generations × seeds
horizon simulations  =  policy evaluations × worlds
```

With this study's numbers:

| | |
|---|---|
| population | 100 |
| generations | 40 |
| NFE per seed | **4,000** |
| seeds | 5 |
| **policy evaluations** | **20,000** |
| ensemble worlds | 12 |
| **horizon simulations** | **240,000** |

Each of those 240,000 is a complete 2,392-week run, 2014 to 2060.

**Measured with the surrogate:** ~40 s per policy evaluation on one core, i.e. about
3.3 s per simulation — 222 core-hours, which with the 5 seeds in parallel becomes
**~44 h wall-clock**.

**With the physical model:** at *T* minutes per coupled run, the same experiment takes
240,000 × *T* minutes of core time. At 1 min/run that is 5.5 months; at 5 min/run,
2.3 years. *(TBC — insert the measured WEAP–MODFLOW runtime and the slide closes.)*

**A structural requirement, not just a volume one:** DPS does not run the series and then
decide. It **interleaves decision and simulation**, so the model must be able to stop,
accept injected actions, and continue from its own state. Even a fast physical model
would still need that capability built.

> Take-away: the multiplier that kills is not the number of policies — it is the
> **worlds**. Moving from one deterministic future to a 12-world ensemble costs a factor
> of 12 on an already large budget, and it is exactly the price of being able to speak
> about robustness at all.

---

## Slide 4 — The models DPS usually runs on, and what they omit

- The DPS literature was built on deliberately simple models: single-reservoir mass
  balance, linear reservoir networks, the analytic lake-pollution problem, and conceptual
  rainfall–runoff models of the **HBV family**.

> **HBV family.** HBV (*Hydrologiska Byråns Vattenbalansavdelning*, the Swedish
> hydrological bureau that published it in 1976) is the archetype of the **conceptual,
> lumped** rainfall–runoff model: the catchment is represented as a handful of connected
> storage buckets — snow, soil moisture, an upper and a lower groundwater zone — governed
> by roughly ten to fifteen calibrated parameters. "Family" refers to the many derivatives
> built on that same idea. They run in milliseconds and reproduce the outlet hydrograph
> well, which is exactly why DPS adopted them — but they have **no spatial structure and
> no physics inside the buckets**.

- That choice is internally consistent: those models deliver **storage and release**,
  which is what a reservoir operating policy needs to observe and to decide.
- What they do not deliver:
  - distributed hydraulic heads, hence nothing about **where** the aquifer is drawn down;
  - lateral flows between aquifers and towards the sea;
  - **seawater intrusion**, which is an irreversible state;
  - pumping cost, which depends on depth to water and is therefore **an output of the
    groundwater model**;
  - irrigation return flows and crop water stress, i.e. inter-sectoral competition.
- As long as the system is "one reservoir and one demand", omitting all of this is
  legitimate.

---

## Slide 5 — Semi-arid basins: the aquifer *is* the state variable

This slide carries the justification for the whole talk. Four reasons, not one:

1. **The aquifer is the regulating storage.** Where there is no significant surface
   reservoir, the system's inter-annual memory lives underground. A policy that does not
   observe the aquifer is not observing the state of the system.
2. **The memory is decadal, not seasonal.** A drawdown caused by over-abstraction
   recovers over timescales far longer than the decision cycle, so decisions are not
   independent across periods — which is precisely what an adaptive policy must manage.
3. **There is physical irreversibility.** Seawater intrusion into a coastal aquifer does
   not undo itself when pumping stops. A model that cannot represent it cannot evaluate
   the risk that most constrains the decision.
4. **Cost is an output of the groundwater model.** Pumping cost scales with depth to
   water. Without heads, the economic objective becomes an exogenous assumption instead
   of a result — and the economic objective is usually the one that decides.

Plus a coupling argument: agriculture and drinking water **abstract from the same
aquifer**, so the inter-sectoral trade-off is not a constraint one imposes but a
consequence the model computes.

**What a coupled model delivers:** WEAP allocates water across demands with priorities,
losses and alternative sources; MODFLOW delivers distributed heads, inter-aquifer flows,
drains and recharge; SWI2 delivers the position of the fresh/salt interface; MaBIA
delivers irrigation demand and crop production under stress. At a weekly step the product
is **318 groundwater and 117 surface** state variables per week.

**The price:** minutes to hours per run, and it is not interruptible in the sense DPS
requires.

> We have exactly the model the problem requires, and exactly the model the method cannot
> use. The rest of the talk is how to have both.

---

# Part 2 — The problem and the surrogate (slides 6–9)

## Slide 6 — The problem: Quilimarí

- Semi-arid basin in central Chile. **8 towns** on small rural water systems, avocado
  orchards under drip and micro-sprinkler irrigation, **9 aquifer sectors**, and a coastal
  aquifer under active saline intrusion.
- Both sectors abstract from the same aquifers. Towns have supply priority; agriculture
  absorbs the residual.
- **Four candidate instruments**, deliberately heterogeneous in cost and in kind:

| instrument | capacity | capital cost | lead time |
|---|---|---|---|
| coastal desalination plant | 0.10 m³/s | 5,000 M CLP | 2 years |
| full desalination plant | 0.30 m³/s | 12,000 M CLP | 3 years |
| new coastal well (5 km) | 0.12 m³/s | 1,500 M CLP | 1 year |
| **reallocation agreement** | 0.025 m³/s per town | **none** — administrative | immediate |

- **The decision is not *what* to build but *when*, and under what observed condition.**
  Construction is irreversible; operation is reversible.
- The policy currently in force is a **scarcity decree**: triggered once the deficit has
  already occurred, valid for 26 weeks, renewable.
- Horizon 2027–2060, weekly step.

> This is an adaptive policy problem, not a sizing problem — and the state that drives it
> is underground.

---

## Slide 7 — Recreating the system as a surrogate: what has to be preserved

Not every well-fitted emulator can serve a DPS. The requirements are specific, and this
list is itself a contribution:

1. **Interruptible and injectable** — it must accept actions mid-trajectory and continue
   from its own state. Without this, adaptive policies cannot be evaluated at all.
2. **Recursive in the slow state** — if the aquifer has decadal memory, the emulator must
   feed that state back rather than predict each week independently.
3. **Mass-closed** — the water balance must be *imposed*, because a free emulator violates
   it and the residual lands on the cost objective.
4. **Error characterized at the objective level, not the variable level** — a good average
   fit over hundreds of variables says nothing about the error in the quantity the
   optimizer actually compares.
5. **Error uncorrelated with the decision** — if cost error grows with the number of works
   built, the optimizer learns not to build, and that behaviour reads as a result when it
   is an artefact. This is the criterion least often checked.
6. **Validated where the optimizer goes**, not where it was sampled.

**And the honest cost of emulation, stated before the results:** fidelity is not uniform
across variables (good for states that integrate over time, poor for intermittent fluxes),
and not uniform across objectives either; the optimizer extrapolates beyond the design of
experiments; recursion propagates error; and every correction applied to the emulator is a
**new assumption**, not a neutral improvement.

---

## Slide 8 — Building it: design of experiments and architecture

**The evidence.** The physical model is run over a designed sample of **900+ runs**
spanning climate × demand × action combinations, producing a weekly archive of all state
variables.

**The emulator.**
- Recursive cascade MLP, hidden width 512, **1,799,091 trainable parameters**.
- **523 inputs** (forcing plus the groundwater lag columns) → **318 groundwater + 117
  surface** outputs.
- The **cascade** separates 6 drivers (stage 1) from 111 allocation variables (stage 2):
  physical state first, then who gets the water.
- **380 feedback mappings** carry groundwater state from one step to the next — this is
  what implements requirement 2.
- Split **by run**, not by time: **826 training / 123 test runs**, so the test set is
  made of futures the network never saw. Validation loss **0.0347**.

**One design decision worth explaining:** the salinity factor was **removed from the
training targets** because it is a deterministic function of the simulated interface
position and well geometry. It is reconstructed afterwards. The network is not asked to
learn an identity it can be handed.

---

## Slide 9 — Using it: two networks, not one

- The **emulator**: ~1.8 M parameters, gradient-trained, **frozen** throughout the
  optimization. It predicts the system.
- The **policy network**: 25 to 214 parameters, **never trained by gradient**; its weights
  *are* the evolutionary algorithm's search space. It decides.

Treating these two as the same thing is the most frequent misunderstanding when this work
is presented, so the slide is worth spending.

The rollout loop:

> state → policy network → continuous outputs → threshold → irreversibility constraint →
> actions injected into the input series → emulator advances to the next decision window →
> new state

Two points to emphasize:

- The policy is **not evaluated on an already-completed series**. Decision and simulation
  are interleaved, which is what requirement 1 exists for.
- **Irreversibility is imposed structurally** — construction is cumulative, operation is
  reversible — rather than asked of the network as something to learn.

*Suggested figure:* the loop with the two networks in different colours, and the injection
point marked.

---

# Part 3 — Does it work? (slide 10)

## Slide 10 — Surrogate vs. original model

**The design decision that makes this work: we do not emulate everything.** The network
carries the aquifer; the supply balance is solved deterministically on top of it.

### What the network learns: aquifer state

Median KGE by family, free rollout over the test split:

| family | n | KGE |
|---|---|---|
| storage per aquifer | 9 | **0.968** |
| depth to water table | 222 | **0.951** |
| drains | 9 | 0.950 |
| lateral recharge | 9 | 0.946 |
| inter-aquifer flow | 13 | 0.925 |
| irrigation return flow | 8 | 0.890 |
| saline interface (Z) | 8 | 0.750 |
| areal recharge | 9 | 0.713 |

> One line: the network reproduces the states that **integrate over time**. Depth to water
> table — the variable everything downstream consumes — holds 0.951 median and 0.613 at
> the 10th percentile across 222 piezometric points.

### What the network does *not* do: allocate water

Dispatch is not predicted, it is **solved**. Demand is an input, not a prediction. Each
source's physical availability is computed from the water table the network predicts
(`q × PumpFactor × (1 − SalinityFactor)`), the dispatch order is read out of the reference
model, and the balance is **closed by construction**:

```
demand / (1 − losses)  =  Σ sources  +  deficit
```

This removes the whole surface-flux family from the error budget — precisely the family a
network reproduces badly. Validated source by source over the 949 runs of the full
training set, cumulative 2027–2060:

| source | runs | reference (Mm³) | closure (Mm³) | ratio | median err |
|---|---|---|---|---|---|
| own wells | 949 | 32.44 | 31.81 | 0.979 | 2.5 % |
| tanker trucks | 938 | 33.33 | 31.68 | 0.962 | 3.8 % |
| desalination | 651 | 21.39 | 19.90 | 0.956 | 5.0 % |
| **total served** | 949 | **81.95** | **78.82** | **0.962** | **3.9 %** |

### The residual of the final model

Out of sample, **123 test runs never seen in training**, with the h512 emulator and the
deterministic closure — the exact configuration the DPS runs. Median absolute relative
error against the full WEAP–MODFLOW–SWI2–MaBIA chain:

| objective | median error |
|---|---|
| J6 coastal salinity | **0.4 %** |
| J1 aquifer storage | **0.6 %** |
| J3 agricultural value | 2.6 % |
| J4 supply cost | 3.9 % |
| J2 drinking-water deficit | 5.4 % |
| J52 worst year | 5.8 % |
| J51 weeks in failure | 9.3 % |

Rollout: **1.6 s** for 33 years of weekly decisions.

**Two things to say out loud, not hide:**

1. **The deficit objectives are the weakest, and the cause is not the network.** The
   closure underestimates deficit by ~5 % — measured directly against the realized
   `k = (net + unmet)/D` in the reference model. It is a *uniform* bias across policies, so
   it does not reorder the front, but the absolute values carry it.
2. **Replacing fixed-preference allocation with a solved balance is a modelling
   assumption**, not a correction. It represents an operator who dispatches by cost and
   availability. Any policy re-simulated in the reference model must be configured to
   match, or the numbers will not line up.

---

# Part 4 — The DPS (slides 11–15)

## Slide 11 — The DPS structure

**The search.** NSGA-II over the policy network's weights. Multi-seed, with convergence
reported against NFE and cross-seed variation (**CV 0.3 %** across 5 seeds on the full
front).

**The worlds.** Every policy is simulated across the whole ensemble: **12 climate worlds**
— 8 GCM realizations (130 to 234 mm/yr) plus **4 synthetic decade-long droughts**.
Population growth and irrigated area are held fixed so the uncertainty axis is climate
alone.

> Ensemble design criterion, transferable beyond this case: covering the range of **means**
> is not enough — the range of **persistence** must be covered too. None of the 8 GCM
> realizations contains a sustained severe drought (their worst decade is 61–85 % of their
> own mean; the synthetic ones drop to 18–48 %). *A drought index cannot demonstrate its
> value in worlds where there are no severe droughts to detect* — without them, the
> conclusion would be about the ensemble, not about the basin.

**The robustness metric.** `mean + λ × bad-side dispersion` across worlds, with the sign
flip applied *before* aggregation so the penalized tail is always the same one.
Recommendation worth stating: **report what fraction of the optimized value the risk term
contributes**, because if it is small the search is ranking by the mean regardless of what
the metric is called.

**The iterative loop**, which is the answer to the extrapolation problem:

> physical model runs the design of experiments → emulator trained → DPS searches → front
> policies **exported as physical-model runs** → re-simulated → fed back into training →
> search again

Each iteration moves the emulator's domain of validity towards where the optimizer is
actually working. The 49-run validation on slide 10 **is** the product of this loop — those
are proposed policies, not samples of the original design.

---

## Slide 12 — The objectives

Seven computed, **five optimized**, three plotted.

| J | what it measures | sense |
|---|---|---|
| J1 | **minimum** aggregate aquifer storage over the horizon — penalizes the worst moment, not the average | max |
| J2 | cumulative unmet drinking-water demand | min |
| J3 | NPV at 10 % of avocado production | max |
| J4 | NPV of supply cost: operating cost of every link reaching a town, plus capital cost of whatever the policy builds | min |
| J51 | mean **across towns** of the weeks that town is in failure (unmet > 10 % of its demand) | min |
| J52 | worst year: annual basin deficit / annual demand | min |
| J6 | mean salinity of the 8 coastal wells in the intruded aquifer | min |

**Two methodological points worth making to this audience:**

- **J1 and J6 were removed from the optimization** and reported as diagnostics: they vary
  by 2.4 % and 0.2 % across the front, i.e. they are not trade-offs. Keeping them only
  raised the dimension — with 6 objectives, **428 of 600 solutions were non-dominated by
  the geometric effect of dimensionality alone**.
- **The original failure metric had to be split.** A single counter of weeks in which
  basin-wide deficit exceeded a threshold saturated at 93–96 % of the horizon and could
  not distinguish policies. J51 measures **chronicity** without being dominated by the
  worst-served town; J52 measures **extreme severity**, which is what a utility actually
  decides on.

---

## Slide 13 — The question, the observational variables, and the threshold sweep

> **Given the detailed level of information, what can we learn about the policies and
> observational variables?**

Unpacked into three:

1. What **form** does a good policy take? Is it a threshold, as real instruments assume,
   or something a threshold cannot express?
2. What must it **observe** — and does the *definition* of what it observes matter as much
   as the choice of variable?
3. How much of the performance comes from the **information** available, and how much from
   the **functional form** it is allowed to take? These two are routinely treated as one.

**The ten observational variables the coupled model makes available.** All dimensionless
and on the same scale, so a groundwater signal and a climate signal are directly
comparable:

| group | variables |
|---|---|
| climate | `spi_12`, `spi_24` — standardised precipitation over 52 and 104 weeks |
| aquifer state *(only a coupled model delivers this)* | `sgi_1` headwaters, `sgi_2` mid-basin, `sgi_3` coast — standardised groundwater level |
| service state | `ap_unmet_frac` unmet drinking water, `truck_frac` share supplied by tanker |
| portfolio state | `built_*` — which of the three works already exist (irreversible) |

### The instrument in force, swept

The decree rule is: **trigger when SPI12 stays below a threshold for 26 consecutive
weeks**. We enumerated it over 52 thresholds from −2.50 to 0.00, on the 12-world ensemble.

| threshold | unmet water (hm³) | cost (e9 CLP) | agricultural value (e9) | weeks in failure |
|---|---|---|---|---|
| −2.50 | 16.15 | 90.4 | 51.0 | 365.8 |
| **−1.04 — in force** | **14.15** | **79.4** | **47.0** | **298.5** |
| 0.00 | 11.45 | 66.9 | 44.0 | 214.5 |

**All 52 cells are mutually non-dominated.** There is no "best" threshold: the parameter is
a pure trade-off dial that moves damage between the city and agriculture, monotonically.

From the threshold in force toward zero: **−19.1 % unmet water, −15.7 % cost, −28.1 % weeks
in failure, for −6.4 % of agricultural value.** The instrument currently in force sits
mid-slope, not at any distinguished point.

> This is already an answer worth stating: a decree parameter chosen on hydrological
> convention lands somewhere arbitrary on a trade-off that nobody had drawn.

---

## Slide 14 — Results I: letting the index learn the new climate is what breaks it

**The experiment.** The same rule, the same 52 thresholds, the same ensemble — changing
only **how the index is standardised**:

- **Fixed reference** — the gamma distribution is fitted once on the historical record
  (1989–2020, 31 water years, 223.2 mm/yr) and never updated.
- **Moving reference** — the gamma is re-fitted every 10 years on the preceding 30, so the
  index is always standardised against the recent past.

Everything else is identical. This is the choice a real agency makes when it decides
whether to "update the normals".

**The result**, cell by cell across all 52 thresholds:

| objective | median change, moving vs. fixed | moving is better in |
|---|---|---|
| supply cost | **+2.0 %** | **0 of 52 cells** |
| unmet drinking water | +3.9 % | 5 of 52 |
| weeks in failure per town | +7.2 % | 5 of 52 |
| worst year | +5.0 % | 8 of 52 |
| agricultural value | +1.6 % *(in its favour)* | 51 of 52 |
| aquifer storage | +0.02 % *(no effect)* | — |

And it is not only worse on average — it is **less predictable**. At the threshold in
force, the spread between the best and the worst of the 12 worlds:

| | fixed reference | moving reference |
|---|---|---|
| unmet water | 12.84 – 14.40 hm³ — **11 % of the mean** | 12.82 – 15.37 hm³ — **18 %** |
| supply cost | 71.62 – 81.56 e9 — 13 % | 72.52 – 83.62 e9 — 14 % |

The worst world gets worse while the best stays put: the moving reference does not shift
the distribution, it **stretches its upper tail**.

**The mechanism.** In a drying climate, re-standardising against the recent past means the
reference mean drifts down with the climate itself. A dry decade stops registering as
anomalous: the index returns to the centre of its own distribution and the trigger does not
fire. **The rule loses sensitivity exactly when it is needed most.**

Agricultural value is 1.6 % *higher* under the moving reference for the same reason — the
reallocation agreement activates less often, so less water is taken from agriculture. That
is the symptom, not a benefit: the mechanism that spares the orchards is the one that
leaves the towns unprotected.

**Why this travels beyond this basin.** Supply cost is worse in **52 of 52 cells** — there
is no threshold at which the adaptive definition pays off. This is the shifting-baseline
problem measured end to end on a coupled system, and it is an argument about *observational
variables*, not about policy form: a drought index defined over a moving window quietly
normalises away the signal it exists to detect. Any adaptive trigger built on a
re-standardised index inherits this.

> One line for the slide: **letting the index learn the new climate is what breaks it.**

---

## Slide 15 — Results II: form beats threshold, with identical information

Same information on both sides. The enumerated rule and the policy network see **exactly
the same inputs** — `spi_12` plus the built-portfolio flags — and differ only in the
functional form they are allowed to take.

| portfolio variant | network state → levers | non-dominated network policies | rule cells | rule cells dominated | network policies dominated |
|---|---|---|---|---|---|
| agreement only | 1 → 1 | 174 | 93 | **93** | **0** |
| + coastal desalination | 2 → 2 | 143 | 29 | **29** | **0** |
| + full desalination | 2 → 2 | 175 | 18 | **18** | **0** |
| + coastal well | 2 → 2 | 105 | 47 | **47** | **0** |
| all four | 4 → 4 | 78 | 93 | **93** | **0** |

**100 % dominance across all five variants, zero reverse dominance.** 5 seeds each,
robustness metric `mean + 1.4 × semideviation` over the 12 worlds in every case.

Two design choices worth defending when asked:

- The reference rule was **exhaustively enumerated, not optimised**, so this compares
  points on one surface against a search — not two searches with different convergence.
  It is the conservative direction: the rule is given its best possible cell.
- With few inputs the learned policy can be **read exactly** — evaluate the network over a
  fine grid of the index and read where it crosses the decision boundary. What comes out is
  the true rule, not an estimated equivalent. Every rule is reported with its **empirical
  activation frequency**, because a very loose threshold looks like a condition and is in
  practice "always".

**Supporting result: the portfolio ladder is ordered but not nested.** Cross-dominance in
3-D among the five variants' own fronts (cell = how many of the column's policies the row
dominates):

| dominates ↓ \ dominated → | agreement | + well | + coastal | + full | all four |
|---|---|---|---|---|---|
| agreement only | — | 0/105 | 0/143 | 0/175 | 0/78 |
| + 5 km well | 174/174 | — | 0/143 | 0/175 | 0/78 |
| + coastal desal | 174/174 | 105/105 | — | 0/175 | 0/78 |
| + full desal | 174/174 | 105/105 | **3/143** | — | 0/78 |
| all four | 174/174 | 105/105 | 143/143 | **160/175** | — |

The ordering is strict for the first three rungs, but **full desalination barely dominates
the coastal plant (3 of 143)** despite being the larger work, and the four-action portfolio
leaves **15 of 175** full-desalination policies undominated. Adding capacity is not free:
the big plant buys volume and loses the flexibility of a small one. That is the argument
for portfolios rather than a single sizing decision.

> Answer to question 3 on slide 13: what wins is not more information — it is being allowed
> a functional form the decree cannot express.

**Closing, tying back to slide 1:**

> The coupled model was not a luxury — it is what let us ask whether the *definition* of a
> drought index changes the outcome, and find that it does, in 52 of 52 cases. The emulator
> is what let us ask it hundreds of thousands of times.

**One further result, if there is room for a slide 16 — where climate risk actually lands:**

| | minimum storage | urban deficit | agricultural value |
|---|---|---|---|
| 8 GCM worlds | 34.4 – 39.3 hm³ | 12.97 – 14.40 hm³ | 52.1 e9 avg |
| 4 severe droughts | **32.2 – 35.0 hm³** | 12.84 – 13.63 hm³ | **48.8 e9 avg** |

The droughts do hit — minimum storage falls to a range that barely overlaps the GCM range,
and agricultural production drops — but the hit **does not reach drinking water**: the worst
urban deficit among the 12 worlds occurs in a GCM world and the best in a drought world.
Risk is transferred to the aquifer and to agriculture. Consistently, the risk term
contributes 2–3 % of the aggregate in the urban objectives and 8–9 % in the agricultural and
failure objectives.

---

## Glossary

| term | meaning |
|---|---|
| **DPS** | Direct Policy Search — optimize the parameters of a policy *function*, not a fixed plan |
| **RBF** | Radial Basis Function — policy form in which the action is a weighted sum of bell-shaped kernels centred in state space; searchable parameters are centres, widths and weights |
| **NFE** | Number of Function Evaluations — candidate solutions scored by the evolutionary algorithm; `NFE = population × generations`, the standard budget unit for MOEAs |
| **MOEA** | Multi-Objective Evolutionary Algorithm (here, NSGA-II) |
| **HBV family** | Conceptual lumped rainfall–runoff models descended from HBV (Swedish hydrological bureau, 1976): the catchment as a few connected storage buckets with ~10–15 calibrated parameters; fast, no spatial structure |
| **SOW** | State Of the World — one fully specified future in the ensemble |
| **KGE** | Kling–Gupta Efficiency — goodness-of-fit score combining correlation, bias and variability; 1 is perfect |
| **NPV** | Net Present Value (discounted at 10 %, base year 2027) |
| **SWI2** | MODFLOW's Seawater Intrusion package — tracks the fresh/salt interface |
| **MaBIA** | WEAP's crop water-balance and yield module |

*Note on wording:* in the earlier draft slide 9 used "conflating the two", i.e. **treating
two distinct things as if they were one**. Replaced above with plain phrasing.

---

## Practical notes for turning this into a deck

- Slide 15 is the heaviest: it carries the dominance table, the two design defences and the
  closing. The climate-risk block at its end is written to be lifted out into a slide 16
  if there is room — it is a separate finding, not support for the dominance result.
- Figures that already exist and belong on these slides: `fig_decreto_curvas_sow12.png`
  (slide 13, the sweep), `fig_decreto_frente_sow12.png` and `fig_variabilidad_sow12.png`
  (slide 14, fixed vs moving and the 12 worlds inside each point),
  `fig_casos_acuerdo_sow12.png` (slide 15).
- Still missing and cheap to produce: the **decision-curve figure** for the four-lever
  policy (eight curves, one per built-portfolio combination), which is the visual proof
  that the network's rule is readable — slide 15's second design defence; and the
  **worst-case / CVaR check** over the already-saved per-scenario matrices, which shields
  the climate-risk block against the obvious reviewer question.
- *(TBC)* the measured WEAP–MODFLOW runtime, for slide 3.
