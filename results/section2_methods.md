# 2. Methods

Extended bullets. Revised December 2026.

---

## 2.1 Integrated model and generation of the training data

### 2.1.1 The coupled model and what was moved out of it

The WEAP/MABIA/SWI2 model of Poblete et al. (2025), with the modifications
introduced here: well-level factors (pumping, salinity, pumping cost) computed
outside WEAP, per-settlement loss rates, and revised agricultural-labour
coefficients.

The boundary has to be declared explicitly, because everything that follows
depends on it: what stays inside the coupled model, what is computed outside it,
and with which parameters. The rules are evaluated with the values dumped
programmatically from the WEAP tree itself, which give a per-well transition
depth of 0 to 6 m and a per-well utilization threshold of 0.5 to 0.8. They are
not evaluated with the spreadsheet values, which disagreed by up to 28 m in
where the pumping ramp bottoms out. Three deliberate corrections of the port
against the model's own expression are also recorded: the salinity term enters
as `1 − sqrt(SF)`, it uses the previous timestep's factor, and it begins at
TS < 4.

One WEAP run of the 46-year horizon costs about 66 to 70 minutes. The emulator
reproduces the same trajectory in 1 to 2 seconds, a factor of roughly 2200. That
ratio is the quantitative premise of the entire approach, because it is what
makes a search over thousands of candidate policies possible at all.

### 2.1.2 Experimental design behind the training set

**The design space.** Four binary actions, each with an activation year drawn
from 9 values spanning 2027 to 2048 and a deactivation year drawn from 10 values
including "never". Five GCMs crossed with 2 SSPs. Six agricultural-demand
scenarios ranging from −50 % to +30 % irrigated area. Three population growth
rates. An imposed drought with continuous severity, 4 durations and 5 start
years. Enumerating that space is of order 10⁶ cells, and at 66 to 70 minutes per
run a full factorial is not merely impractical but off by four orders of
magnitude from any feasible budget. The training set is therefore sampled.

**1036 runs in four layers**, each answering a different question:

| layer | n | what it answers |
|---|---|---|
| Factorial with no actions | 72 | the unperturbed response surface, climate against demand |
| One-action diagnostics | 208 | each action's marginal effect, and timing sensitivity (160 of the 208 vary only the years) |
| Combinatorial sampling | 571 | where actions coexist, which is where the policy search operates |
| Adaptive refinement | 182 | policies proposed by the optimizer, re-simulated in the full model and returned to training |

**How the combinatorial layer is drawn.** For each of the 500 runs of the main
sub-block, the number of simultaneous actions is drawn uniformly from one to
four, and then that many of the four actions are drawn without replacement. Each
chosen action receives an activation year from the 8-value grid and a
deactivation year conditioned on it. The context of the run, meaning the
GCM/SSP pair out of 8 combinations, the population growth rate and the
agricultural demand scenario, is drawn independently and uniformly. **40 % of the
runs carry an imposed extreme drought**, with severity drawn continuously from
0.70 to 0.95, a duration from the four-value set and a start year from the
five-value set. A further 71 runs extend the same scheme into the agricultural
expansion scenarios.

**Each dimension is drawn independently and with replacement**, so the design
carries no stratification guarantee and the coverage it achieves is verified
rather than assumed. The verification is below. Stratification would add little
here in any case, because most dimensions are categorical and the action subset
is itself drawn at random, which is the configuration in which stratified and
independent sampling converge.

**Coverage achieved, verified over the 500 runs:**

| dimension | levels | expected per level | observed |
|---|---|---|---|
| Number of simultaneous actions | 4 | 125 | 136, 120, 124, 120 |
| GCM and SSP pair | 8 | 62.5 | all 8 represented |
| GCM | 5 | see note | 127, 122, 111, 71, 69 |
| Agricultural demand scenario | 3 | 167 | 187, 157, 156 |
| Population growth rate | 3 | 167 | 188, 165, 147 |

The action count sits within one standard deviation of its expectation, which is
9.7 for independent uniform draws of this size. **The uneven GCM column is by
construction rather than by chance**, since the draw is uniform over the eight
climate pairs and three of the five models enter in two SSP pairs while two enter
in one, giving expectations of 125 and 62.5 respectively.

