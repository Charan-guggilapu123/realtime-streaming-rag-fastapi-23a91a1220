"""Benchmark script for testing RAG application performance."""
import asyncio
import time
import json
import statistics
from typing import List
import websockets
import aiohttp


BACKEND_URL = "http://localhost:8000"
WS_URL = "ws://localhost:8000/query"


async def measure_time_to_first_token(query: str) -> float:
    """Measure time to first token for a query."""
    start_time = time.time()
    first_token_time = None
    
    try:
        async with websockets.connect(WS_URL) as websocket:
            await websocket.send(json.dumps({"query": query}))
            
            async for message in websocket:
                data = json.loads(message)
                if data["type"] == "token" and first_token_time is None:
                    first_token_time = time.time() - start_time
                    break
                elif data["type"] == "error":
                    return -1
    except Exception as e:
        print(f"Error: {e}")
        return -1
    
    return first_token_time


async def run_ttft_benchmark(iterations: int = 10) -> dict:
    """Run time-to-first-token benchmark."""
    print(f"\n=== Running TTFT Benchmark ({iterations} iterations) ===")
    
    query = "What is machine learning?"
    times = []
    
    for i in range(iterations):
        ttft = await measure_time_to_first_token(query)
        if ttft > 0:
            times.append(ttft)
            print(f"Iteration {i+1}: {ttft*1000:.2f}ms")
        await asyncio.sleep(1)  # Small delay between requests
    
    if not times:
        return {"error": "All attempts failed"}
    
    return {
        "metric": "Time to First Token",
        "iterations": len(times),
        "average_ms": statistics.mean(times) * 1000,
        "min_ms": min(times) * 1000,
        "max_ms": max(times) * 1000,
        "median_ms": statistics.median(times) * 1000,
        "stdev_ms": statistics.stdev(times) * 1000 if len(times) > 1 else 0
    }


async def measure_document_ingestion(file_path: str) -> float:
    """Measure document ingestion time."""
    start_time = time.time()
    
    try:
        async with aiohttp.ClientSession() as session:
            with open(file_path, 'rb') as f:
                data = aiohttp.FormData()
                data.add_field('file', f, filename=file_path.split('/')[-1])
                
                async with session.post(f"{BACKEND_URL}/ingest", data=data) as response:
                    if response.status == 200:
                        result = await response.json()
                        task_id = result.get("task_id")
                        
                        # Poll for completion
                        while True:
                            await asyncio.sleep(1)
                            async with session.get(f"{BACKEND_URL}/ingest/status/{task_id}") as status_response:
                                if status_response.status == 200:
                                    status_data = await status_response.json()
                                    if status_data["status"] == "completed":
                                        return time.time() - start_time
                                    elif status_data["status"] == "failed":
                                        return -1
    except Exception as e:
        print(f"Error: {e}")
        return -1


async def concurrent_query_test(num_users: int, queries_per_user: int) -> dict:
    """Test concurrent user queries."""
    print(f"\n=== Running Concurrent Users Test ({num_users} users, {queries_per_user} queries each) ===")
    
    queries = [
        "What is artificial intelligence?",
        "Explain machine learning",
        "What is deep learning?",
        "How does neural network work?",
        "What are the applications of AI?"
    ]
    
    async def user_session(user_id: int):
        """Simulate a single user session."""
        results = []
        for i in range(queries_per_user):
            query = queries[i % len(queries)]
            start = time.time()
            
            try:
                async with websockets.connect(WS_URL) as websocket:
                    await websocket.send(json.dumps({"query": query}))
                    
                    tokens_received = 0
                    async for message in websocket:
                        data = json.loads(message)
                        if data["type"] == "token":
                            tokens_received += 1
                        elif data["type"] == "done":
                            duration = time.time() - start
                            results.append({
                                "success": True,
                                "duration": duration,
                                "tokens": tokens_received
                            })
                            break
                        elif data["type"] == "error":
                            results.append({"success": False})
                            break
            except Exception as e:
                print(f"User {user_id} error: {e}")
                results.append({"success": False})
            
            await asyncio.sleep(0.5)
        
        return results
    
    # Run all user sessions concurrently
    start_time = time.time()
    all_results = await asyncio.gather(*[user_session(i) for i in range(num_users)])
    total_time = time.time() - start_time
    
    # Analyze results
    flat_results = [r for user_results in all_results for r in user_results]
    successful = [r for r in flat_results if r.get("success")]
    
    return {
        "metric": "Concurrent Users",
        "num_users": num_users,
        "queries_per_user": queries_per_user,
        "total_queries": len(flat_results),
        "successful_queries": len(successful),
        "success_rate": len(successful) / len(flat_results) * 100,
        "total_time_seconds": total_time,
        "average_query_time_seconds": statistics.mean([r["duration"] for r in successful]) if successful else 0
    }


async def main():
    """Run all benchmarks."""
    print("Starting RAG Application Benchmarks...")
    print("=" * 60)
    
    results = {}
    
    # 1. Time to First Token
    ttft_results = await run_ttft_benchmark(iterations=10)
    results["time_to_first_token"] = ttft_results
    
    # 2. Concurrent Users
    concurrent_results = await concurrent_query_test(num_users=10, queries_per_user=5)
    results["concurrent_users"] = concurrent_results
    
    # Save results
    with open("benchmark_results.json", "w") as f:
        json.dump(results, f, indent=2)
    
    print("\n" + "=" * 60)
    print("Benchmark Results Summary:")
    print("=" * 60)
    print(json.dumps(results, indent=2))
    print("\nResults saved to benchmark_results.json")


if __name__ == "__main__":
    asyncio.run(main())
