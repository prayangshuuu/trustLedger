"""Shared test setup: offline LLM mode and an isolated document store."""

import os
import tempfile

import pytest
from app.config import Settings

os.environ.setdefault("LLM_MODE", "mock")
# A developer's .env (live AI, real database) must never reach the tests
Settings.model_config["env_file"] = None
# Legacy unauthenticated integration fixtures exercise the isolated demo API.
os.environ.setdefault("DEMO_MODE", "true")
os.environ["DOCUMENT_STORAGE_DIR"] = tempfile.mkdtemp(prefix="tl-docs-")
os.environ.pop("R2_ENDPOINT", None)


def pytest_collection_modifyitems(config, items):
    if not os.getenv("DEEPSEEK_API_KEY"):
        skip_live = pytest.mark.skip(reason="requires DEEPSEEK_API_KEY environment variable")
        for item in items:
            if "live" in item.keywords:
                item.add_marker(skip_live)
