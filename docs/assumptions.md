# Medical Physics Residency Match Simulator Assumptions

## Purpose

This simulator estimates match probability as a function of:

- Applicant strength
- Number of applications submitted
- Program interview behavior
- Match dynamics

The primary use case is evaluating application strategies for lower-desirability ("safety") residency programs.

---

## Applicant Strength

Applicant strength is represented as a scalar value between 0 and 1.

Examples:

- 0.20 = relatively weak applicant
- 0.50 = average applicant
- 0.80 = strong applicant

Strength influences:

- likelihood of receiving interviews
- program rankings

---

## Program Desirability

Programs are assigned a historical desirability score derived from observed applicant behavior.

Applicant Ratio =
Applications Received /
Participating Applicants

Historical desirability is computed from 2020-2026 Match data using only years for which:

- applications data exist
- positions data exist
- a valid match code exists

Historical desirability is normalized to a 0–1 scale.

Prestige and research activity scores are retained only as fallback metadata and are no longer the primary desirability signal.

---

## Screening Process

Programs select interviewees using:

strength + screening noise

Baseline:

screening_noise_std = 0.25

---

## Ranking Process

Programs rank interviewed applicants using:

strength + ranking noise

Baseline:

ranking_noise_std = 0.50

This reflects the assumption that interview performance and subjective fit contribute substantially to final rankings.

---

## Matching Algorithm

Applicant-proposing Gale-Shapley matching.

Applicants can only match at programs which:

- interviewed them
- ranked them

---

## Current Limitations

The simulator does not currently model:

- specific real residency programs
- geographic preferences
- spouse/family preferences
- research-focused preferences
- non-match program withdrawals

These are planned future features.