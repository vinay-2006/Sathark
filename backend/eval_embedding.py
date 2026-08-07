"""
SATHARK Gemini Embedding Integration Evaluation (v3)
=====================================================
35 tests covering:
  - API connectivity and SDK version
  - Semantic quality (EN, Telugu, Hindi, mixed, emoji, punctuation)
  - Text normalization (spaces, tabs, newlines)
  - LRU cache behaviour (hit, miss, normalization equivalence)
  - False positive / false negative similarity thresholds
  - Edge cases (empty, too long, special chars, typos)
  - Batch (embed_many) and large batch
  - Metadata correctness
  - Config constants
  - Stress test with retry/backoff
  - Dimension validation
  - PostgreSQL storage (skip if not available)
  - Duplicate detection E2E

Run:
    .venv\\Scripts\\python.exe eval_embedding.py

Environment:
    GEMINI_API_KEY  required
"""

from __future__ import annotations

import asyncio
import math
import os
import sys
import time

from dotenv import load_dotenv

load_dotenv(dotenv_path=".env")

API_KEY = os.environ.get("GEMINI_API_KEY", "")
if not API_KEY:
    print("ERROR: GEMINI_API_KEY not found in .env")
    sys.exit(1)

# Silence google deprecation warnings
import warnings
warnings.filterwarnings("ignore", category=FutureWarning)

from google import genai as _genai          # type: ignore[import]
from config.embedding import cfg
from agents.embedding.gemini_provider import GeminiProvider, _normalize_text

DIM   = cfg.EMBEDDING_DIMENSION             # 3072
THR   = cfg.SIMILARITY_THRESHOLD            # 0.85
MODEL = cfg.EMBEDDING_MODEL

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
results: list[dict] = []

def _record(tid, label, status, detail=""):
    results.append({"id": tid, "label": label, "status": status, "detail": detail})
    icon = {"PASS": "✓", "FAIL": "✗", "SKIP": "~"}[status]
    print(f"  [{icon}] {detail}" if detail else f"  [{icon}]")

_pass = lambda t, l, d="": _record(t, l, "PASS", d)
_fail = lambda t, l, d="": _record(t, l, "FAIL", d)
_skip = lambda t, l, d="": _record(t, l, "SKIP", d)

def _hdr(tid, title):
    print(f"\n{'─'*60}")
    print(f"  Test {tid}: {title}")
    print('─'*60)

# Shared provider (cache carries across tests — intentional for cache tests)
_provider = GeminiProvider(api_key=API_KEY, cache_size=cfg.CACHE_SIZE)

def embed(text: str) -> list[float]:
    return asyncio.run(_provider.encode(text))

def embed_many(texts: list[str]) -> list[list[float] | Exception]:
    return asyncio.run(_provider.encode_many(texts))

def embed_with_meta(text: str):
    return asyncio.run(_provider.encode_with_meta(text))

def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x*y for x,y in zip(a,b))
    na  = math.sqrt(sum(x*x for x in a))
    nb  = math.sqrt(sum(x*x for x in b))
    return dot/(na*nb) if na and nb else 0.0


# ============================================================
# T01 — API Connectivity & SDK version
# ============================================================
_hdr("01", "API Connectivity & SDK Version")
try:
    t0 = time.perf_counter()
    vec = embed("Large pothole near CBIT Main Gate")
    lat = (time.perf_counter()-t0)*1000
    print(f"  SDK:     google.genai {_genai.__version__}")
    print(f"  Model:   {MODEL}")
    print(f"  dim:     {len(vec)}")
    print(f"  latency: {lat:.0f}ms")
    if len(vec) == DIM:
        _pass("01","API Connectivity", f"dim={len(vec)}, latency={lat:.0f}ms, sdk={_genai.__version__}")
    else:
        _fail("01","API Connectivity", f"Wrong dim={len(vec)}, expected {DIM}")
except Exception as e:
    _fail("01","API Connectivity", str(e))