**The coverage gap that this exposes, and which constrains §4.1:** the
action-stratified evaluation of *surface* variables rests on a single run for the
full desalination plant. Groundwater coverage across action regimes is adequate.
Surface coverage under that one action is not, and no amount of post-hoc
weighting repairs a stratum of size one.

**Why the refinement layer is a sampling stage and not a check.** Re-simulating
points of the Pareto front in the full model returns them to training, so the
design is adaptive: the regions the optimizer finds attractive are the regions
that get resampled. `dps_proposal_iter1` has the highest action density of the
whole catalogue, with a mean of 2.84 simultaneous actions and 11 runs having all
four active, which is denser than anything the random layer produces.

**The train and test split is by run and never by timestep**, stratified by
block, with combinatorial runs held out. Splitting by timestep would let the same
run appear on both sides, so the test error would measure interpolation within a
trajectory the network has already seen rather than generalization to an unseen
one. Holding out combinatorial runs is what makes the test set informative about
the region where the policy search operates, since that is the only layer where
actions coexist. **825 train and 122 test.**

### 2.1.3 Performance metrics

Unmet drinking-water demand, water-supply cost, agricultural labour,
agricultural value, and the share of trucked water. These are the quantities an
integrated model of this kind can produce and a reduced one cannot, and the
evaluation of the policy currently in force (§2.2) scores that policy on the same
list. They later become the search objectives without redefinition.

One relation must be stated rather than left for a reader to find. **Labour is
physical production times a constant employment coefficient of 2.268 person-days
per short ton, so labour and production are the same information up to scale.**
The informative pair is agricultural value against labour, and the two separate
for a specific reason: value credits the compensation that the Agreement pays to
the landholder, and labour does not. Measured, the Agreement costs 14.7 % of
person-days against 0.4 % of value. Plotting production and labour as two axes
would be plotting one quantity twice.

### 2.1.4 What the network learns

Recursive two-step training, the groundwater state first and then the full
state, with lag windows, normalization and choice of targets. **Memory is
carried by the autoregressive groundwater state, which is propagated step by
step and fed back as input.** That is what replaces the recurrent cell of the
earlier LSTM formulation.

**435 outputs in seven families:**

| family | n | what it feeds downstream |
|---|---|---|
| Groundwater state | 318 | storage, drains, recharge, inter-SHAC flows, extraction, lateral recharge, return flows |
| `WF_Zvalue` (SWI2 interface) | 8 | input to the salinity rule |
| Avocado production | 12 | 6 sub-basins by 2 irrigation methods, the basis of agricultural value and labour |
| Potable transmission links | 34 | includes the 8 own-well links, which are recomputed by rule |
| Unmet demand | 14 | potable 8 and agricultural 6. Unmet drinking-water demand is read from here |
| River flows | 9 | surface availability |
| Actual and potential ET | 12 | the physical driver from which MABIA computes yield |

**One output is learned and then deliberately discarded.** The network predicts
the own-well pumping of each settlement, and the deterministic closure
overwrites that prediction with the rule recomputed from the predicted head. The
prediction is not wasted, because it enters the loss and shares representation
with the rest of the surface head, so it acts as an auxiliary target. No
objective consumes it. **The rule is preferred over the learned link because the
rule is exact given the head, whereas the link stacks the error of the surface
head on top of the error of the groundwater head.**

### 2.1.5 What the WEAP rules compute afterwards

The network predicts only smooth state. Every operator with a corner solution,
meaning one whose output sits at a bound in some states and at an interior value
in others, is applied afterwards as an exact function of the predicted state.
**The network is therefore never asked to learn a break, which is the class of
function it represents worst.** This answers the question of threshold behaviour
by construction rather than by a goodness-of-fit statistic, which is the
stronger form of the answer: a series-wide KGE averages over the few timesteps
where a threshold actually binds, so it cannot certify them either way.

**The chain, in order of application:**

1. **The requirement, from per-settlement conduction losses.** Each settlement's
   requirement is its net demand divided by one minus the loss rate of its demand
   node, `D / (1 − LossRate)`, and each supply link is written with its inflow
   rather than its delivery, `delivered / (1 − LossFromSystem_link)`. Checked
   against WEAP's own outputs, `(supply + deficit) / demand` equals exactly
   `1 / (1 − LossRate)` in all eight settlements, which is 1.4286 at a 30 % loss
   rate and 2.0 at Pichidangui at 50 %. **No fitted constant enters anywhere in
   this step.**
