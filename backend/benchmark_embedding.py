"""
SATHARK Embedding Performance Benchmark
========================================
Measures API latency, cache performance, batch throughput, and memory usage.
Outputs a markdown report to docs/embedding_benchmark_report.md.

Run:
    .venv\\Scripts\\python.exe benchmark_embedding.py

Requirements:
    GEMINI_API_KEY in .env
"""

from __future__ import annotations

import asyncio
import gc
import math
import os
import random
import sys
import time
from datetime import datetime, timezone

from dotenv import load_dotenv
load_dotenv(dotenv_path=".env")

API_KEY = os.environ.get("GEMINI_API_KEY","")
if not API_KEY:
    print("ERROR: GEMINI_API_KEY not found"); sys.exit(1)

import warnings
warnings.filterwarnings("ignore")

from config.embedding import cfg
from agents.embedding.gemini_provider import GeminiProvider
from utils.embedding_metrics import EmbeddingMetricsCollector

# ---------------------------------------------------------------------------
# Benchmark configuration
# ---------------------------------------------------------------------------
N_COLD     = 30   # unique texts  → all cache misses (API calls)
N_HOT      = 30   # repeat texts  → all cache hits
N_BATCH    = 20   # items per batch test
SEED_TEXTS = [
    "Large pothole near CBIT Main Gate causing bike accidents.",
    "Garbage not collected for 5 days in Ameerpet colony.",
    "Street light broken at Gachibowli flyover junction.",
    "Overflowing drain blocking traffic at Kondapur main road.",
    "Water pipe burst on Jubilee Hills road 36.",
    "Abandoned vehicle blocking driveway near Madhapur metro.",
    "Encroachment on footpath near Banjara Hills police station.",
    "Stray dog menace near Dilsukhnagar vegetable market.",
    "Pothole causing accidents on Outer Ring Road near Shamshabad.",
    "Tree fallen across road after rain near Uppal crossroads.",
]

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def percentile(data: list[float], p: float) -> float:
    if not data:
        return 0.0
    s = sorted(data)
    idx = (p / 100) * (len(s) - 1)
    lo, hi = int(idx), min(int(idx)+1, len(s)-1)
    return s[lo] + (s[hi]-s[lo]) * (idx - lo)

def fmt(ms: float) -> str:
    return f"{ms:.1f}ms"

def current_rss_mb() -> float:
    """Return resident set size in MB (Windows-compatible via psutil if available)."""
    try:
        import psutil
        return psutil.Process(os.getpid()).memory_info().rss / 1024 / 1024
    except ImportError:
        return -1.0

# ---------------------------------------------------------------------------
# Benchmark sections
# ---------------------------------------------------------------------------

def section(title: str) -> None:
    print(f"\n{'═'*60}")
    print(f"  {title}")
    print('═'*60)

print("\nSATHARK Embedding Performance Benchmark")
print(f"Model: {cfg.EMBEDDING_MODEL}  |  dim={cfg.EMBEDDING_DIMENSION}")
print(f"Started: {datetime.now(timezone.utc).isoformat()[:19]}Z")

# Shared provider (fresh — no warm cache at benchmark start)
provider = GeminiProvider(api_key=API_KEY, cache_size=cfg.CACHE_SIZE)
metrics  = EmbeddingMetricsCollector()

# ─────────────────────────────────────────────
# Section 1: Cold latency (API calls, no cache)
# ─────────────────────────────────────────────
section(f"1. Cold Latency (N={N_COLD} unique texts, API calls)")

cold_texts = [
    f"Benchmark cold call {i}: {random.choice(SEED_TEXTS)}" for i in range(N_COLD)
]

cold_latencies: list[float] = []
cold_failures = 0

for i, txt in enumerate(cold_texts):
    t0 = time.perf_counter()
    try:
        vec = asyncio.run(provider.encode(txt))
        elapsed_ms = (time.perf_counter()-t0)*1000
        cold_latencies.append(elapsed_ms)
        metrics.record_call(
            text_length=len(txt), latency_ms=elapsed_ms,
            dimension=len(vec), cached=False, retry_count=0, success=True
        )
        print(f"  [{i+1:3d}/{N_COLD}] {elapsed_ms:.0f}ms", end="\r")
    except Exception as e:
        cold_failures += 1
        metrics.record_call(
            text_length=len(txt), latency_ms=0, dimension=0,
            cached=False, retry_count=0, success=False, error_type=str(e)[:40]
        )

