"""
SQL Plugin for Semantic Kernel
Provides functionality to execute SQL queries against PostgreSQL database
"""
# "-new" This module exposes a Semantic Kernel plugin that connects to PostgreSQL and runs SQL queries.

# -block: Imports and type utilities used by the SQL plugin implementation.

import asyncio
# "-new" asyncio enables writing asynchronous functions used for non-blocking DB operations
import asyncpg
# "-new" asyncpg is an async PostgreSQL driver used to connect, pool, and run queries
import os
# "-new" os is used to read database configuration from environment variables
from typing import Annotated, Any, Dict, List, Optional
# "-new" typing.Annotated is used to add human-readable parameter/return descriptions for SK; Optional for nullable fields
from semantic_kernel.functions import kernel_function
# "-new" kernel_function decorates methods to be exposed as Semantic Kernel functions
from semantic_kernel.kernel_pydantic import KernelBaseModel
# "-new" KernelBaseModel is the SK-compatible Pydantic base class for structured configs/models
from pydantic import Field
# "-new" Field allows setting defaults and descriptions on Pydantic model fields


class DatabaseConfig(KernelBaseModel):
    """Database configuration model"""
    # -block: Pydantic model defining configuration fields for connecting to PostgreSQL.
    # "-new" Hostname or IP address where PostgreSQL is reachable
    host: str = Field(default="localhost", description="Database host")
    # "-new" TCP port for PostgreSQL server
    port: int = Field(default=5432, description="Database port")
    # "-new" Database name to connect to
    database: str = Field(description="Database name")
    # "-new" Username used for authentication
    user: str = Field(description="Database user")
    # "-new" Password used for authentication
    password: str = Field(description="Database password")


