#!/bin/bash
set -eo pipefail

export PYTHONDONTWRITEBYTECODE=1
export PYTHONUNBUFFERED=1
export CI=true

EXIT_CODE=0

# 1. checkpoint tests (ignore redis_cache test - needs Redis server, slow timeout skips)
cd /workspace/langgraph/libs/checkpoint
uv run pytest tests/ -v --tb=short -p no:cacheprovider --ignore=tests/test_redis_cache.py || EXIT_CODE=$?

# 2. checkpoint-sqlite tests
cd /workspace/langgraph/libs/checkpoint-sqlite
uv run pytest tests/ -v --tb=short -p no:cacheprovider || EXIT_CODE=$?

# 3. sdk-py tests
cd /workspace/langgraph/libs/sdk-py
uv run pytest tests/ -v --tb=short -p no:cacheprovider || EXIT_CODE=$?

# 4. cli unit tests (skip integration tests - need LangGraph server)
cd /workspace/langgraph/libs/cli
uv run pytest tests/unit_tests/ -v --tb=short -p no:cacheprovider || EXIT_CODE=$?

# 5. prebuilt tests (fast mode - memory checkpointer only, no Docker needed)
cd /workspace/langgraph/libs/prebuilt
LANGGRAPH_TEST_FAST=1 uv run pytest tests/ -v --tb=short -p no:cacheprovider || EXIT_CODE=$?

# 6. langgraph core tests (NO_DOCKER=true - memory/sqlite checkpointers only)
#    Skip test_remote_graph.py (requires dev server)
cd /workspace/langgraph/libs/langgraph
NO_DOCKER=true uv run pytest tests/ -v --tb=short -p no:cacheprovider --no-cov --ignore=tests/test_remote_graph.py || EXIT_CODE=$?

exit $EXIT_CODE

