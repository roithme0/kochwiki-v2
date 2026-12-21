import os


def configure_test_environment() -> None:
    os.environ["DATABASE_URL"] = os.getenv(
        "TEST_DATABASE_URL",
        "postgresql+psycopg://test:test@localhost:5433/kochwiki_test",
    )
    os.environ["AI_SERVICE_GATEWAY_URL"] = ""
    for variable in (
        "OIDC_ISSUER",
        "OIDC_CLIENT_SECRET",
        "OIDC_CALLBACK_URL",
        "OIDC_BACKCHANNEL_URL",
    ):
        os.environ[variable] = ""
    os.environ["OIDC_CLIENT_ID"] = "kochwiki"


# Configure the environment before application imports initialize settings and the database.
configure_test_environment()

pytest_plugins = (
    "tests.fixtures_database",
    "tests.fixtures_identity",
    "tests.fixtures_client",
    "tests.fixtures_mcp",
)
