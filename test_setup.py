"""
Test script to verify the setup and basic functionality
"""

import asyncio
import os
from dotenv import load_dotenv


async def test_database_connection():
    """Test database connection"""
    print("Testing database connection...")
    try:
        import asyncpg
        
        conn = await asyncpg.connect(
            host=os.getenv("DB_HOST", "localhost"),
            port=int(os.getenv("DB_PORT", "5432")),
            database=os.getenv("DB_NAME", "employees"),
            user=os.getenv("DB_USER", "postgres"),
            password=os.getenv("DB_PASSWORD", "")
        )
        
        # Test basic query
        result = await conn.fetchval("SELECT 1")
        await conn.close()
        
        print("✅ Database connection successful!")
        return True
        
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        return False


async def test_semantic_kernel_import():
    """Test Semantic Kernel imports"""
    print("Testing Semantic Kernel imports...")
    try:
        from semantic_kernel import Kernel
        from semantic_kernel.connectors.ai.open_ai import OpenAIChatCompletion
        print("✅ Semantic Kernel imports successful!")
        return True
    except Exception as e:
        print(f"❌ Semantic Kernel import failed: {e}")
        return False


async def test_openai_connection():
    """Test OpenAI API connection"""
    print("Testing OpenAI API connection...")
    try:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            print("❌ OpenAI API key not found in environment variables")
            return False
        
        from semantic_kernel.connectors.ai.open_ai import OpenAIChatCompletion
        from semantic_kernel.contents import ChatHistory
        
        chat_service = OpenAIChatCompletion(
            service_id="test",
            api_key=api_key,
            ai_model_id="gpt-3.5-turbo"
        )
        
        # Test a simple completion
        chat_history = ChatHistory()
        chat_history.add_user_message("Say 'Hello, World!'")
        
        response = await chat_service.get_chat_message_content(
            chat_history=chat_history,
            settings=chat_service.get_prompt_execution_settings_class()(
                max_tokens=10,
                temperature=0.1
            )
        )
        
        print("✅ OpenAI API connection successful!")
        print(f"   Response: {str(response).strip()}")
        return True
        
    except Exception as e:
        print(f"❌ OpenAI API connection failed: {e}")
        return False


async def test_sql_plugin():
    """Test SQL plugin functionality"""
    print("Testing SQL plugin...")
    try:
        from sql_plugin import create_sql_plugin
        
        plugin = create_sql_plugin()
        schema = await plugin.get_database_schema()
        
        print("✅ SQL plugin creation successful!")
        print(f"   Schema info available: {len(schema)} characters")
        
        await plugin.close()
        return True
        
    except Exception as e:
        print(f"❌ SQL plugin test failed: {e}")
        return False


async def main():
    """Run all tests"""
    print("🧪 Running setup tests...\n")
    
    # Load environment variables
    load_dotenv()
    
    tests = [
        ("Environment Variables", test_env_vars),
        ("Semantic Kernel", test_semantic_kernel_import),
        ("Database Connection", test_database_connection),
        ("OpenAI API", test_openai_connection),
        ("SQL Plugin", test_sql_plugin),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        print(f"\n--- {test_name} ---")
        try:
            result = await test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ {test_name} failed with exception: {e}")
            results.append((test_name, False))
    
    # Summary
    print("\n" + "="*50)
    print("TEST SUMMARY")
    print("="*50)
    
    passed = 0
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{test_name}: {status}")
        if result:
            passed += 1
    
    print(f"\nPassed: {passed}/{len(results)} tests")
    
    if passed == len(results):
        print("\n🎉 All tests passed! You're ready to run the main application.")
        print("Run: python main.py")
    else:
        print("\n⚠️  Some tests failed. Please check the errors above.")
        print("Make sure you have:")
        print("1. Created a .env file with your credentials")
        print("2. PostgreSQL running with the 'employees' database")
        print("3. Valid OpenAI API key")


def test_env_vars():
    """Test environment variables"""
    print("Testing environment variables...")
    
    required_vars = ["OPENAI_API_KEY", "DB_PASSWORD"]
    missing_vars = []
    
    for var in required_vars:
        if not os.getenv(var):
            missing_vars.append(var)
    
    if missing_vars:
        print(f"❌ Missing environment variables: {', '.join(missing_vars)}")
        print("   Please check your .env file")
        return False
    else:
        print("✅ Required environment variables found!")
        return True


if __name__ == "__main__":
    asyncio.run(main())
