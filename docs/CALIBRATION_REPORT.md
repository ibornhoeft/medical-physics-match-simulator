# Historical Calibration & Validation Report (2020–2026)

## 1. Calibrated Baseline Parameter Set

All behavioral parameters are centralized in `src/models/config.py` (`SimulationConfig`) and calibrated across 500-trial Monte Carlo runs against historical National Matching Services (NMS) MedPhys Match cycles:

| Parameter                        |         Symbol         | Calibrated Value | Physical Interpretation                                           |
| :------------------------------- | :--------------------: | :--------------: | :---------------------------------------------------------------- |
| `avg_applications_per_applicant` |   $\mu_{\text{app}}$   |     `25.30`      | Mean applications submitted per candidate                         |
| `application_dispersion`         |    $k_{\text{NB}}$     |      `2.60`      | Negative-binomial dispersion governing right-tail skewness        |
| `interviews_per_position`        |   $\mu_{\text{int}}$   |     `12.50`      | Baseline interview invitations per recruited position             |
| `interview_desirability_slope`   |       $\beta_D$        |      `0.40`      | Desirability scaling of program interview capacity                |
| `max_interviews_per_applicant`   |       $C_{\max}$       |       `20`       | Logistical cap on interviews attended per applicant               |
| `program_rank_rate`              |   $r_{\text{prog}}$    |      `0.88`      | Fraction of interviewees deemed acceptable and ranked by programs |
| `applicant_rank_rate`            |    $r_{\text{app}}$    |  `0.95 ± 0.06`   | Applicant-side post-interview ranking retention rate              |
| `screening_noise_std`            | $\sigma_{\text{scr}}$  |      `0.25`      | Pre-interview holistic screening variance                         |
| `ranking_noise_std`              | $\sigma_{\text{rnk}}$  |      `0.65`      | Post-interview rank-order reshuffling variance                    |
| `preference_noise_min / max`     | $\sigma_{\text{pref}}$ |  `0.35 – 0.80`   | Individual applicant geographic/program preference spread         |

---

## 2. Out-of-Sample Multi-Year Validation (2022–2026)

Holding all behavioral parameters fixed and varying only historical participating applicants and NMS-participating programs (`match_code_{year} is not None`), the simulator reproduces market-wide funnel metrics across five consecutive Match cycles (`n = 500` trials per cycle):

| Metric                           | 2022 Sim / Target  | 2023 Sim / Target | 2024 Sim / Target | 2025 Sim / Target | 2026 Sim / Target |
| :------------------------------- | :----------------: | :---------------: | :---------------: | :---------------: | :---------------: |
| **Acceptable Applicants**        |   **202** / 180    |   **215** / 224   |   **237** / 231   |   **259** / 254   |   **308** / 315   |
| **Position Fill Rate (%)**       | **100.0%** / 93.0% | **98.2%** / 94.2% | **96.2%** / 93.4% | **95.0%** / 94.5% | **99.1%** / 98.0% |
| **Applicants Ranked / Position** |  **10.39** / 9.70  | **10.91** / 10.70 | **10.37** / 10.40 | **10.05** / 10.70 | **10.48** / 11.20 |
| **Unique Acceptable / Position** |  **1.42** / 1.26   |  **1.30** / 1.45  |  **1.28** / 1.38  |  **1.29** / 1.40  |  **1.46** / 1.58  |
| **Match Rate (Acceptable %)**    | **69.8%** / 73.9%  | **74.9%** / 65.2% | **74.7%** / 67.5% | **73.0%** / 67.3% | **67.5%** / 56.9% |

### Program-Level Demand Validation
Across high- and medium-reliability residency programs (`historical_sample_size >= 3`), simulated applicant market share ratios achieve a mean absolute error of **`0.0017` (`0.17%`)** relative to historical NMS application counts.

---

## 3. Known Modeling Scope & Limitations
1. **Multi-Track Institutions:** Individual tracks at multi-track institutions (e.g., 2-year vs. 4-year clinical/research tracks) are modeled as distinct program entries with separate NMS match codes, whereas applicants submit a single institutional application portal.
2. **Track-Specific Preferences:** Applicants currently evaluate Therapy and Imaging tracks through a unified desirability and two-factor strength framework rather than separate track-restricted sub-pools.
3. **Non-Match Programs:** Programs not participating in the NMS Match (`match_code_{year} is None`) are excluded from Match cycle simulations.