def test_galxe_wallet_login(galxe_login_result, galxe_auth_token, galxe_auth_headers):
    assert galxe_auth_token
    assert galxe_login_result["response"]["data"]["signin"] == galxe_auth_token
    assert "authorization" in galxe_auth_headers
    assert galxe_auth_headers["authorization"] == galxe_auth_token

    print("address:", galxe_login_result["address"])
    print("auth_token:", galxe_auth_token)
