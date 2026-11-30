# Simulation Methodology

## 1. Overview of the Matching Pipeline

Each Monte Carlo trial simulates one complete MedPhys Match cycle in five sequential stages:

1. **Market Initialization:** Active residency programs for `config.year` are loaded (`match_code_{year} is not None`), along with `N` synthetic applicants (`has_phd` drawn at `config.phd_applicant_rate`).
2. **Application Submission:** Applicants rank eligible programs by noisy perceived desirability and submit `k ~ NegativeBinomial(mean=25.3, dispersion=2.6)` applications, subject to PhD-only eligibility constraints.
3. **Iterative Interview Allocation:** Programs score applicants using effective strength plus screening noise and issue interview offers. Applicants exceeding `max_interviews_per_applicant` (`20`) retain their top-preferred invites and decline excess offers, triggering waitlist backfill until equilibrium.
4. **Mutual Rank-Order List (ROL) Construction:** Programs rank a fraction (`program_rank_rate = 0.88`) of interviewees based on effective strength plus interview/ranking noise; applicants retain ranked programs subject to applicant-side selectivity (`applicant_rank_rate = 0.95 ± 0.06`).
5. **Stable Matching:** The applicant-proposing **Gale–Shapley deferred acceptance algorithm** computes the unique applicant-optimal stable matching.

---

## 2. Two-Factor Applicant Strength Model

To capture differing evaluation priorities across academic and community clinical residencies, each applicant $i$ is parameterized by two latent percentile scores:
- **Research Strength** $p_{i,R} \in (0, 1)$
- **Clinical Strength** $p_{i,C} \in (0, 1)$

Percentiles are transformed into standard normal $z$-scores via the inverse standard normal CDF $\Phi^{-1}$:
$$z_{i,R} = \Phi^{-1}(p_{i,R}), \qquad z_{i,C} = \Phi^{-1}(p_{i,C})$$

For a program $j$ with research weight $w_j \in [0, 1]$ (perturbed per trial by faculty reviewer noise $\epsilon_w \sim \mathcal{N}(0, \sigma_w^2)$), effective applicant strength is computed via variance-preserving orthogonal combination:
$$z_{i,j}^{\text{eff}} = \sqrt{w_j}\, z_{i,R} + \sqrt{1 - w_j}\, z_{i,C}, \qquad S_{i,j}^{\text{eff}} = \Phi\left(z_{i,j}^{\text{eff}}\right)$$

Because $\text{Var}(z_{i,j}^{\text{eff}}) = w_j + (1 - w_j) = 1$, $S_{i,j}^{\text{eff}}$ remains calibrated on the $[0, 1]$ percentile scale for any program weight $w_j$.

### Program Archetype Weights
Programs are classified into five institutional archetypes with baseline research weights:
- **Ultra-Research Academic:** $w = 0.95$
- **Research-Intensive PhD:** $w = 0.80$
- **Balanced Academic:** $w = 0.60$
- **Clinical-Academic:** $w = 0.35$
- **Pure Clinical / Community:** $w = 0.05$

---

## 3. Program Desirability & Demand Modeling

Historical program desirability $D_j \in [0, 1]$ is derived from multi-year (2020–2026) observed applicant market share:
$$r_{j,t} = \frac{\text{Applications}_{j,t}}{\text{Total Applicants}_t}$$
averaged across valid Match participation years (`match_code_t is not None` and `applications_received_t > 5`) and normalized relative to the empirical maximum. During simulation, applicant $i$ perceives program $j$'s utility as:
$$U_{i,j} = D_j + \eta_{j} + \xi_{i,j}$$
where $\eta_j \sim \mathcal{N}(0, \sigma_{D,j}^2)$ captures cycle-to-cycle program variance and $\xi_{i,j} \sim \mathcal{N}(0, \sigma_{\text{pref},i}^2)$ captures individual geographic and track preferences.

---

## 4. Capacity-Constrained Interview & Matching Mechanics

Each program $j$ with $P_j$ positions targets an interview pool scaled by its relative desirability:
$$I_j = \text{round}\!\left(\mu_{\text{int}} \cdot \max\!\big(0.5,\, 1 + \beta_D (D_j - 0.5)\big) \cdot P_j \cdot \mathcal{N}(1, \sigma_{\text{int}}^2)\right)$$
where $\mu_{\text{int}} = 12.50$ and $\beta_D = 0.40$.

When an applicant receives more than $C_{\max} = 20$ interview invitations, they keep their top $20$ choices ranked by perceived desirability $U_{i,j}$ and release remaining invitations back to program waitlists until no further offers or declines occur.