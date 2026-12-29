from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import URL, create_engine


def migrate(target: str = "head") -> None:
    config = Config()
    config.set_main_option("script_location", str(Path(__file__).parents[2] / "migrations"))
    password = Path("/run/private/admin").read_text().strip()
    engine = create_engine(
        URL.create("postgresql+psycopg", "postgres", password, "db", database="support")
    )
    with engine.begin() as connection:
        connection.exec_driver_sql("SELECT pg_advisory_xact_lock(318411)")
        config.attributes["connection"] = connection
        if target == "base":
            command.downgrade(config, target)
        else:
            command.upgrade(config, target)


if __name__ == "__main__":
    migrate()
