from sqlalchemy import create_engine, text
import pandas as pd

def run_query(db_url, query):
    engine = create_engine(
        db_url,
        connect_args={"sslmode": "require"},
        pool_pre_ping=True
    )
    with engine.connect() as conn:
        df = pd.read_sql(text(query), conn)
    return df