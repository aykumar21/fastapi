import json

import pytest
from fastapi import APIRouter, FastAPI
from fastapi.exceptions import ResponseValidationError
from fastapi.responses import EventSourceResponse
from fastapi.sse import ServerSentEvent
from fastapi.testclient import TestClient
from pydantic import BaseModel


class UserOut(BaseModel):
    name: str
    nickname: str | None = None


async def leaky_users():
    yield {"name": "alice", "password": "S3CRET"}
    yield {"name": "bob", "nickname": "b", "password": "hunter2"}


app = FastAPI()


@app.get("/jsonl", response_model=UserOut)
async def stream_jsonl():
    async for user in leaky_users():
        yield user


@app.get("/jsonl-sync", response_model=UserOut)
def stream_jsonl_sync():
    yield {"name": "alice", "password": "S3CRET"}


@app.get(
    "/jsonl-exclude-none", response_model=UserOut, response_model_exclude_none=True
)
async def stream_jsonl_exclude_none():
    async for user in leaky_users():
        yield user


@app.get("/jsonl-invalid", response_model=UserOut)
async def stream_jsonl_invalid():
    yield {"nickname": "no-name"}


@app.get("/sse", response_model=UserOut, response_class=EventSourceResponse)
async def stream_sse():
    async for user in leaky_users():
        yield user


@app.get(
    "/sse-raw-events",
    response_model=ServerSentEvent,
    response_class=EventSourceResponse,
)
async def stream_sse_raw_events():
    yield ServerSentEvent(data="hello", event="greeting")


router = APIRouter()


@router.get("/jsonl", response_model=UserOut)
async def router_stream_jsonl():
    async for user in leaky_users():
        yield user


app.include_router(router, prefix="/api")

client = TestClient(app)


def _jsonl(response) -> list:
    return [json.loads(line) for line in response.text.strip().splitlines()]


def test_jsonl_explicit_response_model_filters_fields():
    response = client.get("/jsonl")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/jsonl"
    assert _jsonl(response) == [
        {"name": "alice", "nickname": None},
        {"name": "bob", "nickname": "b"},
    ]


def test_jsonl_sync_explicit_response_model_filters_fields():
    response = client.get("/jsonl-sync")
    assert response.status_code == 200
    assert _jsonl(response) == [{"name": "alice", "nickname": None}]


def test_jsonl_explicit_response_model_options():
    response = client.get("/jsonl-exclude-none")
    assert response.status_code == 200
    assert _jsonl(response) == [{"name": "alice"}, {"name": "bob", "nickname": "b"}]


def test_jsonl_explicit_response_model_included_router():
    response = client.get("/api/jsonl")
    assert response.status_code == 200
    assert _jsonl(response) == [
        {"name": "alice", "nickname": None},
        {"name": "bob", "nickname": "b"},
    ]


def test_jsonl_explicit_response_model_validates_items():
    with pytest.raises(ResponseValidationError):
        client.get("/jsonl-invalid")


def test_sse_explicit_response_model_filters_fields():
    response = client.get("/sse")
    assert response.status_code == 200
    assert response.headers["content-type"] == "text/event-stream; charset=utf-8"
    assert "S3CRET" not in response.text
    assert "hunter2" not in response.text
    data_lines = [
        json.loads(line[len("data: ") :])
        for line in response.text.splitlines()
        if line.startswith("data: ")
    ]
    assert data_lines == [
        {"name": "alice", "nickname": None},
        {"name": "bob", "nickname": "b"},
    ]


def test_sse_server_sent_event_response_model():
    response = client.get("/sse-raw-events")
    assert response.status_code == 200
    assert "event: greeting" in response.text
    assert 'data: "hello"' in response.text


def test_openapi_item_schema():
    schema = client.get("/openapi.json").json()
    jsonl_content = schema["paths"]["/jsonl"]["get"]["responses"]["200"]["content"]
    assert jsonl_content["application/jsonl"]["itemSchema"] == {
        "$ref": "#/components/schemas/UserOut"
    }
    sse_content = schema["paths"]["/sse"]["get"]["responses"]["200"]["content"]
    assert sse_content["text/event-stream"]["itemSchema"]["properties"]["data"] == {
        "contentMediaType": "application/json",
        "contentSchema": {"$ref": "#/components/schemas/UserOut"},
        "type": "string",
    }
