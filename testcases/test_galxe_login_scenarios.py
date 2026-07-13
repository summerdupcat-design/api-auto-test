from pathlib import Path

import allure
import pytest
import yaml

from clients.galxe_auth_client import GalxeAuthClient
from clients.graphql_client import GraphQLClient
from conftest import DEFAULT_CHAIN_ID, DEFAULT_GRAPHQL_URL
from services.wallet_signer import WalletSigner
from utils.siwe_message import build_galxe_siwe_message
from utils.wallet_registry import resolve_private_key


DATA_FILE = Path(__file__).resolve().parents[1] / "data" / "login_cases.yaml"

BASIC_USER_INFO_QUERY = """
query BasicUserInfo($address: String!) {
  addressInfo(address: $address) {
    id
    username
    address
    __typename
  }
}
"""

SIGN_IN_MUTATION = """
mutation SignIn($input: Auth) {
  signin(input: $input)
}
"""

GET_NONCE_MUTATION = """
mutation GetNonce {
  nonce
}
"""


def _load_cases() -> dict:
    with DATA_FILE.open(encoding="utf-8") as file:
        return yaml.safe_load(file)


def _graphql_client() -> GraphQLClient:
    return GraphQLClient(
        url=DEFAULT_GRAPHQL_URL,
        headers={
            "origin": "https://app.galxe.com",
            "platform": "web",
            "device-id": "ga-login-scenario",
            "x-unique-client-id": "ga-login-scenario",
        },
    )


def _evm_address(address: str) -> str:
    address = address.strip()
    if address.startswith("EVM:"):
        return address
    return f"EVM:{address}"


def _plain_address(address: str) -> str:
    address = address.strip()
    if address.startswith("EVM:"):
        return address[len("EVM:"):]
    return address


def _login_or_skip(galxe_login, address: str):
    try:
        return galxe_login(address)
    except ValueError as error:
        pytest.skip(str(error))


def _wallet_signer_or_skip(address: str) -> WalletSigner:
    try:
        return WalletSigner(resolve_private_key(address))
    except ValueError as error:
        pytest.skip(str(error))


def _sign_in(client: GraphQLClient, address: str, message: str, signature: str) -> dict:
    return client.execute(
        operation_name="SignIn",
        query=SIGN_IN_MUTATION,
        variables={
            "input": {
                "address": address,
                "signature": signature,
                "message": message,
                "addressType": "EVM",
                "publicKey": str(DEFAULT_CHAIN_ID),
            }
        },
    )


def _basic_user_info(client: GraphQLClient, address: str) -> dict:
    result = client.execute(
        operation_name="BasicUserInfo",
        query=BASIC_USER_INFO_QUERY,
        variables={"address": _evm_address(address)},
    )
    return result["data"]["addressInfo"]


def _assert_graphql_error(exc_info, expected_keyword: str) -> None:
    assert expected_keyword.lower() in str(exc_info.value).lower()


@allure.epic("Galxe")
@allure.feature("登录鉴权")
@allure.story("钱包登录")
class TestGalxeLoginScenarios:
    @allure.title("指定钱包登录成功并返回 auth token")
    def test_wallet_login_should_return_auth_token(self, galxe_login):
        cases = _load_cases()
        address = cases["accounts"]["auth_default"]

        login_result = _login_or_skip(galxe_login, address)

        assert login_result["address"].lower() == _plain_address(address).lower()
        assert login_result["auth_token"]
        assert login_result["response"]["data"]["signin"] == login_result["auth_token"]

    @allure.title("登录后 GraphQLClient 写入 authorization header")
    def test_wallet_login_should_set_authorization_header(self, galxe_login):
        cases = _load_cases()
        address = cases["accounts"]["auth_default"]
        login_result = _login_or_skip(galxe_login, address)
        client = login_result["graphql_client"]

        client.set_authorization(login_result["auth_token"])

        assert client.session.headers["authorization"] == login_result["auth_token"]

    @allure.title("登录后可调用 BasicUserInfo 查询当前地址")
    def test_authenticated_client_should_query_basic_user_info(self, galxe_login):
        cases = _load_cases()
        address = cases["accounts"]["auth_default"]
        login_result = _login_or_skip(galxe_login, address)
        client = login_result["graphql_client"]
        client.set_authorization(login_result["auth_token"])

        user_info = _basic_user_info(client, address)

        assert user_info["address"].lower() == _plain_address(address).lower()
        assert "username" in user_info

    @allure.title("连续两次获取 nonce 均返回非空且不重复")
    def test_nonce_should_be_non_empty_and_unique(self):
        client = _graphql_client()

        first = client.execute(operation_name="GetNonce", query=GET_NONCE_MUTATION)
        second = client.execute(operation_name="GetNonce", query=GET_NONCE_MUTATION)

        first_nonce = first["data"]["nonce"]
        second_nonce = second["data"]["nonce"]
        assert first_nonce
        assert second_nonce
        assert first_nonce != second_nonce

    @allure.title("非法 signature 登录失败")
    def test_sign_in_should_reject_invalid_signature(self):
        cases = _load_cases()
        address = cases["accounts"]["auth_default"]
        client = _graphql_client()
        auth_client = GalxeAuthClient(
            graphql_client=client,
            wallet_signer=_wallet_signer_or_skip(address),
            chain_id=DEFAULT_CHAIN_ID,
        )
        nonce = auth_client.get_nonce()
        message = build_galxe_siwe_message(
            address=address,
            nonce=nonce,
            chain_id=DEFAULT_CHAIN_ID,
        )

        with pytest.raises(RuntimeError) as exc_info:
            _sign_in(client, address, message, cases["invalid_signature"])

        _assert_graphql_error(exc_info, cases["expected_errors"]["invalid_signature"])

    @allure.title("address 与签名钱包不匹配时登录失败")
    def test_sign_in_should_reject_address_signature_mismatch(self):
        cases = _load_cases()
        signer_address = cases["accounts"]["auth_default"]
        claimed_address = cases["accounts"]["mismatch_address"]
        client = _graphql_client()
        signer = _wallet_signer_or_skip(signer_address)
        auth_client = GalxeAuthClient(
            graphql_client=client,
            wallet_signer=signer,
            chain_id=DEFAULT_CHAIN_ID,
        )
        nonce = auth_client.get_nonce()
        message = build_galxe_siwe_message(
            address=claimed_address,
            nonce=nonce,
            chain_id=DEFAULT_CHAIN_ID,
        )
        signature = signer.sign_message(message)

        with pytest.raises(RuntimeError) as exc_info:
            _sign_in(client, claimed_address, message, signature)

        _assert_graphql_error(exc_info, cases["expected_errors"]["address_mismatch"])
