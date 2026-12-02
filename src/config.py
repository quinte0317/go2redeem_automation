
import os

from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(PROJECT_ROOT / ".env")


def get_path(variable_name: str, default_path: Path) -> Path:
    configured_path = os.getenv(variable_name)

    if not configured_path:
        return default_path

    path = Path(configured_path)

    if not path.is_absolute():
        path = PROJECT_ROOT / path

    return path.resolve()


def get_bool(variable_name: str, default: bool) -> bool:
    raw_value = os.getenv(variable_name)

    if raw_value is None:
        return default

    normalized = raw_value.strip().lower()

    if normalized not in {"true", "false"}:
        raise ValueError(f"{variable_name} debe ser true o false.")

    return normalized == "true"


def get_int(
    variable_name: str,
    default: int,
    *,
    minimum: int = 0
) -> int:

    raw_value = os.getenv(variable_name)

    if raw_value is None or not raw_value.strip():
        return default

    try:
        value = int(raw_value)
    except ValueError as error:
        raise ValueError(
            f"{variable_name} debe ser un número entero."
        ) from error

    if value < minimum:
        raise ValueError(
            f"{variable_name} debe ser como mínimo {minimum}."
        )

    return value


@dataclass(frozen=True)
class Settings:
    """Configuración general e inmutable del proyecto."""

    environment: str

    input_file: Path
    output_directory: Path
    archive_directory: Path
    download_directory: Path
    logs_directory: Path
    database_file: Path

    external_integration_enabled: bool

    go2redeem_login_url: str
    go2redeem_email: str
    go2redeem_password: str

    browser_headless: bool
    browser_slow_mo_ms: int
    browser_timeout_ms: int


def load_settings() -> Settings:

    environment = os.getenv(
        "APP_ENV",
        "testing"
    ).strip().lower()

    allowed_environments = {
        "development",
        "testing",
        "production"
    }

    if environment not in allowed_environments:
        raise ValueError(
            f"Entorno no permitido: {environment}"
        )

    integration_enabled = get_bool(
        "EXTERNAL_INTEGRATION_ENABLED",
        False
    )

    login_url = os.getenv(
        "GO2REDEEM_LOGIN_URL",
        "https://backoffice.go2redeem.com/#!/login",
    ).strip()

    if not login_url.startswith(("https://", "http://")):
        raise ValueError(
            "GO2REDEEM_LOGIN_URL debe comenzar por http:// o https://."
        )

    return Settings(

        environment=environment,

        input_file=get_path(
            "INPUT_FILE",
            PROJECT_ROOT / "data" / "entrada.txt"
        ),

        output_directory=get_path(
            "OUTPUT_DIRECTORY",
            PROJECT_ROOT / "output"
        ),

        archive_directory=get_path(
            "ARCHIVE_DIRECTORY",
            PROJECT_ROOT / "data" / "archive"
        ),

        download_directory=get_path(
            "DOWNLOAD_DIRECTORY",
            PROJECT_ROOT / "data" / "downloads"
        ),

        logs_directory=get_path(
            "LOGS_DIRECTORY",
            PROJECT_ROOT / "logs"
        ),

        database_file=get_path(
            "DATABASE_FILE",
            PROJECT_ROOT / "data" / "automation.db"
        ),

        external_integration_enabled=integration_enabled,

        go2redeem_login_url=login_url,

        go2redeem_email=os.getenv(
            "GO2REDEEM_EMAIL",
            ""
        ).strip(),

        go2redeem_password=os.getenv(
            "GO2REDEEM_PASSWORD",
            ""
        ),

        browser_headless=get_bool(
            "BROWSER_HEADLESS",
            False
        ),

        browser_slow_mo_ms=get_int(
            "BROWSER_SLOW_MO_MS",
            100,
            minimum=0
        ),

        browser_timeout_ms=get_int(
            "BROWSER_TIMEOUT_MS",
            30_000,
            minimum=1
        ),
    )


settings = load_settings()