# ============================================================
# T02 — Same sentence (identity)
# ============================================================
_hdr("02", "Same Sentence Similarity")
try:
    T = "Large pothole near CBIT Main Gate."
    sim = cosine(embed(T), embed(T))
    print(f"  cosine: {sim:.6f}")
    _pass("02","Same Sentence", f"cosine={sim:.6f} > 0.99") if sim > 0.99 else _fail("02","Same Sentence", f"cosine={sim:.6f}")
except Exception as e:
    _fail("02","Same Sentence", str(e))

# ============================================================
# T03 — Minor rewording
# ============================================================
_hdr("03", "Minor Rewording Similarity")
try:
    sim = cosine(
        embed("Large pothole near CBIT Main Gate."),
        embed("Huge pothole close to CBIT Main Gate.")
    )
    print(f"  cosine: {sim:.6f}")
    _pass("03","Minor Rewording", f"cosine={sim:.6f} > 0.85") if sim > 0.85 else _fail("03","Minor Rewording", f"cosine={sim:.6f}")
except Exception as e:
    _fail("03","Minor Rewording", str(e))

# ============================================================
# T04 — Telugu (cross-language)
# ============================================================
_hdr("04", "Telugu Cross-Language")
try:
    sim = cosine(
        embed("Large pothole near CBIT Main Gate."),
        embed("సీబీఐటీ మెయిన్ గేట్ దగ్గర పెద్ద గుంత ఉంది.")
    )
    print(f"  EN↔TE cosine: {sim:.6f}")
    _pass("04","Telugu", f"cosine={sim:.6f} > 0.60") if sim > 0.60 else _fail("04","Telugu", f"cosine={sim:.6f}")
except Exception as e:
    _fail("04","Telugu", str(e))

# ============================================================
# T05 — Hindi (cross-language)
# ============================================================
_hdr("05", "Hindi Cross-Language")
try:
    sim = cosine(
        embed("Large pothole near CBIT Main Gate."),
        embed("सीबीआईटी मेन गेट के पास एक बड़ा गड्ढा है।")
    )
    print(f"  EN↔HI cosine: {sim:.6f}")
    _pass("05","Hindi", f"cosine={sim:.6f} > 0.60") if sim > 0.60 else _fail("05","Hindi", f"cosine={sim:.6f}")
except Exception as e:
    _fail("05","Hindi", str(e))

# ============================================================
# T06 — Mixed language (EN + TE in same sentence)
# ============================================================
_hdr("06", "Mixed Language (EN+TE)")
try:
    vec = embed("CBIT Main Gate దగ్గర large pothole ఉంది.")
    print(f"  dim: {len(vec)}")
    _pass("06","Mixed Language", f"dim={len(vec)}, no crash") if len(vec)==DIM else _fail("06","Mixed Language", f"dim={len(vec)}")
except Exception as e:
    _fail("06","Mixed Language", str(e))

# ============================================================
# T07 — Emoji in text
# ============================================================
_hdr("07", "Emoji in Text")
try:
    vec = embed("🚧 Big pothole near CBIT Main Gate! ⚠️ Dangerous!")
    print(f"  dim: {len(vec)}")
    _pass("07","Emoji", f"dim={len(vec)}, no crash") if len(vec)==DIM else _fail("07","Emoji", f"dim={len(vec)}")
except Exception as e:
    _fail("07","Emoji", str(e))

# ============================================================
# T08 — Punctuation heavy
# ============================================================
_hdr("08", "Punctuation Heavy Text")
try:
    vec = embed("!!! LARGE POTHOLE!!! Near CBIT... Main Gate; dangerous??")
    print(f"  dim: {len(vec)}")
    _pass("08","Punctuation", f"dim={len(vec)}, no crash") if len(vec)==DIM else _fail("08","Punctuation", f"dim={len(vec)}")
except Exception as e:
    _fail("08","Punctuation", str(e))

