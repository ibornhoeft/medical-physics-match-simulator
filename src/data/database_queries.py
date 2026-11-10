import sqlite3


DATABASE = (
    "data/database/simulation_results.db"
)


def get_connection():

    return sqlite3.connect(
        DATABASE
    )


def get_history():

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT *
        FROM ranking_simulations
        ORDER BY timestamp DESC
        """
    )

    rows = cursor.fetchall()

    conn.close()

    return rows