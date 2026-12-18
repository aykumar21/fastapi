from fastapi import FastAPI
from fastapi.testclient import TestClient

sub_app = FastAPI()
app = FastAPI()
app.mount("/{tenant}", sub_app)

client = TestClient(app)


def test_swagger_ui_root_path_is_escaped():
    response = client.get("/%27%2Balert(document.domain)%2B%27/docs")
    assert response.status_code == 200, response.text
    assert "'+alert(document.domain)+'" not in response.text
    assert (
        "url: '/\\u0027+alert(document.domain)+\\u0027/openapi.json'" in response.text
    )


def test_redoc_root_path_is_escaped():
    response = client.get("/x%22%20onload=%22alert(1)/redoc")
    assert response.status_code == 200, response.text
    assert '" onload="' not in response.text
    assert (
        '<redoc spec-url="/x&quot; onload=&quot;alert(1)/openapi.json"></redoc>'
        in response.text
    )


def test_normal_root_path_is_unchanged():
    response = client.get("/acme/docs")
    assert response.status_code == 200, response.text
    assert "url: '/acme/openapi.json'," in response.text
    response = client.get("/acme/redoc")
    assert response.status_code == 200, response.text
    assert '<redoc spec-url="/acme/openapi.json"></redoc>' in response.text
