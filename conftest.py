import os
from typing import Any

import pytest
from dotenv import load_dotenv

from clients.galxe_auth_client import GalxeAuthClient
from clients.graphql_client import GraphQLClient
from services.wallet_signer import WalletSigner
from utils.wallet_registry import resolve_private_key

load_dotenv()

DEFAULT_GRAPHQL_URL = "https://graphigo.prd.galaxy.eco/query"
DEFAULT_CHAIN_ID = 127001


def _build_base_headers() -> dict[str, str]:
    return {
        "origin": "https://app.galxe.com",
        "platform": "web",
        "device-id": os.getenv("GALXE_DEVICE_ID", "ga-user-"),
        "x-unique-client-id": os.getenv("GALXE_CLIENT_ID", "ga-user-"),
    }


def _perform_login(address: str | None = None) -> dict[str, Any]:
    private_key = resolve_private_key(address)
    wallet = WalletSigner(private_key)

    graphql_client = GraphQLClient(
        url=os.getenv("GALXE_GRAPHQL_URL", DEFAULT_GRAPHQL_URL),
        headers=_build_base_headers(),
    )

    auth_client = GalxeAuthClient(
        graphql_client=graphql_client,
        wallet_signer=wallet,
        chain_id=int(os.getenv("GALXE_CHAIN_ID", DEFAULT_CHAIN_ID)),
    )

    result = auth_client.login()
    result["auth_token"] = GalxeAuthClient.extract_auth_token(result)
    result["graphql_client"] = graphql_client
    return result


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--galxe-address",
        action="store",
        default=None,
        help="指定 Galxe 登录钱包地址，例如 0x3094...",
    )


@pytest.fixture(scope="session")
def galxe_address(request: pytest.FixtureRequest) -> str | None:
    cli_address = request.config.getoption("--galxe-address")
    if cli_address:
        return cli_address
    return os.getenv("GALXE_ADDRESS")


@pytest.fixture(scope="session")
def galxe_login_result(galxe_address: str | None) -> dict[str, Any]:
    return _perform_login(galxe_address)


@pytest.fixture(scope="session")
def galxe_auth_token(galxe_login_result: dict[str, Any]) -> str:
    return galxe_login_result["auth_token"]


@pytest.fixture(scope="session")
def galxe_auth_headers(galxe_auth_token: str) -> dict[str, str]:
    return {
        **_build_base_headers(),
        "authorization": galxe_auth_token,
    }


@pytest.fixture(scope="session")
def authenticated_graphql_client(
    galxe_login_result: dict[str, Any],
    galxe_auth_token: str,
) -> GraphQLClient:
    client = galxe_login_result["graphql_client"]
    client.set_authorization(galxe_auth_token)
    return client


@pytest.fixture
def galxe_login():
    def _login(address: str | None = None) -> dict[str, Any]:
        return _perform_login(address)

    return _login


class Data:
    pass


@pytest.fixture(scope="class")
def setup():
    print("我是前置代码111111")
    yield Data()
    print("我是后置代码11111")