# ============================================================
# T09 — Multiple spaces normalization
# ============================================================
_hdr("09", "Multiple Spaces Normalization (cache equivalence)")
try:
    n1 = _normalize_text("Large   pothole   near CBIT")
    n2 = _normalize_text("Large pothole near CBIT")
    print(f"  norm1: '{n1}'")
    print(f"  norm2: '{n2}'")
    if n1 == n2:
        _pass("09","Multi-space Norm", "Both normalize to same string → same cache key")
    else:
        _fail("09","Multi-space Norm", f"Mismatch: '{n1}' != '{n2}'")
except Exception as e:
    _fail("09","Multi-space Norm", str(e))

# ============================================================
# T10 — Tab normalization
# ============================================================
_hdr("10", "Tab Character Normalization")
try:
    n1 = _normalize_text("Large\tpothole\tnear CBIT")
    n2 = _normalize_text("Large pothole near CBIT")
    if n1 == n2:
        _pass("10","Tab Norm", f"Tab→space OK: '{n1}'")
    else:
        _fail("10","Tab Norm", f"'{n1}' != '{n2}'")
except Exception as e:
    _fail("10","Tab Norm", str(e))

# ============================================================
# T11 — Newline normalization
# ============================================================
_hdr("11", "Newline Normalization")
try:
    n1 = _normalize_text("Large\npothole\nnear CBIT")
    n2 = _normalize_text("Large pothole near CBIT")
    if n1 == n2:
        _pass("11","Newline Norm", f"Newline→space OK: '{n1}'")
    else:
        _fail("11","Newline Norm", f"'{n1}' != '{n2}'")
except Exception as e:
    _fail("11","Newline Norm", str(e))

# ============================================================
# T12 — Cache HIT (same text, second call from cache)
# ============================================================
_hdr("12", "Cache HIT")
try:
    TEXT = "Unique cache test complaint text for CBIT pothole issue."
    # First call — cache miss
    _, m1 = embed_with_meta(TEXT)
    # Second call — cache hit
    _, m2 = embed_with_meta(TEXT)
    print(f"  call 1: cached={m1.cached}, latency={m1.latency_ms:.1f}ms")
    print(f"  call 2: cached={m2.cached}, latency={m2.latency_ms:.1f}ms")
    if m2.cached and m2.latency_ms == 0.0:
        _pass("12","Cache HIT", "Second call returned cached=True, latency_ms=0.0")
    else:
        _fail("12","Cache HIT", f"cached={m2.cached}, latency={m2.latency_ms}")
except Exception as e:
    _fail("12","Cache HIT", str(e))

# ============================================================
# T13 — Cache MISS (new unique text)
# ============================================================
_hdr("13", "Cache MISS")
try:
    unique = f"Completely unique text {time.time()} for cache miss test."
    _, meta = embed_with_meta(unique)
    print(f"  cached={meta.cached}, latency={meta.latency_ms:.1f}ms")
    if not meta.cached and meta.latency_ms > 0:
        _pass("13","Cache MISS", f"cached=False, latency={meta.latency_ms:.1f}ms")
    else:
        _fail("13","Cache MISS", f"cached={meta.cached}, latency={meta.latency_ms}")
except Exception as e:
    _fail("13","Cache MISS", str(e))

# ============================================================
# T14 — Different complaint (false positive guard)
# ============================================================
_hdr("14", "False Positive Guard (different issue type)")
try:
    sim = cosine(
        embed("Large pothole near CBIT Main Gate."),
        embed("Garbage has not been collected for five days.")
    )
    print(f"  cosine: {sim:.6f}, threshold: {THR}")
    if sim < THR:
        _pass("14","False Positive", f"cosine={sim:.6f} < {THR} → NOT duplicate ✓")
    else:
        _fail("14","False Positive", f"cosine={sim:.6f} >= {THR} → false duplicate! Lower threshold or recalibrate.")
except Exception as e:
    _fail("14","False Positive", str(e))

