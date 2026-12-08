import os
from pathlib import Path
from dataclasses import dataclass
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

BASE_DIR = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Settings:
    bot_token: str
    api_id: int
    api_hash: str
    admin_id: int

    database_path: Path
    archive_path: Path

    free_days: int
    price_7_days: int
    price_14_days: int
    price_30_days: int


def get_settings() -> Settings:
    required = [
        "BOT_TOKEN",
        "API_ID",
        "API_HASH",
        "ADMIN_ID",
    ]

    missing = [
        key for key in required
        if not os.getenv(key)
    ]

    if missing:
        raise RuntimeError(
            "Missing environment variables: "
            + ", ".join(missing)
        )

    try:
        return Settings(
            bot_token=os.environ["BOT_TOKEN"],
            api_id=int(os.environ["API_ID"]),
            api_hash=os.environ["API_HASH"],
            admin_id=int(os.environ["ADMIN_ID"]),

            database_path=Path(
                os.getenv(
                    "DATABASE_PATH",
                    str(BASE_DIR / "data" / "nargiza.db")
                )
            ),

            archive_path=Path(
                os.getenv(
                    "ARCHIVE_PATH",
                    str(BASE_DIR / "archive")
                )
            ),

            free_days=2,
            price_7_days=100,
            price_14_days=200,
            price_30_days=300,
        )

    except ValueError as error:
        raise RuntimeError(
            "API_ID and ADMIN_ID must be numbers"
        ) from error


settings = get_settings()
