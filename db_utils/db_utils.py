# ruff: noqa: E402
from sqlalchemy import create_engine
import pandas as pd
from tqdm import tqdm
from sqlalchemy.sql import text
import sqlalchemy
import logging
import locale


import os
import memoire as st


def _resolve_project_path() -> str:
    try:
        project_path = st.session_state.get("project_path")
    except Exception:
        project_path = None

    if project_path:
        return project_path

    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


project_path = _resolve_project_path()

try:
    st.session_state["project_path"] = project_path
except Exception:
    pass

os.chdir(project_path)
import sys

if project_path not in sys.path:
    sys.path.append(project_path)

from db_utils.globals import DB_URL
from demo import active as demo_active

locale.setlocale(locale.LC_ALL, "")
logger = logging.getLogger("db_utils")
logger.setLevel(logging.INFO)
logging.basicConfig(format="%(asctime)s-%(levelname)s: %(message)s")


@st.cache_resource(show_spinner=False)
def _get_engine(schema: str):
    """Return a process-wide pooled SQLAlchemy engine for the given schema.

    Uses st.cache_resource so the engine (and its connection pool) is
    instantiated once per Streamlit process per schema, instead of
    rebuilt on every query.
    """
    if st.WEB:
        return _moteur_en_lecture(schema)
    return create_engine(
        f"{DB_URL}{schema}",
        pool_size=5,
        max_overflow=10,
        pool_recycle=1800,
        pool_pre_ping=True,
    )


#: Une requete du site ne doit jamais gener le robot, qui lit la meme base.
DUREE_MAX_S = int(os.getenv("TENNETVIZ_DUREE_MAX_S", "30"))


def _moteur_en_lecture(schema: str):
    """Le nouveau site ne fait que LIRE. MySQL lui-meme refuse le reste : la
    session s'ouvre en lecture seule, quels que soient les droits du compte."""
    moteur = create_engine(
        f"{DB_URL}{'' if DB_URL.endswith('/') else '/'}{schema}",
        pool_size=4, max_overflow=4, pool_recycle=1800, pool_pre_ping=True,
        connect_args={"connect_timeout": 10, "read_timeout": DUREE_MAX_S + 10},
    )

    @sqlalchemy.event.listens_for(moteur, "connect")
    def _ouvrir(connexion, _):
        with connexion.cursor() as c:
            c.execute("SET SESSION TRANSACTION READ ONLY")
            c.execute(f"SET SESSION MAX_EXECUTION_TIME = {DUREE_MAX_S * 1000}")
        connexion.commit()

    return moteur


def _refuser_sur_le_site(quoi: str) -> None:
    if st.WEB:
        raise PermissionError(f"Le site ne fait que lire la base : {quoi} refuse.")


def read_table(schema: str, table_name: str) -> pd.DataFrame:
    logger.info(f"Reading table {table_name} from schema {schema}")
    engine = _get_engine(schema)
    df = pd.read_sql_table(table_name, con=engine)
    logger.info(f"Table read successfully, shape: {df.shape}")
    return df


def read_sql_query(schema: str, query: str, params: dict | None = None) -> pd.DataFrame:
    """Run a parameterized SQL query and return a DataFrame.

    Use ``params`` (dict) and named placeholders ``:name`` in ``query`` to
    prevent SQL injection. ``params=None`` is allowed for backward-compat
    with literal SELECT queries that contain no user input.
    """
    if demo_active():
        from demo.base import lire

        return lire(schema, query, params)
    if st.WEB and not query.lstrip(" (\n\t").lower().startswith("select"):
        _refuser_sur_le_site("autre chose qu'un SELECT")
    logger.info(f"Reading table from schema {schema} with query: {query}")
    engine = _get_engine(schema)
    if params is not None:
        df = pd.read_sql_query(text(query), con=engine, params=params)
    else:
        df = pd.read_sql_query(query, con=engine)
    logger.info(f"Table read successfully, shape: {df.shape}")
    return df


def read_multiple_tables(schema: str, table_names: list) -> dict:
    logger.info(f"Reading tables {table_names} from schema {schema}")
    engine = _get_engine(schema)
    tables = {}
    for table_name in table_names:
        tables[table_name] = pd.read_sql_table(table_name, con=engine)
        logger.info(
            f"Table {table_name} read successfully, shape: {tables[table_name].shape}"
        )
    return tables


def read_multiple_sql_queries(schema: str, queries: dict) -> dict:
    logger.info(f"Reading tables {queries.keys()} from schema {schema}")
    engine = _get_engine(schema)
    tables = {}
    for table_name, query in queries.items():
        tables[table_name] = pd.read_sql_query(query, con=engine)
        logger.info(
            f"Table {table_name} read successfully, shape: {tables[table_name].shape}"
        )
    return tables


