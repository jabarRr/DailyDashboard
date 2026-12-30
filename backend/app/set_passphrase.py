"""Asks for a passphrase and stores its hash in .env. Run with `npm run passphrase`."""

from getpass import getpass

from argon2 import PasswordHasher

from app.config import ENV_FILE

KEY = "APP_PASSPHRASE_HASH="


def main() -> None:
    passphrase = getpass("New passphrase (nothing shows as you type): ")
    if len(passphrase) < 16:
        raise SystemExit("Use at least 16 characters. Four or five random words work well.")
    if getpass("Type it again: ") != passphrase:
        raise SystemExit("They didn't match, so nothing was changed.")
    lines = ENV_FILE.read_text("utf-8").splitlines() if ENV_FILE.exists() else []
    lines = [line for line in lines if not line.startswith(KEY)]
    # Single quotes stop anything treating the $ signs in the hash as variables.
    lines.append(f"{KEY}'{PasswordHasher().hash(passphrase)}'")
    ENV_FILE.write_text("\n".join(lines) + "\n", "utf-8")
    print("Saved the hash to .env. The passphrase itself isn't stored, so keep it somewhere safe.")


if __name__ == "__main__":
    main()
