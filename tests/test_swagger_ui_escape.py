from fastapi.openapi.docs import get_swagger_ui_html


def test_init_oauth_html_chars_are_escaped():
    xss_payload = "Evil</script><script>alert(1)</script>"
    html = get_swagger_ui_html(
        openapi_url="/openapi.json",
        title="Test",
        init_oauth={"appName": xss_payload},
    )
    body = bytes(html.body).decode()

    assert "</script><script>" not in body
    assert "\\u003c/script\\u003e\\u003cscript\\u003e" in body


def test_swagger_ui_parameters_html_chars_are_escaped():
    html = get_swagger_ui_html(
        openapi_url="/openapi.json",
        title="Test",
        swagger_ui_parameters={"customKey": "<img src=x onerror=alert(1)>"},
    )
    body = bytes(html.body).decode()
    assert "<img src=x onerror=alert(1)>" not in body
    assert "\\u003cimg" in body


def test_normal_init_oauth_still_works():
    html = get_swagger_ui_html(
        openapi_url="/openapi.json",
        title="Test",
        init_oauth={"clientId": "my-client", "appName": "My App"},
    )
    body = bytes(html.body).decode()
    assert '"clientId": "my-client"' in body
    assert '"appName": "My App"' in body
    assert "ui.initOAuth" in body


def test_openapi_url_is_escaped_in_swagger_ui():
    html = get_swagger_ui_html(
        openapi_url="/x'+alert(1)+'</script>/openapi.json",
        title="Test",
        oauth2_redirect_url="/x'+alert(2)+'/docs/oauth2-redirect",
    )
    body = bytes(html.body).decode()
    assert "'+alert(1)+'" not in body
    assert "'+alert(2)+'" not in body
    assert "</script>/openapi.json" not in body
    assert "url: '/x\\u0027+alert(1)+\\u0027\\u003c/script\\u003e/openapi.json'" in body
    assert (
        "oauth2RedirectUrl: window.location.origin + "
        "'/x\\u0027+alert(2)+\\u0027/docs/oauth2-redirect'" in body
    )


def test_normal_openapi_url_is_unchanged_in_swagger_ui():
    html = get_swagger_ui_html(
        openapi_url="/api/openapi.json",
        title="Test",
        oauth2_redirect_url="/api/docs/oauth2-redirect",
    )
    body = bytes(html.body).decode()
    assert "url: '/api/openapi.json'," in body
    assert (
        "oauth2RedirectUrl: window.location.origin + '/api/docs/oauth2-redirect',"
        in body
    )