2. **The pumping ramp**, `clip((D − dtw)/(D·U), 0, 1)`, evaluated per well from
   the predicted head, with WEAP's own per-well depth and utilization threshold.
3. **The salinity factor**, computed from the predicted SWI2 interface, entering
   as `1 − sqrt(SF)` and taken from the previous timestep, as the model's own
   expression does.
4. **Delivery and allocation.** Each settlement's own wells are served first, at
   the availability the ramp and the salinity factor allow, which is
   `min(requirement, Σ_wells q × pf × (1 − sqrt(SF)))`. Only the remainder is
   then distributed over the shared pools, by merit order and simultaneous
   proration, across the coastal well, desalination, the Agreement and trucked
   water. **The closure therefore writes five source columns rather than four,
   the four shared pools plus the own-well column.**
5. **Costs**, computed from the resulting allocation at the per-source tariffs,
   with no calibration factor applied on top.

**Why there is no fitted constant in the chain, which is a change from an earlier
version of this work.** An earlier closure imposed the identity
`supply + deficit = k · demand` using a single coefficient fitted across runs,
with k equal to 1.7083. That constant was a conflation of two different things:
the loss factor of the demand node, and the additional inflow required by links
that themselves lose water. The second term depends on which source the water
comes from, and therefore on the policy. **A constant fitted across runs that
absorbs a policy-dependent effect biases the comparison between policies, which
is the class of error that does not cancel when policies are ranked against each
other.** The per-settlement loss rates reproduce the identity exactly and carry
no fitted parameter, so the closure needs neither that coefficient nor the cost
calibration table that the earlier version applied after it. Both are inactive
in the configuration reported here, and the closure's own supply bias is 0.961
out of sample, against 1.17 to 2.07 for the earlier cascade depending on how many
works the policy builds.

**Two consequences worth stating explicitly:**

- The rules are applied after the network rather than as a restriction on it, so
  its representational capacity is untouched. The objection raised in the
  literature against hard-constraint layers, that they can reduce expressiveness,
  does not apply to a correction applied downstream.
- Because the ramp is linear, an error of ε metres in predicted head propagates
  to the pumping factor at the constant rate `1/(D·U)`, without amplification as
  the well dries. A step rule would make the same error worth the well's entire
  delivery. **The remaining precision question is therefore the head error in
  metres over the range where the ramp operates, not the aggregate KGE.**

**A structural consequence of the merit order.** Because own wells are served
first at their full rule-based availability, which depends only on head and
salinity, **expanding desalination capacity cannot reduce own-well pumping. This
holds by construction rather than approximately**, since desalination only fills
what remains after the wells have delivered. The plant also draws seawater and
never touches the aquifer. There is therefore no channel, direct or indirect, by
which desalination capacity can affect agricultural production in this system,
which is what makes the gradient reported in §2.1.6 attributable to the emulator
rather than to the model.

Validation of this layer: the closure's allocation across the five sources is
compared against WEAP's, run by run, over 949 runs.

### 2.1.6 Validation protocol

Results are in §4.1. This section states only what is measured and how.

**Aggregate validation cannot be defended and is not attempted.** The mean
surface NSE is meaningless, inflated by variables whose mean is near zero, so
performance is measured group by group: groundwater state, agricultural
production, potable deliveries, and unmet demand.

**Every reported figure comes from held-out runs under recursive rollout**,
meaning the network's own groundwater prediction is fed back as input at each
step, so the compounding of error along the 46-year trajectory is inside the
measurement rather than excluded from it. The checkpoint evaluated is the one
the policy search itself loads, not a separately tuned one.

**Three things are measured that a standard validation table does not report:**

1. **Performance by action regime**, so that stability can be checked where the
   search operates rather than only on average. The strata are the four action
   types plus the no-action baseline.
2. **The relation between predicted and observed production as a regression
   rather than as an error**, because a model can have negligible bias in level
   and still compress the range. The slope is what reveals that, and the
   correlation alone conceals it.
3. **The response of each objective to an input that cannot physically affect
   it.** A non-zero response is evidence of a training artefact rather than of a
   system behaviour, and it can only be read as such when the structural argument
   of §2.1.5 rules out a channel.

