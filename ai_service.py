# -block: Module overview and imports used to integrate Azure OpenAI via Semantic Kernel and provide SQL generation utilities.
# -new: Module docstring briefly explains the purpose of this service module.
"""
AI Service for SQL Query Generation
Configures Azure OpenAI integration with database schema context
"""

# -new: Import the standard library 'os' module to read environment variables.
import os
# -new: Import Optional type hint for parameters that may be None.
from typing import Optional
# -new: Import the main Semantic Kernel orchestrator to register AI services and plugins.
from semantic_kernel import Kernel
# -new: Import the AzureChatCompletion connector to call Azure OpenAI chat completions.
from semantic_kernel.connectors.ai.open_ai import AzureChatCompletion
# -new: Import ChatHistory to maintain the conversation context for the LLM.
from semantic_kernel.contents import ChatHistory
# -new: Import KernelArguments for passing execution settings (not heavily used here, but available).
from semantic_kernel.functions import KernelArguments
# -new: Import factory and type for the SQL plugin which executes and inspects SQL.
from sql_plugin import create_sql_plugin, SQLPlugin


# -block: SQLAIService encapsulates configuration and operations to turn natural language into SQL and execute it.
class SQLAIService:
    """
    AI Service that uses OpenAI to generate and execute SQL queries
    based on natural language input with database schema context.
    """
    
    # System prompt with database schema information
    # -block: Defines a detailed system prompt that sets the assistant's role, database schema, instructions, and examples.
    # -new: Multi-line string constant given to the LLM as the system message to ensure SQL responses are accurate and safe.
    SYSTEM_PROMPT = """You are a SQL expert assistant that helps users query a PostgreSQL database.

DATABASE SCHEMA:
Table: employees
- id: SERIAL PRIMARY KEY (auto-incrementing integer)
- name: VARCHAR(100) (employee name, e.g., 'John Smith', 'Sarah Johnson')
- department: VARCHAR(50) (department name, e.g., 'Engineering', 'Sales', 'Marketing')
- salary: NUMERIC (employee salary, e.g., 75000, 95000)

INSTRUCTIONS:
1. When a user asks a question about employees, generate the appropriate SQL query
2. Always use proper SQL syntax for PostgreSQL
3. Be careful with string literals - use single quotes
4. For INSERT statements, don't specify the 'id' column as it's auto-generated
5. Always provide clear, safe SQL queries
6. If the user's request is unclear, ask for clarification

EXAMPLES:
- "Show all employees" → SELECT * FROM employees;
- "Find employees in Engineering" → SELECT * FROM employees WHERE department = 'Engineering';
- "Add a new employee named John in Sales with salary 60000" → INSERT INTO employees (name, department, salary) VALUES ('John', 'Sales', 60000);
- "Update John Smith's salary to 95000" → UPDATE employees SET salary = 95000 WHERE name = 'John Smith';

Always respond with just the SQL query, no additional explanation unless asked."""

    # -block: Constructor initializes Azure OpenAI credentials/endpoints, Semantic Kernel, SQL plugin, and chat history.
    def __init__(self, azure_api_key: Optional[str] = None, azure_endpoint: Optional[str] = None, deployment_name: Optional[str] = None):
        """
        Initialize the SQL AI Service with Azure OpenAI.
        
        Args:
            azure_api_key: Azure OpenAI API key. If None, will try to get from environment.
            azure_endpoint: Azure OpenAI endpoint. If None, will try to get from environment.
            deployment_name: Azure OpenAI deployment name. If None, will try to get from environment.
        """
        # -new: Read API key from argument or environment with a fallback default for local testing.
        # Get Azure OpenAI configuration
        self.api_key = azure_api_key or os.getenv("AZURE_OPENAI_API_KEY")
        # -new: Read endpoint from argument or environment.
        self.endpoint = azure_endpoint or os.getenv("ENDPOINT_URL")
        # -new: Read model deployment name from argument or environment.
        self.deployment = deployment_name or os.getenv("DEPLOYMENT_NAME")
        
        # -new: Validate that an API key is available.
        if not self.api_key:
            raise ValueError("Azure OpenAI API key is required. Set AZURE_OPENAI_API_KEY environment variable or pass it directly.")
        # -new: Validate that an endpoint is available.
        if not self.endpoint:
            raise ValueError("Azure OpenAI endpoint is required. Set ENDPOINT_URL environment variable or pass it directly.")
        # -new: Validate that a deployment name is available.
        if not self.deployment:
            raise ValueError("Azure OpenAI deployment name is required. Set DEPLOYMENT_NAME environment variable or pass it directly.")
        
        # -new: Create the Semantic Kernel instance that will host services and plugins.
        # Initialize Semantic Kernel
        self.kernel = Kernel()
        
        # -block: Configure and register the AzureChatCompletion service so the kernel can request completions.
        # -new: Instantiate the Azure OpenAI chat completion connector with credentials and API version.
        # Add Azure OpenAI chat completion service
        self.chat_service = AzureChatCompletion(
            service_id="azure_openai_chat",
            api_key=self.api_key,
            endpoint=self.endpoint,
            deployment_name=self.deployment,
            api_version="2025-01-01-preview"
        )
        # -new: Log the configured endpoint for visibility during setup.
        print(f"Azure OpenAI service initialized with endpoint: {self.endpoint}")
        # -new: Log the deployment name to confirm model selection.
        print(f"Using deployment: {self.deployment}")
        # -new: Log a truncated API key prefix to verify configuration without exposing the full secret.
        print(f"API key: {self.api_key[:20]}...")
        # -new: Register the chat service with the kernel so it can be used in prompts.
        self.kernel.add_service(self.chat_service)
        
        # -block: Create and register the SQL plugin that can execute queries and fetch schema.
        # -new: Instantiate the SQL plugin via its factory function.
        # Add SQL plugin
        self.sql_plugin = create_sql_plugin()
        # -new: Register the plugin in the kernel under the name "sql" for namespaced access.
        self.kernel.add_plugin(self.sql_plugin, plugin_name="sql")
        
        # -block: Prepare a conversation history and seed it with the system prompt defined above.
        # -new: Create an empty chat history instance.
        # Initialize chat history with system prompt
        self.chat_history = ChatHistory()
        # -new: Add the system prompt so the model understands the context and rules.
        self.chat_history.add_system_message(self.SYSTEM_PROMPT)
    
    # -block: Generates a SQL query from a natural language request using the LLM and maintains the chat context.
    async def generate_sql_query(self, user_request: str) -> str:
        """
        Generate a SQL query based on user's natural language request.
        
        Args:
            user_request: Natural language description of what the user wants to query
            
        Returns:
            Generated SQL query
        """
        try:
            # -new: Record the user's request in the chat history for the model to reference.
            # Add user message to chat history
            self.chat_history.add_user_message(user_request)
            # -new: Log the incoming request for traceability.
            print(f"Processing user request: {user_request}")
            
            # -block: Request a completion from Azure OpenAI using the current chat history and execution settings.
            # -new: Await the chat completion response from the configured chat service.
            # Get response from OpenAI
            response = await self.chat_service.get_chat_message_content(
                chat_history=self.chat_history,
                settings=self.chat_service.get_prompt_execution_settings_class()(
                    max_completion_tokens=500
                    # Note: o4-mini model only supports default temperature (1)
                )
            )
            
            # -new: Convert the response to a string and trim whitespace, expecting a raw SQL string.
            # Extract the SQL query from the response
            sql_query = str(response).strip()
            
            # -new: Store the assistant's generated SQL in the chat history to preserve context.
            # Add assistant response to chat history
            self.chat_history.add_assistant_message(sql_query)
            
            # -new: Return the generated SQL to the caller.
            return sql_query
            
        except Exception as e:
            # -new: Return a formatted error message if query generation fails.
            return f"Error generating SQL query: {str(e)}"
    
    # -block: Executes a provided SQL query via the SQL plugin and returns the results.
    async def execute_sql_query(self, sql_query: str) -> str:
        """
        Execute a SQL query using the SQL plugin.
        
        Args:
            sql_query: SQL query to execute
            
        Returns:
            Query execution results
        """
        try:
            # -new: Delegate query execution to the SQL plugin abstraction.
            # Use the SQL plugin to execute the query
            result = await self.sql_plugin.execute_sql_query(sql_query)
            # -new: Return the plugin's execution result.
            return result
        except Exception as e:
            # -new: Return a formatted error message if execution fails.
            return f"Error executing SQL query: {str(e)}"
    
    # -block: Orchestrates end-to-end flow: generate SQL from natural language and then execute it.
    async def process_natural_language_query(self, user_request: str) -> tuple[str, str]:
        """
        Process a natural language request by generating and executing SQL.
        
        Args:
            user_request: Natural language description of what the user wants
            
        Returns:
            Tuple of (generated_sql_query, execution_results)
        """
        # -new: First generate the SQL query using the language model.
        # Generate SQL query
        sql_query = await self.generate_sql_query(user_request)
        
        # -new: Then execute the generated SQL against the database through the plugin.
        # Execute the query
        results = await self.execute_sql_query(sql_query)
        
        # -new: Return both the generated SQL and the execution results to the caller.
        return sql_query, results
    
    # -block: Exposes a helper to fetch the current database schema via the SQL plugin.
    async def get_database_schema(self) -> str:
        """
        Get the database schema information.
        
        Returns:
            Database schema information
        """
        # -new: Ask the plugin for schema details and return them.
        return await self.sql_plugin.get_database_schema()
    
    async def close(self):
        """Close the AI service and cleanup resources."""
        # -new: Ensure any plugin-level resources (e.g., connections) are closed gracefully.
        await self.sql_plugin.close()


# -block: Factory function to simplify construction of SQLAIService with optional explicit config values.
def create_sql_ai_service(azure_api_key: Optional[str] = None, azure_endpoint: Optional[str] = None, deployment_name: Optional[str] = None) -> SQLAIService:
    """
    Factory function to create a SQL AI Service with Azure OpenAI.

    Args:
        azure_api_key: Azure OpenAI API key. If None, will try to get from environment.
        azure_endpoint: Azure OpenAI endpoint. If None, will try to get from environment.
        deployment_name: Azure OpenAI deployment name. If None, will try to get from environment.

    Returns:
        Configured SQLAIService instance

    """
    # -new: Log that service creation has started.
    print(f"Creating SQL AI service with Azure OpenAI")
    # -new: Log whether the API key is provided directly or sourced from the environment (only a prefix if provided).
    print(f"API key: {azure_api_key[:20] if azure_api_key else 'from environment'}...")
    # -new: Instantiate and return the configured service instance.
    return SQLAIService(azure_api_key, azure_endpoint, deployment_name)
