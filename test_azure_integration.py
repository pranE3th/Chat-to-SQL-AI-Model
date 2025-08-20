"""
Test script to verify Azure OpenAI integration
"""

import asyncio
import os
from dotenv import load_dotenv
from ai_service import create_sql_ai_service

async def test_azure_openai():
    """Test Azure OpenAI integration"""
    
    # Load environment variables
    load_dotenv()
    
    print("Testing Azure OpenAI Integration...")
    print("="*50)
    
    try:
        # Create AI service with Azure OpenAI
        ai_service = create_sql_ai_service()
        
        # Test a simple SQL query generation
        test_query = "Show all employees"
        print(f"Test Query: {test_query}")
        print("-"*30)
        
        # Generate SQL query
        sql_query = await ai_service.generate_sql_query(test_query)
        print(f"Generated SQL: {sql_query}")
        
        # Test database schema retrieval
        print("\nTesting database schema retrieval...")
        schema = await ai_service.get_database_schema()
        print(f"Database Schema: {schema}")
        
        # Cleanup
        await ai_service.close()
        
        print("\n[SUCCESS] Azure OpenAI integration test completed successfully!")
        
    except Exception as e:
        print(f"[ERROR] Error during testing: {e}")
        print("\nPlease check:")
        print("1. Azure OpenAI API key is correct")
        print("2. Azure endpoint URL is correct")
        print("3. Deployment name is correct")
        print("4. PostgreSQL database is running")

if __name__ == "__main__":
    asyncio.run(test_azure_openai())
