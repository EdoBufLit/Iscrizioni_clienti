from pathlib import Path


WORKFLOW = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "deploy-hetzner.yml"


def _workflow_text() -> str:
    return WORKFLOW.read_text(encoding="utf-8")


def test_deploy_requires_frontend_backend_and_typecheck_jobs():
    text = _workflow_text()
    for job in ("test-frontend:", "test-backend:", "test-postgres:"):
        assert f"  {job}" in text
    assert "needs: [test-frontend, test-backend, test-postgres]" in text
    assert "  deploy:\n    needs: build-images" in text
    assert "npm run typecheck" in text
    assert "npm run test:run" in text
    assert "python -m pytest -q" in text
    assert "npm run build" in text
    assert "--noconftest" in text
    assert "--junitxml=postgres-results.xml" in text
    assert "Unexpected PostgreSQL result" in text
    assert "DATABASE_URL: postgresql+psycopg2://assonam:assonam_ci_test_password@127.0.0.1:5432/stock_tests" in text
    assert "POSTGRES_DB: stock_tests" in text
    for suite in (
        "test_card_reservations_postgres.py",
        "test_automatic_card_lots_postgres.py",
        "test_checkout_postgres_resilience.py",
        "test_member_accounts_postgres.py",
        "test_member_auth_postgres.py",
        "test_member_operations_postgres.py",
        "test_temporary_memberships_postgres.py",
        "test_db_timeouts.py",
    ):
        assert suite in text