def create_sql_table(
    schema: str,
    table_name: str,
    df: pd.DataFrame,
    use_default_spec: bool = True,
) -> None:
    _refuser_sur_le_site("create_sql_table")
    logger.info(f"Creating table {table_name} in schema {schema}")
    if use_default_spec:
        outputdict = sqlcol(df)
    else:
        outputdict = None
    connection = create_engine(f"{DB_URL}{schema}")
    df.to_sql(
        table_name,
        con=connection,
        if_exists="replace",
        index=False,
        chunksize=2000,
        method="multi",
        dtype=outputdict,
    )
    connection.dispose()
    logger.info(f"Table {table_name} created successfully")


def format_sql_table(format_function: callable, schema: str):
    format_function(schema)


def insert_rows(
    schema: str,
    table_name: str,
    df: pd.DataFrame,
) -> None:
    _refuser_sur_le_site("insert_rows")
    logger.info(f"Inserting rows into table {table_name} in schema {schema}")
    connection = create_engine(f"{DB_URL}{schema}")
    df.to_sql(
        table_name,
        con=connection,
        if_exists="append",
        index=False,
        chunksize=1000,
        method="multi",
    )
    connection.dispose()
    logger.info("Rows inserted successfully")


def delete_rows(schema: str, table_name: str, condition: str | list[str]) -> None:
    _refuser_sur_le_site("delete_rows")
    engine = create_engine(f"{DB_URL}{schema}")
    with engine.connect() as con:
        if type(condition) is list:
            logger.info(
                f"Deleting {len(condition)} rows from table {table_name} in schema {schema}"
            )
            cpt = 0
            for cond in tqdm(condition):
                con.execute(text(f"DELETE FROM {table_name} WHERE {cond}"))
                cpt += 1
                if cpt % 100 == 0:
                    con.commit()
        else:
            logger.info(
                f"Deleting row where {condition} from table {table_name} in schema {schema}"
            )
            con.execute(text(f"DELETE FROM {table_name} WHERE {condition}"))
        # commtting the changes
        con.commit()
    engine.dispose()
    logger.info("Rows deleted successfully")


def execute_query(schema: str, query: str | list[str], verbose=False) -> bool:
    _refuser_sur_le_site("execute_query")
    if verbose:
        logger.setLevel(logging.INFO)
    else:
        logger.setLevel(logging.ERROR)
    logger.info(f"Executing query in schema {schema}")
    connection = create_engine(f"{DB_URL}{schema}")
    try:
        with connection.connect() as con:
            if type(query) is list:
                cpt = 0
                # for q in query:
                for q in tqdm(query):
                    con.execute(text(q))
                    cpt += 1
                    if cpt % 100 == 0:
                        con.commit()

            else:
                con.execute(text(query))
            con.commit()
    except Exception as e:
        logger.error(e)
        return False
    connection.dispose()
    logger.info("Query executed successfully")
    return True


def get_update_query(table_name: str, updates: dict, conditions: dict) -> None:
    if len(updates) == 0:
        logger.error("No updates provided")
        return None
    if len(conditions) == 0:
        logger.error("No consditions provided")
        return None
    if len(updates) == 1:
        # print(type(list(updates.values())[0]))
        if type(list(updates.values())[0]) is str:
            update_list = f"{list(updates.keys())[0]} = '{list(updates.values())[0]}'"
        else:
            update_list = f"{list(updates.keys())[0]} = {list(updates.values())[0]}"
    else:
        if type(updates.values()) is str:
            update_list = ", ".join(
                [f"{key} = '{value}'" for key, value in updates.items()]
            )
        else:
            update_list = ", ".join(
                [f"{key} = {value}" for key, value in updates.items()]
            )
    if len(conditions) == 1:
        condition = f"{list(conditions.keys())[0]} = '{list(conditions.values())[0]}'"
    else:
        condition = " AND ".join(
            [f"{key} = '{value}'" for key, value in conditions.items()]
        )

    query = f"UPDATE {table_name} SET {update_list} WHERE {condition}"
    # print(query)
    return query


def get_update_queries(table_name: str, updates: list[dict], conditions: list[dict]):
    return [
        get_update_query(table_name, updates[i], conditions[i])
        for i in range(len(updates))
    ]


def sqlcol(dfparam):
    dtypedict = {}
    for i, j in zip(dfparam.columns, dfparam.dtypes):
        if "object" in str(j):
            dtypedict.update({i: sqlalchemy.types.NVARCHAR(length=255)})

        if "datetime" in str(j):
            dtypedict.update({i: sqlalchemy.types.DateTime()})

        if "float" in str(j):
            dtypedict.update({i: sqlalchemy.types.DECIMAL(precision=7, scale=3)})

        if "int" in str(j):
            dtypedict.update({i: sqlalchemy.types.INT()})

    return dtypedict


def drop_table(schema: str, table_name: str) -> None:
    _refuser_sur_le_site("drop_table")
    logger.info(f"Dropping table {table_name} in schema {schema}")
    connection = create_engine(f"{DB_URL}{schema}")
    try:
        with connection.connect() as con:
            query = f"DROP TABLE {table_name}"
            con.execute(text(query))
            con.commit()
    except Exception as e:
        logger.error(e)
        return False
    connection.dispose()
    logger.info(f"Table {table_name} dropped successfully")
