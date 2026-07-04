# 🛡️ Smart API Rate Limiter & Gateway

A production-grade, distributed ASGI middleware engine built with **FastAPI** and **Redis**. 

This project goes beyond basic rate limiting by implementing a fully async, high-concurrency architecture. It features perfect atomicity via embedded Lua scripts, an O(1) Web Application Firewall (WAF), and Dynamic Cost routing to intelligently protect backend resources.

## ✨ Core Features & System Design

* **🚀 Distributed & Atomic (Redis + Lua):** Utilizes a Redis Connection Pool to scale horizontally across multiple instances. Race conditions are completely eliminated under heavy concurrent load—**validated by blasting the server with 100+ simultaneous asynchronous requests**—by executing mathematical logic natively inside Redis memory.
* **🧠 Advanced Algorithmic Engines:**
  * **Distributed Sliding Window Log:** Leverages Redis Sorted Sets (`ZSET`) for atomic, rolling window accuracy, ensuring exact request tracking down to the millisecond.
  * **Math-Based Token Bucket (Lazy Evaluation):** Calculates fractional token replenishment on the fly using Epoch time in O(1) time, avoiding expensive background daemon threads.
* **⚖️ Dynamic Cost Routing:** Not all API endpoints are equal. The engine supports assigning varying "weights" to different routes (e.g., `/health` costs 1 token, `/api/data` costs 10 tokens), intelligently draining the capacity bucket based on actual compute cost.
* **🧱 O(1) Web Application Firewall (WAF):** A security interceptor layer utilizing native Python `set()` hash tables. Malicious IPs are blacklisted and dropped instantly (Fail-Fast) before any rate-limit math occurs, while internal microservices can be whitelisted to bypass throttling entirely.
* **🛡️ Graceful Degradation:** If the distributed cache (Redis) goes offline, the middleware automatically catches the connection failure and seamlessly routes traffic to thread-safe, in-memory local data structures without dropping active requests.

## 🛠️ Tech Stack
* **Language:** Python 3.10+
* **Framework:** FastAPI / Starlette (Asynchronous ASGI Middleware)
* **Distributed Cache & Logic:** Redis, `redis.asyncio`, Embedded Lua Scripts
* **Testing & Load Validation:** Pytest, HTTPX, `aiohttp`, `asyncio`

## 📂 Architecture & Workflow

```text
smart-rate-limiter/
│
├── src/
│   └── rate_limiter/
│       ├── main.py          # FastAPI Application & Orchestration
│       ├── limiter.py       # Async Middleware (WAF Intercept & Dynamic Cost)
│       ├── algorithms.py    # Core Math, Lua Scripts, & Redis Logic
│       ├── storage.py       # Connection Pooling & O(1) Security Sets
│       └── config.py        # Environment & Engine Configurations
│
├── scripts/
│   └── load_test.py         # Async script firing 100 concurrent requests
│
├── tests/
│   ├── test_algorithms.py   # Isolated Unit Tests for Math/Logic
│   └── test_limiter.py      # E2E Integration & WAF Tests via TestClient
│
├── requirements.txt
└── README.md
```

## 💻 Installation & Setup

1. **Clone the repository:**
   ```bash
   git clone [https://github.com/YOUR_USERNAME/smart-rate-limiter.git](https://github.com/YOUR_USERNAME/smart-rate-limiter.git)
   cd smart-rate-limiter
   ```

2. **Create a virtual environment and install dependencies:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Ensure Redis is running (Optional but recommended):**
   * Start a local Redis server on port `6379`. (If Redis is not detected, the app gracefully falls back to local memory mode).

4. **Start the API Server:**
   ```bash
   uvicorn src.rate_limiter.main:app --reload
   ```

## 📡 API Usage & Interactive Endpoints

Once the server is running (`http://localhost:8000`), you can test the Gateway.

**1. Check System Status:**
```bash
curl http://localhost:8000/status
```
*Returns active configuration, WAF state, and the active backend (Redis vs. Local).*

**2. Test the Rate Limiter (Protected Endpoint):**
```bash
curl -i http://localhost:8000/api/data
```
*Spam this endpoint to trigger the `429 Too Many Requests` short-circuit.*

**3. Dynamically Blacklist an IP (WAF Test):**
```bash
curl -X POST "http://localhost:8000/api/security/blacklist" \
     -H "Content-Type: application/json" \
     -d '{"ip": "127.0.0.1"}'
```
*Subsequent requests to `/api/data` will instantly return a `403 Forbidden`.*

## 🧪 Testing & Load Validation

This project maintains strict test coverage to validate algorithmic accuracy, prevent state leaks, and prove concurrency stability.

**1. Run the Standard Test Suite:**
Validates Dynamic Cost mathematics, WAF enforcement, and state isolation.
```bash
pytest -v
```

**2. Run the High-Concurrency Load Test:**
Proves the atomicity of the Redis Lua scripts. This script utilizes `asyncio` and `aiohttp` to blast the server with 100 simultaneous requests in less than a second. It verifies that exactly the right amount of requests pass the dynamic cost threshold while the rest are blocked, confirming zero race conditions.
```bash
python scripts/load_test.py
```

## 🤝 Author
**Thulasi Rahul J**
* Software Engineer
* https://www.linkedin.com/in/thulasirahulj/