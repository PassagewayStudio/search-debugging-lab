"""Fast smoke tests. They need a running Qdrant but no embedding model and no dataset."""
import uuid

import httpx
import pytest
from qdrant_client import models

from lab.common import URL, client, recreate


def _up():
    try:
        return httpx.get(URL, timeout=3).status_code == 200
    except Exception:  # noqa: BLE001
        return False


pytestmark = pytest.mark.skipif(not _up(), reason="no Qdrant at QDRANT_URL")
NAME = "lab_test_smoke"


@pytest.fixture()
def c():
    c = client()
    recreate(c, NAME, vectors_config=models.VectorParams(size=4, distance=models.Distance.COSINE))
    yield c
    c.delete_collection(NAME)


def test_dimension_mismatch_is_rejected(c):
    with pytest.raises(Exception):
        c.upsert(NAME, points=[models.PointStruct(id=1, vector=[0.1] * 8)])
    assert c.count(NAME).count == 0


def test_same_id_overwrites_new_id_duplicates(c):
    v = [0.1, 0.2, 0.3, 0.4]
    c.upsert(NAME, points=[models.PointStruct(id=1, vector=v, payload={"v": 1})], wait=True)
    c.upsert(NAME, points=[models.PointStruct(id=1, vector=v, payload={"v": 2})], wait=True)
    assert c.count(NAME, exact=True).count == 1
    assert c.retrieve(NAME, ids=[1])[0].payload["v"] == 2
    c.upsert(NAME, points=[models.PointStruct(id=str(uuid.uuid4()), vector=v)], wait=True)
    assert c.count(NAME, exact=True).count == 2


def test_missing_collection_raises(c):
    with pytest.raises(Exception):
        c.query_points("definitely_not_a_collection", query=[0.1] * 4, limit=1)


def test_payload_index_is_listed(c):
    c.create_payload_index(NAME, "tenant_id", models.PayloadSchemaType.INTEGER, wait=True)
    assert "tenant_id" in c.get_collection(NAME).payload_schema
