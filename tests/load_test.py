import asyncio
import aiohttp
import time
from collections import Counter

# Configuration
TARGET_URL = "http://localhost:8000/api/data"
TOTAL_REQUESTS = 100  # Firing 100 requests simultaneously

async def fetch(session, url, request_id):
    """Fires a single HTTP GET request and returns the status code."""
    try:
        async with session.get(url) as response:
            return response.status
    except Exception as e:
        return f"Error: {e}"

async def main():
    print(f"🚀 Initializing High-Concurrency Load Test...")
    print(f"🎯 Target: {TARGET_URL}")
    print(f"🔥 Firing {TOTAL_REQUESTS} simultaneous requests...")
    print("-" * 40)
    
    start_time = time.time()
    
    # We use aiohttp to fire requests asynchronously without blocking the thread
    async with aiohttp.ClientSession() as session:
        # Create a list of 100 tasks to execute at the exact same time
        tasks = [fetch(session, TARGET_URL, i) for i in range(TOTAL_REQUESTS)]
        
        # asyncio.gather unleashes all tasks concurrently
        results = await asyncio.gather(*tasks)
        
    end_time = time.time()
    
    # Tally the results
    status_counts = Counter(results)
    
    # Calculate performance metrics
    time_taken = end_time - start_time
    requests_per_second = TOTAL_REQUESTS / time_taken if time_taken > 0 else 0
    
    # Output the results
    print("📊 LOAD TEST RESULTS:")
    print("-" * 40)
    print(f"⏱️  Total Time Taken: {time_taken:.3f} seconds")
    print(f"⚡ Requests / Second: {requests_per_second:.0f} req/s")
    print("-" * 40)
    
    # Since our limit is 100 tokens, and /api/data costs 10 tokens per request,
    # we expect EXACTLY 10 to pass and 90 to be blocked.
    successes = status_counts.get(200, 0)
    blocked = status_counts.get(429, 0)
    
    print(f"✅ Allowed (200 OK):             {successes}")
    print(f"⛔ Blocked (429 Too Many Req):   {blocked}")
    
    if successes == 10 and blocked == 90:
        print("\n🏆 VERDICT: PERFECT ATOMICITY ACHIEVED!")
        print("The Redis Lua script perfectly prevented race conditions.")
    else:
        print("\n⚠️ VERDICT: Inconsistent. Check your rate limit configurations.")

if __name__ == "__main__":
    # Ensure the user has the required library installed
    try:
        import aiohttp
    except ImportError:
        print("❌ Missing dependency: aiohttp")
        print("Please run: pip install aiohttp")
        exit(1)
        
    # Run the async event loop
    asyncio.run(main())