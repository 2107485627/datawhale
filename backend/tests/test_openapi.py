def test_success_models(guest):
    paths = guest.get("/openapi.json").json()["paths"]
    cases = [
        ("get", "/api/activities", "200", "ActivityInfo"),
        ("get", "/api/activities/{activity_id}", "200", "ActivityInfo"),
        ("get", "/api/activities/{activity_id}/workbench", "200", "WorkbenchInfo"),
        ("post", "/api/activities/{activity_id}/applications", "201", "SignupResult"),
        ("get", "/api/me/applications", "200", "MySignup"),
        ("post", "/api/applications/{signup_id}/withdraw", "200", "WithdrawResult"),
        ("get", "/api/admin/stats", "200", "ActivityStats"),
        ("get", "/api/admin/applications", "200", "SignupPage"),
        ("post", "/api/admin/applications/{signup_id}/approve", "200", "ReviewResult"),
        ("post", "/api/admin/applications/{signup_id}/reject", "200", "ReviewResult"),
    ]
    for method, path, status, model in cases:
        response = paths[path][method]["responses"][status]
        schema = response["content"]["application/json"]["schema"]
        if path in ("/api/activities", "/api/me/applications", "/api/admin/stats"):
            assert schema["type"] == "array"
            schema = schema["items"]
        assert schema["$ref"] == "#/components/schemas/" + model


def test_response_fields_and_errors(guest):
    docs = guest.get("/openapi.json").json()
    models = docs["components"]["schemas"]
    activity = guest.get("/api/activities").json()[0]
    assert set(activity) == set(models["ActivityInfo"]["properties"])
    assert set(activity["roles"][0]) == set(models["RoleInfo"]["properties"])
    assert "remaining" in models["AdminSignup"]["properties"]
    assert "canWorkbench" in models["MySignup"]["properties"]
    trend = models["ActivityStats"]["properties"]["dailyTrend"]
    assert trend["items"]["$ref"] == "#/components/schemas/DailyPoint"
    assert trend["minItems"] == trend["maxItems"] == 7
    assert set(models["DailyPoint"]["required"]) == {"date", "count"}

    responses = docs["paths"]["/api/activities/{activity_id}/applications"]["post"]["responses"]
    for status in ("401", "403", "404", "409", "422", "503"):
        schema = responses[status]["content"]["application/json"]["schema"]
        assert schema["$ref"] == "#/components/schemas/ErrorResponse"
    assert set(models["ErrorResponse"]["required"]) == {"code", "message"}
    assert "latestVersion" in models["SyncConflict"]["properties"]
    assert "latestVersion" not in models["SyncConflict"]["required"]


def test_empty_and_csv_responses(guest):
    paths = guest.get("/openapi.json").json()["paths"]
    for path in ("/api/auth/logout", "/api/notifications/read"):
        assert "content" not in paths[path]["post"]["responses"]["204"]
    activities = paths["/api/activities"]["get"]["responses"]
    assert "content" not in activities["304"]
    assert "ETag" in activities["200"]["headers"] and "ETag" in activities["304"]["headers"]
    export = paths["/api/admin/applications/export"]["get"]["responses"]["200"]
    assert set(export["content"]) == {"text/csv"}
