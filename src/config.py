"""Configuration, logging, and SQL Server connection utilities."""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote_plus

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
REJECTED_DATA_DIR = DATA_DIR / "rejected"
DATABASE_DIR = BASE_DIR / "database"
LOGS_DIR = BASE_DIR / "logs"

load_dotenv(BASE_DIR / ".env")


@dataclass(frozen=True)
class DatabaseConfig:
    """SQL Server connection configuration loaded from environment variables."""

    server: str
    database: str
    auth_mode: str
    user: str
    password: str
    driver: str
    encrypt: str
    trust_server_certificate: str

    @classmethod
    def from_env(cls) -> "DatabaseConfig":
        """Load database configuration from environment variables with safe defaults."""
        return cls(
            server=os.getenv("DB_SERVER", "localhost").strip(),
            database=os.getenv("DB_NAME", "EnterpriseSalesDW").strip(),
            auth_mode=os.getenv("DB_AUTH_MODE", "windows").strip().lower(),
            user=os.getenv("DB_USER", "").strip(),
            password=os.getenv("DB_PASSWORD", "").strip(),
            driver=os.getenv("DB_DRIVER", "ODBC Driver 18 for SQL Server").strip(),
            encrypt=os.getenv("DB_ENCRYPT", "yes").strip(),
            trust_server_certificate=os.getenv("DB_TRUST_SERVER_CERTIFICATE", "yes").strip(),
        )

    def build_odbc_string(self, database_override: str | None = None) -> str:
        """Build an ODBC connection string supporting Windows and SQL authentication."""
        target_db = database_override or self.database
        parts = [
            f"DRIVER={{{self.driver}}}",
            f"SERVER={self.server}",
            f"DATABASE={target_db}",
            f"Encrypt={self.encrypt}",
            f"TrustServerCertificate={self.trust_server_certificate}",
        ]
        if self.auth_mode == "sql":
            if not self.user or not self.password:
                raise ValueError(
                    "DB_AUTH_MODE is set to 'sql', but DB_USER or DB_PASSWORD is missing in .env."
                )
            parts.append(f"UID={self.user}")
            parts.append(f"PWD={self.password}")
        else:
            parts.append("Trusted_Connection=yes")
        return ";".join(parts) + ";"


def ensure_directories() -> None:
    """Ensure required project data and log directories exist."""
    for directory in (RAW_DATA_DIR, PROCESSED_DATA_DIR, REJECTED_DATA_DIR, LOGS_DIR):
        directory.mkdir(parents=True, exist_ok=True)


def setup_logging(log_filename: str = "etl_pipeline.log") -> logging.Logger:
    """Configure console and file logging for the ETL pipeline."""
    ensure_directories()
    logger = logging.getLogger("enterprise_sales_dw")
    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = logging.FileHandler(LOGS_DIR / log_filename, encoding="utf-8")
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    return logger


def get_engine(
    config: DatabaseConfig | None = None,
    database_override: str | None = None,
    fast_executemany: bool = True,
) -> Engine:
    """Create a SQLAlchemy engine for Microsoft SQL Server via pyodbc."""
    cfg = config or DatabaseConfig.from_env()
    odbc_str = cfg.build_odbc_string(database_override=database_override)
    connection_url = f"mssql+pyodbc:///?odbc_connect={quote_plus(odbc_str)}"
    return create_engine(connection_url, fast_executemany=fast_executemany)


def test_connection(config: DatabaseConfig | None = None) -> tuple[bool, str]:
    """Test SQL Server connectivity and return (success, descriptive_message)."""
    cfg = config or DatabaseConfig.from_env()
    try:
        engine = get_engine(cfg)
        with engine.connect() as conn:
            row = conn.execute(
                text("SELECT @@SERVERNAME AS server_name, DB_NAME() AS db_name, SUSER_SNAME() AS login_name")
            ).mappings().one()
        return (
            True,
            f"Connected to SQL Server '{row['server_name']}' | Database: '{row['db_name']}' | Login: '{row['login_name']}'",
        )
    except (SQLAlchemyError, ValueError) as exc:
        guidance = (
            "Troubleshooting tips:\n"
            "  1. Verify SQL Server service is running in SQL Server Configuration Manager.\n"
            "  2. Check your instance name in SSMS (e.g., localhost, .\\SQLEXPRESS, or DESKTOP\\MSSQLSERVER).\n"
            "  3. Update DB_SERVER, DB_AUTH_MODE, and DB_DRIVER in your .env file.\n"
            "  4. Ensure DB_TRUST_SERVER_CERTIFICATE=yes for local ODBC Driver 18 connections."
        )
        return False, f"SQL Server connection failed: {exc}\n{guidance}"


if __name__ == "__main__":
    ok, message = test_connection()
    print(message)
    raise SystemExit(0 if ok else 1)