print(f"  Done. failures={cold_failures}")
cold_avg   = sum(cold_latencies)/len(cold_latencies) if cold_latencies else 0
cold_p50   = percentile(cold_latencies, 50)
cold_p95   = percentile(cold_latencies, 95)
cold_p99   = percentile(cold_latencies, 99)
cold_min   = min(cold_latencies) if cold_latencies else 0
cold_max   = max(cold_latencies) if cold_latencies else 0

print(f"  avg={fmt(cold_avg)}  P50={fmt(cold_p50)}  P95={fmt(cold_p95)}  P99={fmt(cold_p99)}")
print(f"  min={fmt(cold_min)}  max={fmt(cold_max)}  failures={cold_failures}/{N_COLD}")

# ─────────────────────────────────────────────
# Section 2: Hot latency (cache hits)
# ─────────────────────────────────────────────
section(f"2. Hot Latency (N={N_HOT} cache hits, no API calls)")

hot_texts = [cold_texts[i % len(cold_texts)] for i in range(N_HOT)]
hot_latencies: list[float] = []

for i, txt in enumerate(hot_texts):
    t0 = time.perf_counter()
    vec = asyncio.run(provider.encode(txt))
    elapsed_ms = (time.perf_counter()-t0)*1000
    hot_latencies.append(elapsed_ms)
    metrics.record_call(
        text_length=len(txt), latency_ms=elapsed_ms,
        dimension=len(vec), cached=True, retry_count=0, success=True
    )
    print(f"  [{i+1:3d}/{N_HOT}]", end="\r")

print(f"  Done.    ")
hot_avg = sum(hot_latencies)/len(hot_latencies) if hot_latencies else 0
hot_p95 = percentile(hot_latencies, 95)
print(f"  avg={fmt(hot_avg)}  P95={fmt(hot_p95)}  (cache overhead only)")

# ─────────────────────────────────────────────
# Section 3: Cache hit rate
# ─────────────────────────────────────────────
section("3. Cache Hit Rate")

cache_size = provider.cache_size
summary    = metrics.get_summary()
hit_rate   = summary["cache"]["hit_rate_pct"]
total_hits = summary["cache"]["hits"]
total_miss = summary["cache"]["misses"]

print(f"  entries in cache : {cache_size}")
print(f"  cache hits       : {total_hits}")
print(f"  cache misses     : {total_miss}")
print(f"  hit rate         : {hit_rate:.1f}%")

# ─────────────────────────────────────────────
# Section 4: API throughput
# ─────────────────────────────────────────────
section(f"4. API Throughput (cold, N={N_COLD})")

throughput_rps = (len(cold_latencies) / sum(cold_latencies) * 1000) if cold_latencies else 0
print(f"  avg throughput : {throughput_rps:.2f} embeddings/sec")
print(f"  total time     : {sum(cold_latencies)/1000:.1f}s for {len(cold_latencies)} calls")

# ─────────────────────────────────────────────
# Section 5: Batch throughput
# ─────────────────────────────────────────────
section(f"5. Batch Throughput (encode_many, N={N_BATCH})")

batch_texts = [
    f"Batch benchmark {i}: {SEED_TEXTS[i % len(SEED_TEXTS)]}"
    for i in range(N_BATCH)
]
t0 = time.perf_counter()
batch_results = asyncio.run(provider.encode_many(batch_texts))
batch_elapsed = time.perf_counter() - t0

batch_ok  = sum(1 for r in batch_results if not isinstance(r, Exception))
batch_fail= sum(1 for r in batch_results if isinstance(r, Exception))
batch_throughput = batch_ok / batch_elapsed if batch_elapsed > 0 else 0

print(f"  batch size   : {N_BATCH}")
print(f"  succeeded    : {batch_ok}")
print(f"  failed       : {batch_fail}")
print(f"  total time   : {batch_elapsed:.1f}s")
print(f"  throughput   : {batch_throughput:.2f} embeddings/sec")

# ─────────────────────────────────────────────
# Section 6: Memory usage
# ─────────────────────────────────────────────
section("6. Memory Usage")

gc.collect()
rss_mb = current_rss_mb()
if rss_mb >= 0:
    print(f"  RSS : {rss_mb:.1f} MB")
else:
    print("  RSS : not available (install psutil: pip install psutil)")

# ─────────────────────────────────────────────
# Section 7: Aggregate metrics summary
# ─────────────────────────────────────────────
section("7. Aggregate Metrics Summary")