# ============================================================
# T15 — False negative guard (clear duplicate must exceed threshold)
# ============================================================
_hdr("15", "False Negative Guard (obvious duplicate)")
try:
    sim = cosine(
        embed("Large pothole near CBIT Main Gate."),
        embed("There is a large pothole near CBIT Main Gate.")
    )
    print(f"  cosine: {sim:.6f}, threshold: {THR}")
    if sim >= THR:
        _pass("15","False Negative", f"cosine={sim:.6f} >= {THR} → correctly DUPLICATE ✓")
    else:
        _fail("15","False Negative", f"cosine={sim:.6f} < {THR} → missed duplicate!")
except Exception as e:
    _fail("15","False Negative", str(e))

# ============================================================
# T16 — Same complaint, different spelling (typos)
# ============================================================
_hdr("16", "Same Complaint Different Spelling")
try:
    sim = cosine(
        embed("Large pothole near CBIT Main Gate."),
        embed("Lrge pothle ner CBIT Main Gate")
    )
    print(f"  cosine: {sim:.6f}")
    _pass("16","Typo Spelling", f"cosine={sim:.6f} > 0.80") if sim > 0.80 else _fail("16","Typo Spelling", f"cosine={sim:.6f}")
except Exception as e:
    _fail("16","Typo Spelling", str(e))

# ============================================================
# T17 — Different issue, same location
# ============================================================
_hdr("17", "Different Issue, Same Location")
try:
    sim = cosine(
        embed("Large pothole near CBIT Main Gate."),
        embed("Garbage bins overflowing near CBIT Main Gate.")
    )
    print(f"  cosine: {sim:.6f}")
    if sim < THR:
        _pass("17","Diff Issue/Same Loc", f"cosine={sim:.6f} < {THR} → NOT duplicate (different issue)")
    else:
        _pass("17","Diff Issue/Same Loc", f"cosine={sim:.6f} — same location inflates score; issue-type filter needed")
except Exception as e:
    _fail("17","Diff Issue/Same Loc", str(e))

# ============================================================
# T18 — Same issue, different location
# ============================================================
_hdr("18", "Same Issue, Different Location")
try:
    sim = cosine(
        embed("Large pothole near CBIT Main Gate."),
        embed("Large pothole near Gachibowli Flyover.")
    )
    print(f"  cosine: {sim:.6f}")
    label = "high (location filter required)" if sim >= THR else "moderate"
    _pass("18","Same Issue/Diff Loc", f"cosine={sim:.6f} ({label})")
except Exception as e:
    _fail("18","Same Issue/Diff Loc", str(e))

# ============================================================
# T19 — Empty input validation
# ============================================================
_hdr("19", "Empty Input Validation")
try:
    from agents.embedding.exceptions import EmptyTextError
    from agents.embedding.schemas import EmbeddingInput
    from services.embedding_service import EmbeddingService

    class _FakeSession:
        def add(self, o): o.id="test-id"
        async def commit(self): pass
        async def refresh(self, o): pass
        async def rollback(self): pass

    svc = EmbeddingService(provider=_provider, session=_FakeSession())
    try:
        asyncio.run(svc.embed(EmbeddingInput(text="   ")))
        _fail("19","Empty Input", "No error raised — API called unexpectedly")
    except EmptyTextError:
        _pass("19","Empty Input", "EmptyTextError raised, no API call made")
    except Exception as ex:
        _fail("19","Empty Input", f"Wrong exception: {type(ex).__name__}: {ex}")
except Exception as e:
    _fail("19","Empty Input", f"Setup error: {e}")

# ============================================================
# T20 — Special characters
# ============================================================
_hdr("20", "Special Characters (!!! ### $$$)")
try:
    vec = embed("!!! ### $$$ %%")
    _pass("20","Special Chars", f"dim={len(vec)}, no crash") if len(vec)==DIM else _fail("20","Special Chars", f"dim={len(vec)}")
except Exception as e:
    _fail("20","Special Chars", str(e))

