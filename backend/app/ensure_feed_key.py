"""Adds FEED_KEY to .env if it's missing. It encrypts the saved timetable link."""

from cryptography.fernet import Fernet

from app.config import ENV_FILE

KEY = "FEED_KEY="


def main() -> None:
    content = ENV_FILE.read_text("utf-8") if ENV_FILE.exists() else ""
    if any(line.startswith(KEY) and line != KEY for line in content.splitlines()):
        return
    if content and not content.endswith("\n"):
        content += "\n"
    ENV_FILE.write_text(f"{content}{KEY}{Fernet.generate_key().decode()}\n", "utf-8")


if __name__ == "__main__":
    main()
