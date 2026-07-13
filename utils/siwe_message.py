# utils/siwe_message.py

from datetime import datetime, timedelta, timezone


def to_iso8601_milliseconds(value: datetime) -> str:
    """
    转成类似：
    2026-07-11T13:36:33.632Z
    """
    return (
        value.astimezone(timezone.utc)
        .isoformat(timespec="milliseconds")
        .replace("+00:00", "Z")
    )


def build_galxe_siwe_message(
    address: str,
    nonce: str,
    chain_id: int,
    domain: str = "app.galxe.com",
    uri: str = "https://app.galxe.com",
    validity_days: int = 7,
) -> str:
    if not nonce:
        raise ValueError("nonce 不能为空")

    issued_at = datetime.now(timezone.utc)
    expiration_time = issued_at + timedelta(days=validity_days)

    return (
        f"{domain} wants you to sign in with your Ethereum account:\n"
        f"{address}\n"
        "\n"
        "Sign in with Ethereum to the app.\n"
        "\n"
        f"URI: {uri}\n"
        "Version: 1\n"
        f"Chain ID: {chain_id}\n"
        f"Nonce: {nonce}\n"
        f"Issued At: {to_iso8601_milliseconds(issued_at)}\n"
        f"Expiration Time: {to_iso8601_milliseconds(expiration_time)}"
    )