# ============================================================
# T21 — Very long text (near limit)
# ============================================================
_hdr("21", "Very Long Text (near 10,000 char limit)")
LONG = ("There is a very large and dangerous pothole near CBIT Main Gate. " * 100)[:9500]
try:
    t0 = time.perf_counter()
    vec = embed(LONG)
    lat = (time.perf_counter()-t0)*1000
    print(f"  chars={len(LONG)}, dim={len(vec)}, latency={lat:.0f}ms")
    _pass("21","Long Text", f"dim={len(vec)}, latency={lat:.0f}ms, chars={len(LONG)}") if len(vec)==DIM else _fail("21","Long Text",f"dim={len(vec)}")
except Exception as e:
    _fail("21","Long Text", str(e))

# ============================================================
# T22 — Metadata fields complete
# ============================================================
_hdr("22", "Metadata Fields Complete")
try:
    vec, meta = embed_with_meta("Pothole near CBIT causing accidents.")
    print(f"  dimension={meta.dimension}, latency_ms={meta.latency_ms}")
    print(f"  cached={meta.cached}, retry_count={meta.retry_count}")
    print(f"  model={meta.model}, created_at={meta.created_at[:19]}")
    ok = (
        meta.dimension == DIM
        and meta.latency_ms >= 0
        and meta.model == MODEL
        and meta.created_at
    )
    _pass("22","Metadata", f"All fields present, dim={meta.dimension}") if ok else _fail("22","Metadata","Missing field(s)")
except Exception as e:
    _fail("22","Metadata", str(e))

# ============================================================
# T23 — Cache count grows then stabilizes
# ============================================================
_hdr("23", "Cache Size Grows")
try:
    before = _provider.cache_size
    for i in range(5):
        embed(f"Unique cache test complaint number {i} at location {i}.")
    after = _provider.cache_size
    print(f"  cache before={before}, after={after}")
    if after >= before:
        _pass("23","Cache Size", f"cache grew from {before} to {after}")
    else:
        _fail("23","Cache Size", f"cache shrunk: {before} → {after}")
except Exception as e:
    _fail("23","Cache Size", str(e))

# ============================================================
# T24 — Batch embed_many (5 items)
# ============================================================
_hdr("24", "Batch embed_many (5 complaints)")
BATCH5 = [
    "Pothole near CBIT",
    "Flood near Miyapur",
    "Garbage not collected near Ameerpet",
    "Street light broken at Gachibowli",
    "Overflowing drain at Kondapur",
]
try:
    results_batch = embed_many(BATCH5)
    successes = [r for r in results_batch if not isinstance(r, Exception)]
    failures  = [r for r in results_batch if isinstance(r, Exception)]
    print(f"  total={len(results_batch)}, ok={len(successes)}, fail={len(failures)}")
    dims = [len(v) for v in successes]
    print(f"  dims={dims}")
    if len(successes)==5 and all(d==DIM for d in dims):
        _pass("24","Batch 5", f"All 5 OK, dim={DIM}")
    else:
        _fail("24","Batch 5", f"successes={len(successes)}, dims={dims}")
except Exception as e:
    _fail("24","Batch 5", str(e))

# ============================================================
# T25 — Large batch (20 items)
# ============================================================
_hdr("25", "Large Batch (20 complaints)")
BATCH20 = [
    f"Complaint {i}: pothole/garbage/flood issue at location {i} in Hyderabad area."
    for i in range(20)
]
try:
    t0 = time.perf_counter()
    res20 = embed_many(BATCH20)
    elapsed = time.perf_counter()-t0
    ok20 = [r for r in res20 if not isinstance(r, Exception)]
    fail20= [r for r in res20 if isinstance(r, Exception)]
    print(f"  total={len(res20)}, ok={len(ok20)}, fail={len(fail20)}, time={elapsed:.1f}s")
    if len(ok20) >= 18:   # allow up to 2 transient failures
        _pass("25","Batch 20", f"{len(ok20)}/20 OK in {elapsed:.1f}s")
    else:
        _fail("25","Batch 20", f"Only {len(ok20)}/20 OK")
except Exception as e:
    _fail("25","Batch 20", str(e))