**Deterministic layer.** The closure's allocation across the five sources is
compared against WEAP's, run by run, over 949 runs.

### 2.1.7 Empirical corrections applied to the emulator output

These are distinct in kind from the operators of §2.1.5, which are the operating
logic of the process model applied exactly and with no fitted parameter. The
three below are **empirical patches to measured emulator defects**, each carrying
a coefficient fitted to a measurement reported in §4.1. They are listed here
because the pipeline applies them and because their coefficients are part of the
configuration, not because their justification is methodological.

| correction | form | coefficient | default |
|---|---|---|---|
| Agreement | subtractive, on ceded volume above the trained regime | `ACUERDO_K_SHORT_TON_POR_MM3` | active |
| Desalination capacity | multiplicative, interpolated over capacity | table at 10, 25, 40, 55 and 70 L/s, from 1.0000 to 1.0177 | inactive, set `DPS_DESAL_K=1` |
| Production level offset | affine, inverting the fitted regression | slope 0.8785, intercept 284.7 short tons per year | **inactive**, set `DPS_SHRINK=1` |

**All three are applied at the single point where agricultural value and labour
share the production series**, so the two objectives cannot end up measuring
different productions.

**The production correction is inactive by default, and the reason is a
measurement result that reversed an earlier reading.** The pooled regression
across held-out runs gives a slope of 0.879, which would mean the emulator
compresses the production range. **That slope mixes variation within an
agricultural-demand scenario with variation between scenarios.** Taken scenario
by scenario the slope is close to one, and the pooled value arises because the
scenarios carry different level offsets which the joint regression renders as a
slope. The defect is therefore **a level offset conditional on the demand
scenario, not a compression of the response to production.**

That distinction decides the default. A level offset cancels when policies are
compared within one ensemble, and **the ensemble used by the search holds demand
fixed**, since its twelve worlds differ only in climate. The correction is
therefore applicable only to an ensemble that varies the demand scenario, and
then with that scenario's own coefficient rather than the pooled one. Figures in
§4.1.

**Validity limit of the desalination correction**, which must travel with it: it
was measured by a sweep that fixes capacity from the start and so bypasses the
ratchet, the minimum step and the construction lead. It measures the emulator's
response to its input rather than a realistic works trajectory, and it corrects
the differential part of the bias, which is the part that does not cancel when
policies are compared, and not the level part, which does cancel.

**None of these required re-running the search.** Pareto dominance depends only
on the ordering of policies within each objective, not on the magnitudes. Any
correction that is a strictly increasing function of the objective preserves that
ordering exactly, so the non-dominated set is unchanged and only the scale of the
axis moves. The one component that is not scale-invariant is ε-dominance, since
widening an axis makes a fixed tolerance equivalent to a smaller one, and that
filter is re-applied in post-processing rather than re-searched. The desalination
correction is not monotone in production, so that argument does not cover it, and
the case for not re-running rests instead on its magnitude against the
measurement resolution, both reported in §4.1.

### 2.1.8 Declared limits of the surrogate

- **The design carries a single drought severity mode** (`extreme`), so there
  are no moderate imposed droughts anywhere in the catalogue. Conclusions about
  intermediate drought are interpolations between the undisturbed case and the
  extreme one, not observations.
- **The usable set contains no climates wetter than the historical record.** The
  wettest world available is the historical window itself, so the design can say
  what a policy does under drying and cannot say what it does under a wetter
  future.
- **The action-stratified evaluation of surface variables rests on a single run
  for the full desalination plant.** Groundwater is well covered across action
  regimes, but surface variables under that specific action are not, and this is
  the most plausible origin of the spurious gradient reported in §4.1.
- **The surrogate reproduces the state of the model and does not replace the
  model outside the range it was trained on.** A series-wide KGE is the wrong
  instrument for a question about the tail, for the same reason that density in
  L^p is the wrong norm for a corner solution: both average over the rare states
  where the answer is decided.


## 2.2 Evaluation of the current policy

The Agreement as it stands: who transfers water to whom, the compensation
tariff, the transaction cost, the volumetric cap, and the SPI12 trigger written
into the scarcity decree.

