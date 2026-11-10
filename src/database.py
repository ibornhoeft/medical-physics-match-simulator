"""
database.py

Storage layer for simulation results.
"""

from pathlib import Path
import sqlite3


DATABASE_FILE = (
    Path("data/database")
    / "simulation_results.db"
)


def get_connection():

    DATABASE_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    # print(
    #     f"Database path: {DATABASE_FILE.resolve()}"
    # )

    return sqlite3.connect(
        DATABASE_FILE
    )


def initialize_database():

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS
            ranking_simulations (
    
                id INTEGER PRIMARY KEY,
    
                timestamp TEXT,
    
                strength REAL,
    
                match_probability REAL,
    
                avg_interviews REAL,
    
                trials INTEGER,
    
                program TEXT,
    
                frequency REAL
            )
            """
        )

    cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS
                simulation_runs (

                    id INTEGER PRIMARY KEY,

                    timestamp TEXT,

                    run_name TEXT,

                    strength REAL,

                    trials INTEGER,

                    avg_interviews REAL,

                    match_probability REAL,

                    application_count INTEGER,

                    ranking_count INTEGER,

                    preferences_hash TEXT
                )
            """
        )

    conn.commit()

    conn.close()


def insert_ranking_result(
    timestamp,
    strength,
    match_probability,
    avg_interviews,
    trials,
    program,
    frequency,
):

    conn = get_connection()

    cursor = conn.cursor()

    # print(
    #     "INSERTING:",
    #     strength,
    #     program,
    #     frequency,
    # )

    cursor.execute(
        """
        INSERT INTO
        ranking_simulations (

            timestamp,

            strength,

            match_probability,

            avg_interviews,

            trials,

            program,

            frequency

        )

        VALUES (
            ?,?,?,?,?,?,?
        )
        """,
        (
            timestamp,

            strength,

            match_probability,

            avg_interviews,

            trials,

            program,

            frequency,
        )
    )

    conn.commit()

    conn.close()