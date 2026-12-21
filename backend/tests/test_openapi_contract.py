"""Contract checks against the FastAPI-generated OpenAPI document.
FastAPI builds the spec from routes + Pydantic models, so these tests pin
the generated contract (paths, response schemas) the frontend SDK uses."""

from app.main import create_app


def test_generated_spec_declares_health():
    schema = create_app().openapi()
    assert schema["openapi"].startswith("3.")
    assert "/health" in schema["paths"]
    operation = schema["paths"]["/health"]["get"]
    assert operation["operationId"] == "getHealth"
    assert "200" in operation["responses"]


def test_health_response_schema_fields():
    schema = create_app().openapi()
    ref = schema["paths"]["/health"]["get"]["responses"]["200"]["content"]["application/json"][
        "schema"
    ]["$ref"]
    model_name = ref.split("/")[-1]
    properties = schema["components"]["schemas"][model_name]["properties"]
    assert set(properties) == {"status", "service"}