class SQLPlugin:
    """
    A plugin that provides SQL query execution capabilities for PostgreSQL.
    """
    # "-new" This class encapsulates connection pooling and the functions exposed to Semantic Kernel
    # -block: Manages a connection pool and exposes kernel functions to run queries and fetch schema.
    
    def __init__(self, db_config: DatabaseConfig):
        """
        Initialize the SQL plugin with database configuration.
        
        Args:
            db_config: Database configuration containing connection details
        """
        # "-new" Store the provided database configuration for later use
        self.db_config = db_config
        # "-new" Lazy-initialized asyncpg connection pool (created on first use)
        self._connection_pool: Optional[asyncpg.Pool] = None
    
    async def _get_connection_pool(self) -> asyncpg.Pool:
        """Get or create a connection pool to the database."""
        # -block: Initializes a connection pool once and reuses it across queries to improve performance.
        # "-new" If the pool hasn't been created yet, create it now
        if self._connection_pool is None:
            self._connection_pool = await asyncpg.create_pool(
                host=self.db_config.host,
                # "-new" Use configured host for PostgreSQL
                port=self.db_config.port,
                # "-new" Use configured port (defaults to 5432)
                database=self.db_config.database,
                # "-new" Target database name
                user=self.db_config.user,
                # "-new" Database user to authenticate as
                password=self.db_config.password,
                # "-new" Minimum number of connections kept in the pool
                min_size=1,
                # "-new" Maximum number of connections allowed in the pool
                max_size=10
            )
        # "-new" Return the existing or newly created pool
        return self._connection_pool
    
    # "-new" About Annotated: Annotated[T, "desc"] attaches metadata to types; SK reads this via typing.get_type_hints(include_extras=True)
    # "-new" The metadata is used to document parameters/returns in tool/function schemas; it doesn't alter runtime behavior
    @kernel_function(
        description="Execute a SQL query against the PostgreSQL database and return results",
        name="execute_sql_query"
    )
    # "-new" Expose this method as a Semantic Kernel function named "execute_sql_query"
    async def execute_sql_query(
        self,
        # "-new" Annotated[type, description] attaches human-readable metadata used by SK/tooling
        sql_query: Annotated[str, "The SQL query to execute against the database"]
        # "-new" The return is also Annotated to document what the string contains for callers/LLM
    ) -> Annotated[str, "The results of the SQL query execution"]:
        """
        Execute a SQL query against the PostgreSQL database.
        
        Args:
            sql_query: The SQL query to execute
            
        Returns:
            String representation of the query results
        """
        # -block: Determines query type and either fetches rows (SELECT) or executes a command (INSERT/UPDATE/DELETE).
        try:
            # "-new" Obtain a connection pool (create it if necessary)
            pool = await self._get_connection_pool()
            
            # "-new" Acquire a single connection from the pool for this operation
            async with pool.acquire() as connection:
                # "-new" Determine the first keyword (SELECT/INSERT/UPDATE/DELETE etc.) to branch logic
                query_type = sql_query.strip().upper().split()[0]
                
                if query_type == "SELECT":
                    # "-new" For SELECT, fetch all rows from the database
                    rows = await connection.fetch(sql_query)
                    
                    if not rows:
                        # "-new" No rows returned; send a user-friendly message
                        return "No results found."
                    
                    # "-new" Prepare a list of lines to build a readable table-like output
                    result_lines = []
                    
                    # "-new" Build a header row from the column names of the first record
                    if rows:
                        headers = list(rows[0].keys())
                        result_lines.append(" | ".join(headers))
                        # "-new" Add a simple separator line whose length matches the header
                        result_lines.append("-" * len(" | ".join(headers)))
                    
                    # "-new" Append each row's values as a pipe-separated line
                    for row in rows:
                        values = [str(value) for value in row.values()]
                        result_lines.append(" | ".join(values))
                    
                    # "-new" Join all lines with newlines to produce the final string
                    return "\n".join(result_lines)
                
                else:
                    # "-new" For non-SELECT statements, execute and return the driver's status string
                    result = await connection.execute(sql_query)
                    return f"Query executed successfully. {result}"
                    
        except Exception as e:
            # "-new" On any error, return a formatted error message instead of raising
            return f"Error executing SQL query: {str(e)}"
    
    # "-new" About Annotated on return types: conveys to SK/LLM what the returned string represents (schema text here)
    @kernel_function(
        description="Get the database schema information for the employees table",
        name="get_database_schema"
    )
    # "-new" Expose this helper to allow callers to retrieve schema guidance
    # "-new" Return type uses Annotated to describe the string value exposed to the LLM/callers
    async def get_database_schema(self) -> Annotated[str, "The database schema information"]:
        """
        Get the database schema information for reference.
        
        Returns:
            String containing the database schema
        """
        # -block: Returns a static schema description and sample queries used by the assistant and users.
        # "-new" Provide a static schema description and sample queries for the model/user
        schema_info = """
Database Schema - employees table:
- id: SERIAL PRIMARY KEY (auto-incrementing integer)
- name: VARCHAR(100) (employee name)
- department: VARCHAR(50) (department name)
- salary: NUMERIC (employee salary)

Example queries:
- SELECT * FROM employees;
- SELECT name, salary FROM employees WHERE department = 'Engineering';
- INSERT INTO employees (name, department, salary) VALUES ('John Doe', 'Engineering', 75000);
- UPDATE employees SET salary = 80000 WHERE name = 'John Doe';
- DELETE FROM employees WHERE id = 1;
"""
        return schema_info
    
    async def close(self):
        """Close the database connection pool."""
        # -block: Closes the connection pool to release DB resources when the plugin is no longer needed.
        # "-new" If a pool exists, close it to free resources
        if self._connection_pool:
            await self._connection_pool.close()


def create_sql_plugin() -> SQLPlugin:
    """
    Factory function to create a SQL plugin with configuration from environment variables.
    
    Returns:
        Configured SQLPlugin instance
    """
    # -block: Reads database config from environment and constructs a ready-to-use plugin instance.
    # "-new" Build the database configuration from environment variables with safe defaults
    db_config = DatabaseConfig(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "5432")),
        database=os.getenv("DB_NAME", "employees"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", "")
    )
    
    # "-new" Return a ready-to-use SQLPlugin instance configured with the above settings
    return SQLPlugin(db_config)
