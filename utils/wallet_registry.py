import json
import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
WALLETS_FILE = PROJECT_ROOT / "config" / "wallets.json"


def normalize_address(address: str) -> str:
    return address.strip().lower()


def load_wallet_map() -> dict[str, str]:
    wallets: dict[str, str] = {}

    if WALLETS_FILE.exists():
        with WALLETS_FILE.open(encoding="utf-8") as file:
            data = json.load(file)
        if not isinstance(data, dict):
            raise ValueError("config/wallets.json 必须是 address -> private_key 的对象")
        wallets.update({normalize_address(key): value for key, value in data.items()})

    env_keys = os.getenv("GALXE_WALLET_KEYS")
    if env_keys:
        data = json.loads(env_keys)
        if not isinstance(data, dict):
            raise ValueError("GALXE_WALLET_KEYS 必须是 JSON 对象")
        wallets.update({normalize_address(key): value for key, value in data.items()})

    return wallets


def resolve_private_key(address: str | None = None) -> str:
    wallet_map = load_wallet_map()

    if address:
        private_key = wallet_map.get(normalize_address(address))
        if not private_key:
            available = ", ".join(wallet_map) or "无"
            raise ValueError(
                f"未找到地址 {address} 对应的私钥，可用地址: {available}"
            )
        return private_key

    private_key = os.getenv("GALXE_PRIVATE_KEY")
    if private_key:
        return private_key

    if wallet_map:
        return next(iter(wallet_map.values()))

    raise ValueError(
        "未配置私钥，请设置 GALXE_PRIVATE_KEY、config/wallets.json 或 GALXE_WALLET_KEYS"
    )


def list_wallet_addresses() -> list[str]:
    return list(load_wallet_map())
