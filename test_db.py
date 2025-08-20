import asyncio
import asyncpg
import os
from dotenv import load_dotenv

async def test_db():
    load_dotenv()
    
    print("Testing database connection...")
    try:
        conn = await asyncpg.connect(
            host=os.getenv("DB_HOST", "localhost"),
            port=int(os.getenv("DB_PORT", "5432")),
            database=os.getenv("DB_NAME", "employees"),
            user=os.getenv("DB_USER", "postgres"),
            password=os.getenv("DB_PASSWORD", "praneeth25")
        )
        
        print("✅ Connected to database!")
        
        # Test query
        rows = await conn.fetch("SELECT * FROM employees LIMIT 3")
        print(f"✅ Query successful! Found {len(rows)} rows")
        
        for row in rows:
            print(f"  {row}")
        
        await conn.close()
        print("✅ Database test complete!")
        
    except Exception as e:
        print(f"❌ Database error: {e}")

if __name__ == "__main__":
    asyncio.run(test_db())