Ensemble set-up, covering the 12 climate worlds, the population and demand
scenarios, the horizon and the decision period. **GCMs are not averaged.** Each
projection is treated as a separate world rather than as an input to a mean,
because averaging projections produces a trajectory that none of the models
actually predicts.

The sweep runs the activation threshold from dry to wet, under both a fixed and
a moving SPI reference, with the decree's own threshold marked inside the sweep
rather than compared to it from outside.

**What the sweep is built to separate** is whether the rule's weakness lies in
the observable it reads or in the functional form of its trigger. Those two are
distinguishable because the sweep holds the observable fixed while moving the
threshold, so a rule that performs poorly at every threshold is failing in form
rather than in what it measures. Results in §4.2.

## 2.3 Adaptive policies for adaptation: Direct Policy Search

### Policy parameterization

State vector, levers, and the mapping from observables to actions. **There are
two levers and two indicators:**

| | short term | long term |
|---|---|---|
| action | purchase of irrigation water (the Agreement) | desalination plant expansion |
| observable | SPI-12 | SPI-48 plus capacity already committed |
| reversible | yes, each semester | no, irreversible |
| constraints | 25 L/s cap | 3-year construction lead, minimum and maximum expansion step, 5-year wait between campaigns |

Decisions are taken every 26 weeks, giving 66 decisions over 2027 to 2060.
Delivery is then closed deterministically by merit order over four real sources,
which are the settlements' own wells, desalination, the Agreement and trucked
water.

The observables are separated by decision timescale through disjoint
sub-networks, with a flow index for the reversible lever and a stock index for
the irreversible one.

### Shape constraints on the rule

**The physical constraint is imposed on the decision rather than on the
parameters.** The constraint is monotonicity: a defensible rule cannot purchase
less irrigation water as drought deepens, whatever objective values are attached
to it. Two remedies were implemented and compared. The first repairs the network
weights until the rule it encodes is monotone. The second leaves the weights
alone and takes the **monotone envelope** over wetter states, meaning the request
in any state is raised to at least the largest request the same policy makes in
any wetter state.

**The envelope constrains the decision and leaves the parameterization
untouched, which is the same principle applied to the emulator in §2.1.5.** It is
also the reason the constraint had to be inside the search rather than applied
afterwards: unlike a correction to the scoring, it changes which action a policy
takes, so it changes the policy's objective values and therefore what the search
is optimizing. Cost of each remedy in hypervolume, and violation rates before
and after, in §4.5.

### Objectives

Three of the metrics of §2.1 are optimized and the rest are diagnostic.
Agricultural value is not optimized, to avoid optimizing a quantity that already
nets out the compensation payment. **Labour is optimized, so the corrections
described in §2.1.7 enter the search itself and not only the reporting.**

### Constraints on the works

Initial capacity, discrete expansion steps, minimum waiting time, and
construction lead. **The expansion steps are exact and few**, which matters for
reading the results: the plant can only take the values 10, 25, 40, 55 and 70
L/s, so the capacity a policy requests is quantized before it ever reaches the
cost function. The consequence this has for which capacities actually get built
is in §4.4.

### Robustness criterion

Mean plus semideviation across the ensemble.

### Search

**ε-NSGA-II** rather than plain NSGA-II. The tolerances are justified by
behaviour instead of by convention: the Agreement's activation turns on sigmoid
margins of **0.004**, so two neighbouring points of a strictly dominated front do
not represent distinct decisions and keeping both inflates the apparent
resolution of the front. The tolerance on the labour objective is **50
person-days**, and §4.1 reports the measurement resolution it has to be read
against. The reported evaluation budget is **8500**, chosen after a convergence
check reported in §4.5.

### Policy audit protocol

Each policy is read by its behaviour rather than by its position on the front:

- sweeping the state space to recover the rule actually implemented,
- checking monotonicity in the drought index,
- testing each objective's response to inputs that cannot physically affect it,
  which is the test that found the spurious gradient reported in §4.1,
- measuring hidden-unit saturation, and separating whether saturation originates
  in the biases or in the weights by comparing the magnitude of each.

Results of the audit are in §4.5. **The protocol is reported as a contribution in
its own right**, because it does not depend on this emulator or this basin: any
policy expressed as a network over observable states can be audited the same way,
and the first three checks require only the ability to evaluate the rule.