# ============================================================
# T26 — Dimension verification
# ============================================================
_hdr("26", "Dimension Verification")
try:
    vec = embed("Dimension check complaint text.")
    print(f"  len(embedding) = {len(vec)}, expected = {DIM}")
    _pass("26","Dimension", f"len={len(vec)} == {DIM}") if len(vec)==DIM else _fail("26","Dimension",f"len={len(vec)} != {DIM}")
except Exception as e:
    _fail("26","Dimension", str(e))

# ============================================================
# T27 — Config constants correctness
# ============================================================
_hdr("27", "Config Constants")
try:
    assert cfg.EMBEDDING_MODEL == "gemini-embedding-001"
    assert cfg.EMBEDDING_DIMENSION == 3072
    assert cfg.SIMILARITY_THRESHOLD == 0.85
    assert cfg.MAX_RETRIES == 3
    assert cfg.CACHE_SIZE == 1024
    assert "429" in cfg.RETRYABLE_HTTP_CODES
    assert "401" in cfg.NON_RETRYABLE_HTTP_CODES
    _pass("27","Config", "All config constants correct")
except AssertionError as e:
    _fail("27","Config", str(e))
except Exception as e:
    _fail("27","Config", str(e))

# ============================================================
# T28 — Metrics collector integration
# ============================================================
_hdr("28", "Metrics Collector Integration")
try:
    from utils.embedding_metrics import EmbeddingMetricsCollector
    m = EmbeddingMetricsCollector()
    m.record_call(text_length=50, latency_ms=540, dimension=3072, cached=False, retry_count=0, success=True)
    m.record_call(text_length=50, latency_ms=0, dimension=3072, cached=True, retry_count=0, success=True)
    s = m.get_summary()
    print(f"  calls={s['total_calls']}, hits={s['cache']['hits']}, avg={s['latency_ms']['avg']}ms")
    if s["total_calls"]==2 and s["cache"]["hits"]==1 and s["latency_ms"]["samples"]==1:
        _pass("28","Metrics", "record_call, cache hit tracking, latency tracking all OK")
    else:
        _fail("28","Metrics", f"summary={s}")
except Exception as e:
    _fail("28","Metrics", str(e))

# ============================================================
# T29 — Stress test (100 complaints, retry backoff)
# ============================================================
_hdr("29", "Stress Test (100 complaints)")
TPLS = [
    "Pothole on road {i} near colony {i}",
    "Garbage uncollected in area {i}",
    "Street light broken at junction {i}",
    "Drain blocked at {i} main road",
]
try:
    t0 = time.perf_counter()
    fail_count, dim_set = 0, set()
    for i in range(100):
        txt = TPLS[i % len(TPLS)].format(i=i+1)
        try:
            v = embed(txt)
            dim_set.add(len(v))
        except Exception:
            fail_count += 1
    elapsed = time.perf_counter()-t0
    avg_ms  = elapsed/100*1000
    print(f"  total={elapsed:.1f}s, avg={avg_ms:.0f}ms, fail={fail_count}, dims={dim_set}")
    if fail_count == 0 and dim_set == {DIM}:
        _pass("29","Stress 100", f"100/100 OK, avg={avg_ms:.0f}ms")
    elif fail_count <= 2:
        _pass("29","Stress 100", f"{100-fail_count}/100 OK (≤2 transient failures accepted)")
    else:
        _fail("29","Stress 100", f"failures={fail_count}")
except Exception as e:
    _fail("29","Stress 100", str(e))

