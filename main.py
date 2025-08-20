#!/usr/bin/env python3
# -block: Module overview and imports for running the interactive SQL AI assistant backed by Azure OpenAI and PostgreSQL.
# -new: Module docstring summarizes this entrypoint file.
"""
Main Application for SQL AI Assistant
Uses Semantic Kernel with OpenAI to generate and execute SQL queries
"""

# -new: asyncio enables running the async event loop and async functions in this script.
import asyncio
# -new: os is used to read configuration from environment variables.
import os
# -new: asyncpg is the async PostgreSQL client used for DB connectivity.
import asyncpg
# -new: load_dotenv loads variables from a local .env file into the environment.
from dotenv import load_dotenv
# -new: Import factory to create the Azure OpenAI-backed SQL AI service.
from ai_service import create_sql_ai_service


# -block: Helper to ensure the database exists with the required table and to print sample contents.
async def setup_database_with_sample_data():
    """
    Set up the database with the sample data from your original script.
    This replicates the functionality of your psycopg2 script using asyncpg.
    """
    
    try:
        # -new: Connect to PostgreSQL using environment-provided or default parameters.
        # Database connection parameters
        conn = await asyncpg.connect(
            host=os.getenv("DB_HOST", "localhost"),
            port=int(os.getenv("DB_PORT", "5432")),
            database=os.getenv("DB_NAME", "employees"),
            user=os.getenv("DB_USER", "postgres"),
            password=os.getenv("DB_PASSWORD", "praneeth25")
        )
        
        # -new: Create the employees table if it is not already present.
        # Create table if it doesn't exist
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS employees (
                id SERIAL PRIMARY KEY,
                name VARCHAR(100),
                department VARCHAR(50),
                salary NUMERIC
            )
        """)
        
        # -new: Fetch and print current rows to give feedback on DB state.
        # Select and display all rows
        rows = await conn.fetch("SELECT * FROM employees")
        print("Current employees in database:")
        if rows:
            for row in rows:
                print(f"ID: {row['id']}, Name: {row['name']}, Department: {row['department']}, Salary: {row['salary']}")
        else:
            print("No employees in database yet. You can add employees using natural language queries!")
        
        # -new: Close the connection to free resources.
        await conn.close()
        print("Database setup completed successfully!")
        
    except Exception as e:
        # -new: Log any setup errors for troubleshooting.
        print(f"Error setting up database: {e}")


# -block: Runs an interactive REPL where the user types questions and sees SQL and results.
async def interactive_mode(ai_service):
    """
    Run the application in interactive mode where users can ask questions.
    """
    print("\n" + "="*60)
    print("SQL AI Assistant - Interactive Mode")
    print("="*60)
    print("Ask questions about your employees database in natural language!")
    print("Examples:")
    print("- 'Show all employees'")
    print("- 'Find employees in Engineering department'")
    print("- 'Add a new employee named Bob in Sales with salary 70000'")
    print("- 'What is the average salary?'")
    print("\nType 'quit' to exit, 'schema' to see database schema")
    print("-"*60)
    # AI service initialized successfully
    while True:
        try:
            # -new: Read a single user prompt and normalize whitespace.
            user_input = input("\nYour question: ").strip()
            
            # -new: Exit keywords end the session cleanly.
            if user_input.lower() in ['quit', 'exit', 'q']:
                print("Goodbye!")
                break
            
            # -new: Special command to print current database schema guidance.
            if user_input.lower() == 'schema':
                schema = await ai_service.get_database_schema()
                print(f"\n{schema}")
                continue
            
            # -new: Ignore empty input lines.
            if not user_input:
                continue
            
            print(f"\nProcessing: {user_input}")
            print("-" * 40)
            
            # -new: Ask the AI service to generate SQL and then execute it.
            # Generate and execute SQL query
            sql_query, results = await ai_service.process_natural_language_query(user_input)
            
            print(f"Generated SQL: {sql_query}")
            print(f"\nResults:\n{results}")
            print("-" * 40)
            
        except KeyboardInterrupt:
            print("\n\nGoodbye!")
            break
        except Exception as e:
            # -new: Print any runtime errors that occur during interaction.
            print(f"Error: {e}")


# Demo mode removed: the application now always runs in interactive mode


# -block: Main entry point wires together environment, database setup, and interactive loop.
async def main():
    """
    Main application entry point.
    """
    # -new: Load variables from .env (if present) to configure services and DB.
    # Load environment variables
    load_dotenv()
    
    # -new: Validate that the Azure OpenAI API key is present; without it we cannot proceed.
    # Check if Azure OpenAI configuration is set
    if not os.getenv("AZURE_OPENAI_API_KEY"):
        print("Error: AZURE_OPENAI_API_KEY environment variable is not set!")
        print("Please create a .env file with your Azure OpenAI configuration:")
        print("AZURE_OPENAI_API_KEY=your_azure_api_key_here")
        print("ENDPOINT_URL=your_azure_endpoint_here")
        print("DEPLOYMENT_NAME=your_deployment_name_here")
        return
    
    print("Initializing SQL AI Assistant...")
    
    try:
        # -new: Construct the SQL AI service that wraps Azure OpenAI and the SQL plugin.
        # Create AI service
        ai_service = create_sql_ai_service()
        
        # -new: Ensure the database/table exists and print current data.
        # Setup database with sample data
        await setup_database_with_sample_data()
        
        # -new: Enter the REPL loop to accept user queries.
        # Always run interactive mode
        await interactive_mode(ai_service)
        
        # -new: Close any underlying resources before exiting.
        # Cleanup
        await ai_service.close()
        
    except Exception as e:
        print(f"Error: {e}")
        print("\nMake sure you have:")
        print("1. PostgreSQL running on localhost:5432")
        print("2. A database named 'employees'")
        print("3. Valid database credentials in .env file")
        print("4. Azure OpenAI API key and configuration in .env file")


if __name__ == "__main__":
    # -new: Run the async main() using asyncio's high-level entrypoint.
    asyncio.run(main())
