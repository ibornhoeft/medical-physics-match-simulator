"""
simulation_history_view.py

Displays SQLite historical simulation run logs in an expandable table.
"""

import sqlite3
import pandas as pd
import streamlit as st
from src.data.database import DATABASE_FILE, initialize_database


def render_simulation_history() -> None:
    with st.expander("Past Simulation History (SQLite)"):
        initialize_database()
        conn = sqlite3.connect(DATABASE_FILE)
        try:
            history_df = pd.read_sql_query(
                """
                SELECT
                    id, timestamp, SUBSTR(config_hash, 1, 10) AS param_hash,
                    CASE WHEN personalized = 1 THEN 'Personal' ELSE 'Calibration' END AS mode,
                    year, trials, research_strength, clinical_strength,
                    interviews_per_position, ranking_count,
                    ROUND(100.0 * match_probability, 1) AS match_pct,
                    ROUND(avg_interviews, 2) AS avg_interviews,
                    ROUND(avg_matched_rank, 1) AS avg_rank
                FROM simulation_runs
                ORDER BY id DESC
                """,
                conn,
            )
            if history_df.empty:
                st.info("No simulation history found yet.")
            else:
                st.dataframe(history_df, width="stretch", hide_index=True)
        except Exception as e:
            st.info(f"No simulation history found yet.\n\n{e}")
        finally:
            conn.close()