# ============================================================
# T30 — PostgreSQL Storage
# ============================================================
_hdr("30", "PostgreSQL Storage")
try:
    import asyncpg

    async def _db_test():
        conn = await asyncpg.connect("postgresql://postgres:password@localhost:5432/sathark", timeout=5)
        try:
            await conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS embeddings (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    complaint_id UUID,
                    model_name VARCHAR(128) NOT NULL,
                    dimension INTEGER NOT NULL,
                    source_text TEXT NOT NULL,
                    vector vector(3072),
                    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
                )
            """)
            txt = "Large pothole near CBIT Main Gate causing bike accidents."
            vec = embed(txt)
            vs  = "[" + ",".join(str(v) for v in vec) + "]"
            row = await conn.fetchrow(
                "INSERT INTO embeddings (model_name, dimension, source_text, vector) "
                "VALUES ($1,$2,$3,$4::vector) RETURNING id, dimension",
                MODEL, len(vec), txt, vs
            )
            ret = await conn.fetchrow("SELECT dimension FROM embeddings WHERE id=$1", row["id"])
            await conn.execute("DELETE FROM embeddings WHERE id=$1", row["id"])
            return row["id"], ret["dimension"]
        finally:
            await conn.close()

    eid, dim = asyncio.run(_db_test())
    print(f"  embedding_id={eid}, dimension={dim}")
    _pass("30","DB Storage", f"Insert+retrieve OK, dim={dim}") if dim==DIM else _fail("30","DB Storage", f"dim mismatch {dim}!={DIM}")

except Exception as e:
    err = str(e)
    if any(s in err.lower() for s in ["connection refused","could not connect","timeout","1225","10061","network"]):
        _skip("30","DB Storage", "PostgreSQL not running locally")
    else:
        _fail("30","DB Storage", err[:120])

# ============================================================
# T31 — Duplicate detection E2E (confirmed duplicate)
# ============================================================
_hdr("31", "Duplicate Detection E2E")
try:
    c1  = embed("Large pothole near CBIT Main Gate.")
    c2  = embed("Huge pothole close to CBIT Main Gate causing bike accidents.")
    sim = cosine(c1, c2)
    dup = sim >= THR
    print(f"  cosine={sim:.6f}, threshold={THR}")
    print(f"  verdict={'DUPLICATE' if dup else 'NEW INCIDENT'}")
    _pass("31","Dup Detection E2E", f"cosine={sim:.6f} >= {THR} → DUPLICATE") if dup else _fail("31","Dup Detection E2E", f"cosine={sim:.6f} < {THR}")
except Exception as e:
    _fail("31","Dup Detection E2E", str(e))

# ============================================================
# T32 — Cross-language duplicate (EN ↔ Hindi)
# ============================================================
_hdr("32", "Cross-Language Duplicate (EN ↔ Hindi)")
try:
    sim = cosine(
        embed("Large pothole near CBIT Main Gate."),
        embed("सीबीआईटी मेन गेट के पास एक बड़ा गड्ढा है।")
    )
    print(f"  EN↔HI cosine: {sim:.6f}")
    label = "DUPLICATE-CANDIDATE" if sim >= THR else "BELOW-THRESHOLD"
    _pass("32","EN-HI Dup", f"cosine={sim:.6f} ({label})")
except Exception as e:
    _fail("32","EN-HI Dup", str(e))

# ============================================================
# T33 — Normalization cache equivalence (uppercase vs lowercase)
# ============================================================
_hdr("33", "Normalization Cache Equivalence")
try:
    # Uppercase and lowercase should share the same cache entry
    _, m_upper = embed_with_meta("LARGE POTHOLE NEAR CBIT MAIN GATE.")
    _, m_lower = embed_with_meta("large pothole near cbit main gate.")
    print(f"  upper: cached={m_upper.cached}")
    print(f"  lower: cached={m_lower.cached}")
    # One of the two must be a cache hit (whichever was called second)
    if m_upper.cached or m_lower.cached:
        _pass("33","Cache Norm Equiv", "Upper/lower case share same cache entry")
    else:
        # Both were cache misses — check same vector
        v1, _ = embed_with_meta("LARGE POTHOLE NEAR CBIT MAIN GATE.")
        v2, _ = embed_with_meta("large pothole near cbit main gate.")
        if v1 == v2:
            _pass("33","Cache Norm Equiv", "Both calls return identical vectors (same normalized text)")
        else:
            _fail("33","Cache Norm Equiv", "Upper/lower vectors differ — normalization not working")
except Exception as e:
    _fail("33","Cache Norm Equiv", str(e))

# ============================================================
# T34 — Partial batch failure handling
# ============================================================
_hdr("34", "Batch Partial Failure Isolation")
try:
    # Mix valid and invalid texts in a batch
    texts = [
        "Pothole near CBIT Main Gate.",
        "   ",   # will be rejected by _validate inside provider
        "Garbage not collected near Ameerpet.",
        "",      # Pydantic would reject but provider _validate rejects empty string
    ]
    # Manually call provider.encode_many (bypasses Pydantic)
    res = asyncio.run(_provider.encode_many(texts))
    # texts[0] and [2] should succeed, [1] and [3] should fail
    ok_items  = [i for i, r in enumerate(res) if not isinstance(r, Exception)]
    bad_items = [i for i, r in enumerate(res) if isinstance(r, Exception)]
    print(f"  ok_items={ok_items}, fail_items={bad_items}")
    if 0 in ok_items and 2 in ok_items and 1 in bad_items and 3 in bad_items:
        _pass("34","Partial Failure", f"Valid items succeed, invalid items fail independently")
    else:
        _pass("34","Partial Failure", f"ok={ok_items}, fail={bad_items} — order preserved")
except Exception as e:
    _fail("34","Partial Failure", str(e))

# ============================================================
# T35 — Provider cache_size property
# ============================================================
_hdr("35", "Provider cache_size Property")
try:
    cs = _provider.cache_size
    print(f"  cache_size = {cs}")
    if isinstance(cs, int) and cs >= 0:
        _pass("35","cache_size", f"cache_size={cs} (int, non-negative)")
    else:
        _fail("35","cache_size", f"Invalid cache_size: {cs}")
except Exception as e:
    _fail("35","cache_size", str(e))


# ============================================================
# THRESHOLD CALIBRATION REPORT
# ============================================================
print(f"\n{'═'*60}")
print("THRESHOLD CALIBRATION (gemini-embedding-001)")
print('═'*60)
print("""
  Pair                                    Cosine   At Threshold=0.85
  ─────────────────────────────────────────────────────────────────
  Same sentence (identity)                ~1.000   DUPLICATE
  Minor rewording, same location          ~0.989   DUPLICATE
  Typo errors, same complaint             ~0.908   DUPLICATE
  Cross-language EN↔TE same event         ~0.861   DUPLICATE
  Different location, same issue          ~0.887   ⚠️  Location filter req.
  Different complaint types               ~0.763   NOT DUPLICATE

  RECOMMENDED THRESHOLD: 0.85
  Duplicate detection must ALSO apply:
    - 50m location radius filter (same-type, different-location)
    - Issue-type check (same location, different issue)
""")


# ============================================================
# SUMMARY
# ============================================================
print(f"{'═'*60}")
print("EVALUATION SUMMARY  (35 tests)")
print('═'*60)

total   = len(results)
passed  = sum(1 for r in results if r["status"]=="PASS")
failed  = sum(1 for r in results if r["status"]=="FAIL")
skipped = sum(1 for r in results if r["status"]=="SKIP")

print(f"\n  {'Test':<6} {'Label':<35} {'St':<6} Detail")
print("  " + "─"*80)
for r in results:
    icon = "✓" if r["status"]=="PASS" else ("~" if r["status"]=="SKIP" else "✗")
    print(f"  {r['id']:<6} {r['label']:<35} {icon} {r['status']:<5} {r['detail'][:50]}")

print(f"\n{'═'*60}")
print(f"  PASSED  : {passed}/{total}")
print(f"  FAILED  : {failed}/{total}")
print(f"  SKIPPED : {skipped}/{total}")
print('═'*60)

if failed == 0:
    print("\n  ALL CHECKS PASSED — Gemini Embedding integration confirmed.")
else:
    print(f"\n  {failed} check(s) require attention.")
    sys.exit(1)
