from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Groq — required for all agent responses
    groq_api_key: str = ""

    # Telegram — only needed when running the webhook server (main.py)
    telegram_bot_token: str = ""

    # Team Telegram chat IDs — placeholders are fine for CLI-only use
    telegram_chat_chief_assistant: str = "0"
    telegram_chat_it_specialist: str = "0"
    telegram_chat_ai_specialist: str = "0"
    telegram_chat_sys_logistics: str = "0"
    telegram_chat_reception: str = "0"
    telegram_chat_hr: str = "0"

    # Google
    google_credentials_file: str = "google_credentials.json"
    google_sheet_id: str = ""
    google_calendar_id: str = "primary"

    # Email
    email_address: str = ""
    email_app_password: str = ""
    email_default_recipient: str = ""

    # Jira
    jira_server: str = ""
    jira_email: str = ""
    jira_api_token: str = ""
    jira_project_key: str = "OPS"

    # App
    app_env: str = "development"
    log_level: str = "INFO"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}

    @property
    def chat_id_map(self) -> dict[str, str]:
        """Maps Telegram chat_id (str) → agent id."""
        return {
            self.telegram_chat_chief_assistant: "conductor",
            self.telegram_chat_it_specialist:   "sysagent",
            self.telegram_chat_ai_specialist:   "ai_projects",
            self.telegram_chat_sys_logistics:   "logistics",
            self.telegram_chat_reception:       "frontdesk",
            self.telegram_chat_hr:              "hr",
        }


@lru_cache
def get_settings() -> Settings:
    return Settings()
