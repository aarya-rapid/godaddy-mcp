from __future__ import annotations

import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass
class ServerSettings:
    host: str = os.getenv("HOST", "0.0.0.0")
    port: int = int(os.getenv("PORT", "8000"))


@dataclass
class GoDaddySettings:
    api_key: str = os.getenv("GODADDY_API_KEY", "")
    api_secret: str = os.getenv("GODADDY_API_SECRET", "")
    base_url: str = os.getenv("GODADDY_BASE_URL", "https://api.ote-godaddy.com")

    def validate(self) -> None:
        if not self.api_key:
            raise RuntimeError("GODADDY_API_KEY is not set")
        if not self.api_secret:
            raise RuntimeError("GODADDY_API_SECRET is not set")


server_settings = ServerSettings()
godaddy_settings = GoDaddySettings()
godaddy_settings.validate()