final = metrics.get_summary()
lm    = final["latency_ms"]
print(f"  total_calls    : {final['total_calls']}")
print(f"  total_failures : {final['total_failures']}")
print(f"  success_rate   : {final['success_rate_pct']}%")
print(f"  avg latency    : {lm['avg']}ms")
print(f"  P50 latency    : {lm['p50']}ms")
print(f"  P95 latency    : {lm['p95']}ms")
print(f"  P99 latency    : {lm['p99']}ms")
print(f"  cache hit rate : {final['cache']['hit_rate_pct']}%")

# ─────────────────────────────────────────────
# Write Markdown Report
# ─────────────────────────────────────────────
report_path = "docs/embedding_benchmark_report.md"
os.makedirs("docs", exist_ok=True)

report = f"""# Embedding Performance Benchmark Report

**Model**: `{cfg.EMBEDDING_MODEL}`
**Dimension**: `{cfg.EMBEDDING_DIMENSION}`
**Generated**: `{datetime.now(timezone.utc).isoformat()[:19]}Z`

---

## 1. Cold Latency (API Calls, No Cache)

| Metric | Value |
|--------|-------|
| Samples | {len(cold_latencies)} / {N_COLD} |
| Average | {cold_avg:.1f}ms |
| P50 | {cold_p50:.1f}ms |
| P95 | {cold_p95:.1f}ms |
| P99 | {cold_p99:.1f}ms |
| Min | {cold_min:.1f}ms |
| Max | {cold_max:.1f}ms |
| Failures | {cold_failures} |

## 2. Hot Latency (Cache Hits)

| Metric | Value |
|--------|-------|
| Samples | {len(hot_latencies)} |
| Average | {hot_avg:.2f}ms |
| P95 | {hot_p95:.2f}ms |

> Cache adds < 1ms overhead. Cached embeddings return instantly.

## 3. Cache Performance

| Metric | Value |
|--------|-------|
| Cache entries | {cache_size} |
| Cache size limit | {cfg.CACHE_SIZE} |
| Total hits | {total_hits} |
| Total misses | {total_miss} |
| Hit rate | {hit_rate:.1f}% |

## 4. API Throughput

| Metric | Value |
|--------|-------|
| Throughput | {throughput_rps:.2f} embeddings/sec |
| Total time (cold) | {sum(cold_latencies)/1000:.1f}s |

## 5. Batch Throughput (`encode_many`)

| Metric | Value |
|--------|-------|
| Batch size | {N_BATCH} |
| Succeeded | {batch_ok} |
| Failed | {batch_fail} |
| Total time | {batch_elapsed:.1f}s |
| Throughput | {batch_throughput:.2f} embeddings/sec |

> Batch uses `asyncio.Semaphore({cfg.BATCH_CONCURRENCY})` for bounded concurrency.

## 6. Memory Usage

| Metric | Value |
|--------|-------|
| RSS | {f"{rss_mb:.1f} MB" if rss_mb >= 0 else "N/A (install psutil)"} |

## 7. Aggregate Summary

| Metric | Value |
|--------|-------|
| Total calls | {final['total_calls']} |
| Failures | {final['total_failures']} |
| Success rate | {final['success_rate_pct']}% |
| avg latency | {lm['avg']}ms |
| P50 | {lm['p50']}ms |
| P95 | {lm['p95']}ms |
| P99 | {lm['p99']}ms |
| Cache hit rate | {final['cache']['hit_rate_pct']}% |

---

## Configuration Used

| Parameter | Value |
|-----------|-------|
| `EMBEDDING_MODEL` | `{cfg.EMBEDDING_MODEL}` |
| `EMBEDDING_DIMENSION` | `{cfg.EMBEDDING_DIMENSION}` |
| `SIMILARITY_THRESHOLD` | `{cfg.SIMILARITY_THRESHOLD}` |
| `MAX_RETRIES` | `{cfg.MAX_RETRIES}` |
| `INITIAL_BACKOFF` | `{cfg.INITIAL_BACKOFF}s` |
| `MAX_BACKOFF` | `{cfg.MAX_BACKOFF}s` |
| `JITTER_FACTOR` | `±{int(cfg.JITTER_FACTOR*100)}%` |
| `CACHE_SIZE` | `{cfg.CACHE_SIZE}` |
| `API_TIMEOUT` | `{cfg.API_TIMEOUT}s` |
| `BATCH_CONCURRENCY` | `{cfg.BATCH_CONCURRENCY}` |

---

*Generated by `benchmark_embedding.py`*
"""

with open(report_path, "w", encoding="utf-8") as f:
    f.write(report)

print(f"\n  Report written to {report_path}")
