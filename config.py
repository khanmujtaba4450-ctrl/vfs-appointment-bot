"""Loads bot configuration from environment variables (.env)."""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


def _require(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(
            f"Missing required environment variable: {name}. "
            "Copy .env.example to .env and fill it in."
        )
    return value


def _optional(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


@dataclass
class Applicant:
    """Personal information used to fill the 'Your Details' form."""

    first_name: str
    last_name: str
    date_of_birth: str
    gender: str
    nationality: str
    passport_number: str
    passport_expiry: str
    phone_code: str
    phone_number: str
    email_address: str


@dataclass
class Config:
    """All settings the bot needs, loaded from the environment."""

    vfs_email: str
    vfs_password: str
    base_url: str
    center: str
    category: str
    sub_category: str
    applicant: Applicant

    chrome_user_data_dir: str
    chrome_debug_port: int
    chrome_path: str = ""

    @classmethod
    def load(cls) -> "Config":
        applicant = Applicant(
            first_name=_require("FIRST_NAME"),
            last_name=_require("LAST_NAME"),
            date_of_birth=_optional("DATE_OF_BIRTH"),
            gender=_optional("GENDER"),
            nationality=_optional("NATIONALITY"),
            passport_number=_optional("PASSPORT_NUMBER"),
            passport_expiry=_optional("PASSPORT_EXPIRY"),
            phone_code=_optional("PHONE_CODE"),
            phone_number=_optional("PHONE_NUMBER"),
            email_address=_optional("EMAIL_ADDRESS"),
        )
        return cls(
            vfs_email=_require("VFS_EMAIL"),
            vfs_password=_require("VFS_PASSWORD"),
            base_url=_require("BASE_URL"),
            center=_require("CENTER"),
            category=_require("CATEGORY"),
            sub_category=_optional("SUB_CATEGORY"),
            applicant=applicant,
            chrome_user_data_dir=_optional("CHROME_USER_DATA_DIR", "./chrome-profile"),
            chrome_debug_port=int(_optional("CHROME_DEBUG_PORT", "9222")),
            chrome_path=_optional("CHROME_PATH"),
        )


# Convenience singleton used across the modules. Construction is deferred so that
# importing this module does not immediately require a populated .env (useful for
# tests and tooling).
def get_config() -> Config:
    return Config.load()
