"""Database package for MySQL schema, connections, and idempotent initialization."""

from database.connection import (
    DatabaseError,
    DatabaseNotConfiguredError,
    check_mysql_connection,
    db_transaction,
    get_db_connection,
    is_test_db_active,
    use_isolated_test_db,
)

__all__ = [
    "DatabaseError",
    "DatabaseNotConfiguredError",
    "check_mysql_connection",
    "db_transaction",
    "get_db_connection",
    "is_test_db_active",
    "use_isolated_test_db",
]
