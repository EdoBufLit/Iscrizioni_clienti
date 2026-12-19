from app.booking_response_contracts import BookingDay, BookingDetail, BookingPage, BookingWeek
from app.main import app
from app.response_contracts import AgendaSummary, ApiError, CommunicationSettings, CommunicationUsage, DashboardMetrics, MembersPage
from pydantic import TypeAdapter
from scripts.check_read_contracts import TARGET, render


def test_read_contract_typescript_snapshot():
    assert TARGET.read_text(encoding="utf-8") == render(), "Run python -m scripts.check_read_contracts"


def test_read_contracts_are_exposed_in_openapi():
    paths = app.openapi()["paths"]
    for path, model, errors in [
        ("bookings", BookingPage, [401, 403, 422]), ("bookings/{booking_id}", BookingDetail, [401, 403, 404, 422]),
        ("bookings/agenda/day", BookingDay, [401, 403, 422]), ("bookings/agenda/week", BookingWeek, [401, 403, 422]),
        ("communications/settings", CommunicationSettings, [401]),
        ("metrics", DashboardMetrics, [401]), ("members", MembersPage, [401, 422]),
        ("bookings/agenda/summary", AgendaSummary, [401, 403, 422]), ("communications/usage", CommunicationUsage, [401, 403]),
    ]:
        responses = paths[f"/api/org-admin/{path}"]["get"]["responses"]
        for code, contract in [("200", model), *((str(status), ApiError) for status in errors)]:
            schema = responses[code]["content"]["application/json"]["schema"]
            assert schema["$ref"] == f"#/components/schemas/{contract.__name__}"


def test_common_read_errors(client):
    client.cookies.clear()
    response = client.get("/api/org-admin/metrics")
    assert response.status_code == 401
    assert TypeAdapter(ApiError).validate_python(response.json(), strict=True) == response.json()
    response = client.get("/api/org-admin/bookings/agenda/summary", params={"date_from": "invalid"})
    assert response.status_code == 422
    error = TypeAdapter(ApiError).validate_python(response.json(), strict=True)
    assert error["detail"][0]["loc"][0] == "query"
    assert error["message"] and error["request_id"]
