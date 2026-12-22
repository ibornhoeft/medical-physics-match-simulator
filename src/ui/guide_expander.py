"""
guide_expander.py

Interactive user guide and FAQ expander ordered sequentially by application tab.
"""

import streamlit as st

def render_guide_expander() -> None:
    with st.expander("📖 How This Simulator Works (User Guide & FAQ)", expanded=False):
        c1, c2 = st.columns(2)
        with c1:
            st.markdown(
                """
                #### 1. Simulate Match
                * **Targeted Applications:** In personalized 2027 runs, you only apply to and rank the **2027 Match programs** on your ROL.
                * **20-Interview Match Cap:** Both you and synthetic applicants are capped at **20 attended Match interviews** (`C_max = 20`), triggering dynamic waitlist backfills when candidates decline excess invites. Non-Match programs (e.g., UT Southwestern) **never count toward this cap**.
                * **Condition on Observed Outcomes:** When enabled in the sidebar, confirmed 2027 Match invites (`Invited`) are guaranteed interview slots, `Rejected` / `Ghosted` programs are bypassed without deleting them from your ROL, and `Pending` programs simulate normally.
                * **SQLite Trial Pooling & Auto-Resume:** Runs sharing identical parameters, ROL, and active outcome conditions automatically pool in local SQLite (`data/database/simulation_results.db`), save periodic checkpoints, and auto-resume across reruns unless stopped via the sidebar **Stop Running Simulation** button.

                #### 2. Strength Sweep
                * **Parallel Wave Convergence:** Evaluates a 2D Research × Clinical grid in simultaneous waves so every cell on the heatmap converges together.
                * **Click-to-Inspect Drill-Down:** Click any cell on the matrix to view its full program-by-program match breakdown and probability map.
                """
            )
        with c2:
            st.markdown(
                """
                #### 3. Program Explorer & Tracker
                * **Unified Pipeline:** Track every program across `Not Interested`, `Interested`, `Applied`, `Invited`, `Interviewed`, and `Ranked` statuses alongside an interactive North America map.
                * **Automatic Sync:** Programs marked `Applied` or further along automatically populate into the Strength Estimator as `Pending`.

                #### 4. My Rank Order List (ROL)
                * **Fast Reordering:** Use `⤒` (Send to #1), `↑`/`↓` nudges, or the rank-jump bar to reorder your list and adjust Tier 1 / Tier 2 cutoffs.
                * **Paired Side-by-Side What-If Comparison:** Tests your Baseline ROL and What-If ROL against the *exact same* synthetic applicant pool and interview offers in each trial (Common Random Numbers) so adding safeties never creates artificial noise in your top-tier odds.

                #### 5. Strength Estimator
                * **Calibrated Bayesian Posteriors:** Combines your subjective CV prior with confirmed `Invited`, `Rejected`, and `Ghosted` outcomes (ignoring `Pending` programs) to estimate your Research and Clinical strength percentiles.
                """
            )