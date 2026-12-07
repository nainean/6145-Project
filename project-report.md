# Automatic Grip Force Control for a Prosthetic Hand

**Biomedical engineering project report**

## Abstract

This project evaluates whether fuzzy logic can help a simulated prosthetic hand hold objects across different friction conditions while respecting contact force and deformation limits. The initial two-input Mamdani controller passed all five statically feasible test cases after tuning the fuzzy response and shortening the time constant of the actuator model shared by all controllers. The extended experiment added slip acceleration, tangential loading, and object compression feedback. Across 7,808 paired feasible trials per strategy, the extended controller achieved a 63.52% success rate, compared with 50.91% for two-input fuzzy control and 47.77% for the linear force ramp. Multi-factor control reduced compression violations relative to two-input control, while the linear ramp had fewer compression violations and more drops. These results quantify the tradeoff between arresting slip and protecting compliant objects in simulation.

## 1. Background and research question

A prosthetic hand must generate enough normal force for friction to support an object. A force setting suitable for a smooth, heavy object may compress a softer object unnecessarily. Conversely, a light grip may fail after a change in the contact surface or an increase in load.

**Research question.** Across different objects and friction conditions, can fuzzy logic control balance grasp stability and force limits more effectively than preset grip force schedules?

Prior work supports the use of slip and contact feedback. Roberts et al. used a mouse-style optical sensor to track relative surface motion and compared grasping with and without automatic force adjustment [[1]](#ref-1). Damian et al. investigated conveying slip speed to a person through electrotactile stimulation [[2]](#ref-2). These studies motivate using a slip signal in grasp control. In this project, the simulated contact model supplies the feedback directly to the controller.

## 2. System design

The model represents a symmetric two-finger grasp. The object can move vertically after external support is removed. Each finger applies a normal force $F$. With friction coefficient $\mu$, the two contacts can supply a total tangential force of up to $2\mu F$. The contact model compares this capacity with the downward load $L$, which consists of the object's weight plus any external disturbance. When the object is sliding, integrating the net force gives the downward velocity and displacement. Compression on one side is approximated by $\delta=F/k$, where $k$ is the equivalent contact stiffness.

The control loop reads contact feedback, updates the target normal force, and passes the target through a force limiter. A shared actuator model follows the limited target. The initial experiment includes two fixed force targets. In the extended experiment the comparison uses a time-dependent target. All three extended strategies use force feedback for actuator tracking. Only the fuzzy strategies use contact feedback to update the target.

![Three strategies for setting grip force. The ramp uses elapsed time, and the fuzzy controllers use two and five feedback signals.](grip-control/three-grip-strategies.jpg)

*Figure 1. How the three extended-experiment strategies set the target grip force. All three use the same actuator model to track the target.*

### Two-input fuzzy control

The base Mamdani controller [[3]](#ref-3) uses the error between target and measured contact force and the measured downward slip speed. Overlapping triangular and trapezoidal membership functions map both signals to linguistic states. Rule strengths use the minimum operator, rule outputs are combined by maximum aggregation, and centroid defuzzification produces the target force adjustment rate. A representative rule is: when contact force is near its target and the object slips quickly, increase the target force rapidly.

### Extended feedback

| Feedback signal | Role in the extended controller |
|---|---|
| Target minus measured force | Indicates whether the actuator is tracking the current target. |
| Downward slip speed | Indicates how fast the object is moving relative to the fingers. |
| Slip acceleration | Increases the urgency of the response when the downward speed is growing. |
| Tangential force divided by total normal force | Increases grip demand when the tangential load is large relative to the available normal force. |
| Compression divided by the permitted compression | Reduces the rate of force increase near the deformation limit and can lower the target. |

The extended controller retains the two-input Mamdani stage. Additional graded rules use minimum and maximum operations to combine slip, acceleration, and tangential loading into an urgency signal. A compression rule moderates that demand and applies a force reduction near the limit. The extended model uses noisy, delayed signals and filters the speed before estimating acceleration. Berman et al. combined optical slip sensing with grip force measurements in a physical prosthetic hand and discussed earlier use of the tangential-to-normal force ratio for slip detection [[4]](#ref-4).

## 3. Experimental method

### Initial six-case comparison

The first experiment used a light, compliant object and a heavier, stiffer object, each under friction coefficients of 0.60, 0.35, and 0.18. It compared optimized fuzzy control, nominal fixed force, and high fixed force. A successful hold required travel of at most 10 mm, downward speed of at most 1 mm/s throughout the final 0.5 s, and contact force at or below the object's limit. Each trial simulated up to 5 s.

Five of the six cases met the static force requirement. The heavier object at friction 0.18 required about 6.81 N per finger, above its 6.50 N limit. Its outcome was tracked separately.

### Extended robustness experiment

The extended experiment used four object models (foam block, rubber ball, plastic case, and weighted cup), four nominal starting friction coefficients (0.22, 0.30, 0.42, and 0.60), and four environments.

| Environment | Applied disturbance |
|---|---|
| Steady | Constant load and friction within the trial. |
| Load pulse | A temporary increase in downward load for about 0.36 s. |
| Friction drop | A sustained drop to 66–78% of the starting coefficient after about 2.15–2.55 s. |
| Combined | Both the load pulse and the friction drop. |

![A cup held by two fingers under steady conditions, a load pulse, a friction drop, and a combined disturbance.](grip-control/experimental-environments.jpg)

*Figure 2. The orange lines show downward load and the teal lines show the friction coefficient. In the combined scenario, the load pulse ends before the friction drops.*

The linear force ramp starts at the same per-object force $F_0$ as the fuzzy controllers and increases at a constant rate over the 5 s trial.

$$
F_{\mathrm{target}}(t)=F_0+\frac{F_{\mathrm{end}}-F_0}{5\,\mathrm{s}}t, \qquad
F_{\mathrm{end}}=0.95\min(F_{\max},k_{\mathrm{nom}}\delta_{\max}).
$$

The endpoint matches the previous high fixed force target. The preset ramp depends on elapsed time, while the same force tracking loop and force ceiling apply to all strategies.

The 64 combinations received 156 random replicates each, and 16 combinations received one additional replicate. Additional replicates were distributed evenly across objects, friction levels, and environments. Object mass, contact stiffness, actual friction, actuator response, and sensor delay varied between replicates. Each replicate used the same sampled environment and same sensor noise sequences for all three strategies. This yielded **10,000 paired scenarios and 30,000 controller runs**. Each trial used a 4 ms integration step and ended after 5 s or when travel reached the 30 mm drop threshold. The extended two-input baseline also used the noise filter and slip deadband from the robustness setup.

A scenario was statically feasible when the highest required force over its full planned duration satisfied

$$
\max_t \frac{L(t)}{2\mu(t)} \le \min\bigl(F_{\max}, k\delta_{\max}\bigr).
$$

Of the 10,000 paired scenarios, 7,808 met this static feasibility criterion. The remaining 2,192 were run but excluded from the primary success-rate denominator for all three strategies. This classification depends on the scenario and material limits before comparing controller outcomes. The primary endpoint was successful holding among the feasible scenarios. Extended success also required compression to remain below or equal to the object's allowed value. The model constrained actual normal force to a shared ceiling. Baseline targets based on nominal stiffness could still exceed the compression limit when actual stiffness was lower. Drop and compression counts are reported separately because a failed grasp can meet more than one failure condition.

## 4. Results

### Initial experiment

| Strategy                | Successful holds in five feasible cases |
| ----------------------- | --------------------------------------: |
| Optimized fuzzy control |                                 **5/5** |
| Nominal fixed force     |                                     2/5 |
| High fixed force        |                                     4/5 |
|                         |                                         |

For the light object at friction 0.18, optimized fuzzy control stopped after 9.12 mm of slip and reached the 4.50 N per-finger limit. High fixed force allowed 11.83 mm of slip. At friction 0.35, both strategies held the light object, and optimized fuzzy control used 3.32 N per finger on average in the final half-second compared with 4.27 N per finger for high fixed force.

The earlier fuzzy setup passed 4/5. The optimized setup increased sensitivity to slip, increased the target adjustment rate, and reduced the shared actuator time constant from 20 ms to 8 ms. All three strategies used the same 8 ms model for the comparison above. Halving the integration step from 2 ms to 1 ms preserved the initial experiment's outcome classifications. The improvement from 4/5 to 5/5 reflects the combined controller and actuator changes.

### Extended experiment

![Horizontal blue bars showing success rates of 47.77% for linear force ramp, 50.91% for two-input fuzzy control, and 63.52% for multi-factor fuzzy control.](grip-control/extended-results/strategy-success-rates.svg)

*Figure 3. Each strategy ran on the same 10,000 trials. The horizontal axis shows the percentage of successful grasps among the 7,808 statically feasible trials. [Download the vector figure](grip-control/extended-results/strategy-success-rates.svg).*

| Strategy                   | Successful holds | Success rate | Drops | Compression violations |
| -------------------------- | ---------------: | -----------: | ----: | ---------------------: |
| Linear force ramp          |    3,730 / 7,808 |       47.77% | 3,554 |                    430 |
| Two-input fuzzy control    |    3,975 / 7,808 |       50.91% |    17 |                  3,829 |
| Multi-factor fuzzy control |    4,960 / 7,808 |       63.52% |   109 |                  2,840 |

| Environment   | Feasible per strategy | Linear force ramp | Two-input fuzzy | Multi-factor fuzzy |
| ------------- | --------------------: | ----------------: | --------------: | -----------------: |
| Steady        |                 2,409 |            41.80% |          52.30% |             53.13% |
| Load pulse    |                 1,840 |            46.79% |          49.84% |             65.60% |
| Friction drop |                 1,798 |            55.39% |          51.39% |             70.63% |
| Combined      |                 1,761 |            49.18% |          49.63% |             68.31% |

Multi-factor control improved the joint success rate by **12.62 percentage points** relative to two-input fuzzy control. It succeeded on 1,091 feasible trials where two-input control failed, while the reverse occurred in 106. The preset ramp had the fewest compression violations and the most drops. The ramp outcome applies to the selected starting force, endpoint, and 5 s rise duration.

### Demonstration case

For the first rubber-ball replicate with nominal starting friction 0.42 and a friction drop, the compression limit was 4.00 mm. The linear ramp held the object in place but narrowly exceeded the limit, reaching about 4.002 mm of compression. Two-input fuzzy control also exceeded the limit, reaching 4.57 mm of peak compression. The extended controller recorded **0.14 mm of slip and 3.39 mm of peak compression**, passing both thresholds. This is the default case in the extended interactive demo (`grip-control/extended-results/report.html`, generated on run).

## 5. Discussion and conclusion

The simulations support the use of adaptive grip control for the tested objects. The initial experiment demonstrated that a two-input fuzzy controller could handle an adverse friction condition within the force limit. The larger experiment showed that adding deformation and slip-related feedback improved the joint outcome under uncertainty, especially when friction dropped. The increased drop count relative to two-input control indicates that protecting soft objects can sometimes leave less force available to arrest slipping.

The simulation assumes symmetric loading, vertical motion, simplified friction, and a linear relation between force and compression. The deformation channel is assumed to be measurable. The tests compare complete controller configurations, so they do not estimate the independent effect of each added feedback signal. Future work could remove one input at a time to quantify its contribution, validate sensors and actuator timing on a bench, and repeat the experiment against new contact surfaces.

## 6. Reproduction and project files

Run the following commands from the project root, the folder that contains `grip-control/`.

```sh
python3 grip-control/simulate.py
python3 grip-control/extended.py --trials-per-strategy 10000
```

Each extended run generates `results.md`, `report.html`, `strategy-success-rates.svg`, and `metrics.csv` in `grip-control/extended-results/`. The Markdown summary embeds the chart and lists the command for reproducing its sample size. For a quick preview, run `python3 grip-control/extended.py --repeats 2 --output /tmp/grip-extended-quick`.

The extended run took **59.14 seconds** on the project machine to run the simulations and write the result CSV. Each simulated grasp represents up to **5 seconds** of physical time. Runtime depends on the machine. Both programs use the Python 3 standard library.

- Initial version: [source code](grip-control/simulate.py), six-case results (`grip-control/results/metrics.csv`, generated on run), interactive demo (`grip-control/results/report.html`, generated on run)
- Extended version: [source code](grip-control/extended.py), [generated Markdown results](grip-control/extended-results/results.md), [SVG success-rate chart](grip-control/extended-results/strategy-success-rates.svg), trial-level results (`grip-control/extended-results/metrics.csv`, generated on run), interactive demo (`grip-control/extended-results/report.html`, generated on run)

## References

<a id="ref-1"></a>

[1] L. Roberts, G. Singhal, and R. Kaliki, “Slip detection and grip adjustment using optical tracking in prosthetic hands,” in *Proc. Annu. Int. Conf. IEEE Eng. Med. Biol. Soc. (EMBC)*, 2011, pp. 2929–2932, doi: [10.1109/IEMBS.2011.6090806](https://doi.org/10.1109/IEMBS.2011.6090806).

<a id="ref-2"></a>

[2] D. D. Damian, A. Hernandez Arieta, H. Martinez, and R. Pfeifer, “Slip speed feedback for grip force control,” *IEEE Trans. Biomed. Eng.*, vol. 59, no. 8, pp. 2200–2210, Aug. 2012, doi: [10.1109/TBME.2012.2199491](https://doi.org/10.1109/TBME.2012.2199491).

<a id="ref-3"></a>

[3] E. H. Mamdani and S. Assilian, “An experiment in linguistic synthesis with a fuzzy logic controller,” *Int. J. Man-Mach. Stud.*, vol. 7, no. 1, pp. 1–13, Jan. 1975, doi: [10.1016/S0020-7373(75)80002-2](https://doi.org/10.1016/S0020-7373(75)80002-2).

<a id="ref-4"></a>

[4] J. Berman, V. Nalam, J. Yin, and H. Huang, “Autonomous slip-prevention grip force control and its potential in shared control of robotic prosthetic hands,” *IEEE Trans. Med. Robot. Bionics*, vol. 8, no. 1, pp. 430–441, Feb. 2026, doi: [10.1109/TMRB.2025.3644009](https://doi.org/10.1109/TMRB.2025.3644009).
