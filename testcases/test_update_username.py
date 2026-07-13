import time
from pathlib import Path

import allure
import pytest
import yaml


DATA_FILE = Path(__file__).resolve().parents[1] / "data" / "update_username_cases.yaml"

ADDRESS_PREFIX = "EVM:"

BASIC_USER_INFO_QUERY = """
query BasicUserInfo($address: String!) {
  addressInfo(address: $address) {
    id
    username
    avatar
    address
    displayDiscord
    displayGithub
    displayTelegram
    displayTwitter
    displayWorldcoin
    displayNamePref
    __typename
  }
}
"""

USER_NAME_EXISTS_QUERY = """
query UserNameExists($username: String!) {
  userNameExists(username: $username) {
    exists
    errorMessage
    __typename
  }
}
"""

UPDATE_USERNAME_MUTATION = """
mutation UpdateUsername($input: UpdateUsernameInput!) {
  updateUsername(input: $input) {
    code
    message
    __typename
  }
}
"""

UPDATE_PROFILE_MUTATION = """
mutation UpdateProfile($input: UpdateProfileInput!) {
  updateProfile(input: $input) {
    code
    message
    __typename
  }
}
"""


def _load_cases() -> dict:
    with DATA_FILE.open(encoding="utf-8") as file:
        return yaml.safe_load(file)


def _evm_address(address: str) -> str:
    address = address.strip()
    if address.startswith(ADDRESS_PREFIX):
        return address
    return f"{ADDRESS_PREFIX}{address}"


def _plain_address(address: str) -> str:
    address = address.strip()
    if address.startswith(ADDRESS_PREFIX):
        return address[len(ADDRESS_PREFIX):]
    return address


def _client_for(galxe_login, address: str):
    login_result = galxe_login(address)
    client = login_result["graphql_client"]
    client.set_authorization(login_result["auth_token"])
    return client


def _client_for_or_skip(galxe_login, address: str):
    try:
        return _client_for(galxe_login, address)
    except ValueError as error:
        pytest.skip(str(error))


def _basic_user_info(client, address: str) -> dict:
    result = client.execute(
        operation_name="BasicUserInfo",
        query=BASIC_USER_INFO_QUERY,
        variables={"address": _evm_address(address)},
    )
    return result["data"]["addressInfo"]


def _username_exists(client, username: str) -> dict:
    result = client.execute(
        operation_name="UserNameExists",
        query=USER_NAME_EXISTS_QUERY,
        variables={"username": username},
    )
    return result["data"]["userNameExists"]


def _update_username(client, address: str, username: str) -> dict:
    return client.execute(
        operation_name="UpdateUsername",
        query=UPDATE_USERNAME_MUTATION,
        variables={
            "input": {
                "schema": _evm_address(address),
                "username": username,
            }
        },
    )


def _update_profile(client, user_info: dict, username: str) -> dict:
    profile_input = {
        "username": username,
        "address": user_info["address"],
        "avatar": user_info.get("avatar") or "",
        "displayDiscord": bool(user_info.get("displayDiscord")),
        "displayGithub": bool(user_info.get("displayGithub")),
        "displayTelegram": bool(user_info.get("displayTelegram")),
        "displayTwitter": bool(user_info.get("displayTwitter")),
        "displayWorldcoin": bool(user_info.get("displayWorldcoin")),
        "displayNamePref": user_info.get("displayNamePref") or "USERNAME",
    }
    return client.execute(
        operation_name="UpdateProfile",
        query=UPDATE_PROFILE_MUTATION,
        variables={"input": profile_input},
    )


def _assert_graphql_error(exc_info, expected_message: str) -> None:
    message = str(exc_info.value)
    assert expected_message in message


@allure.epic("Galxe")
@allure.feature("账号设置")
@allure.story("修改用户名")
class TestUpdateUsername:
    @allure.title("查询当前用户基础信息")
    def test_basic_user_info_should_return_current_username(self, galxe_login):
        cases = _load_cases()
        address = cases["accounts"]["auth_default"]
        client = _client_for(galxe_login, address)

        user_info = _basic_user_info(client, address)

        assert user_info["address"].lower() == _plain_address(address).lower()
        assert "username" in user_info

    @allure.title("已存在用户名查询返回 exists 为 true")
    def test_username_exists_should_return_true_for_duplicate_name(self, galxe_login):
        cases = _load_cases()
        address = cases["accounts"]["auth_default"]
        client = _client_for(galxe_login, address)

        result = _username_exists(client, cases["duplicate_username"])

        assert result["exists"] is cases["expected_errors"]["exists_flag"]

    @allure.title("非法用户名查询返回 Username is invalid")
    def test_username_exists_should_reject_invalid_username(self, galxe_login):
        cases = _load_cases()
        address = cases["accounts"]["auth_default"]
        client = _client_for(galxe_login, address)
        username = cases["invalid_username"]

        with pytest.raises(RuntimeError) as exc_info:
            _username_exists(client, username)

        _assert_graphql_error(exc_info, cases["expected_errors"]["invalid"])

    @allure.title("非法用户名调用 UpdateUsername 返回 Username is invalid")
    def test_update_username_should_reject_invalid_username(self, galxe_login):
        cases = _load_cases()
        address = cases["accounts"]["auth_default"]
        client = _client_for(galxe_login, address)
        username = cases["invalid_username"]

        with pytest.raises(RuntimeError) as exc_info:
            _update_username(client, address, username)

        _assert_graphql_error(exc_info, cases["expected_errors"]["invalid"])

    @allure.title("半年限制账号调用 UpdateUsername 被拒绝")
    def test_update_username_should_reject_cooldown_limited_user(self, galxe_login):
        cases = _load_cases()
        address = cases["accounts"]["cooldown_limited"]
        client = _client_for_or_skip(galxe_login, address)
        username = f"{cases['valid_username']['prefix']}{int(time.time())}"

        with pytest.raises(RuntimeError) as exc_info:
            _update_username(client, address, username)

        _assert_graphql_error(exc_info, cases["expected_errors"]["cooldown"])

    @allure.title("UpdateUsername 成功后调用 UpdateProfile 并校验 BasicUserInfo")
    @pytest.mark.skipif(
        not bool(int(__import__("os").getenv("RUN_MUTATING_USERNAME_TESTS", "0"))),
        reason="该用例会真实修改生产账号用户名，默认跳过；确认后设置 RUN_MUTATING_USERNAME_TESTS=1 执行。",
    )
    def test_update_username_success_then_update_profile(self, galxe_login):
        cases = _load_cases()
        address = cases["accounts"]["editable"]
        client = _client_for(galxe_login, address)
        username = f"{cases['valid_username']['prefix']}{int(time.time())}"

        before = _basic_user_info(client, address)
        _update_username(client, address, username)
        _update_profile(client, before, username)
        after = _basic_user_info(client, address)

        assert after["username"] == username
