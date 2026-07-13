# clients/galxe_auth_client.py

from typing import Any

from clients.graphql_client import GraphQLClient
from services.wallet_signer import WalletSigner
from utils.siwe_message import build_galxe_siwe_message


class GalxeAuthClient:
    SIGN_IN_MUTATION = """
    mutation SignIn($input: Auth) {
      signin(input: $input)
    }
    """

    def __init__(
        self,
        graphql_client: GraphQLClient,
        wallet_signer: WalletSigner,
        chain_id: int = 127001,
    ):
        self.graphql_client = graphql_client
        self.wallet_signer = wallet_signer
        self.chain_id = chain_id

    def get_nonce(self) -> str:

        nonce_query = """
        mutation GetNonce {
          nonce
        }
        """

        result = self.graphql_client.execute(
            operation_name="GetNonce",
            query=nonce_query,
        )

        nonce = result.get("data", {}).get("nonce")

        if not nonce:
            raise RuntimeError(f"没有拿到 nonce，实际响应: {result}")

        return nonce

    def login(self) -> dict[str, Any]:
        address = self.wallet_signer.address
        nonce = self.get_nonce()

        message = build_galxe_siwe_message(
            address=address,
            nonce=nonce,
            chain_id=self.chain_id,
        )

        signature = self.wallet_signer.sign_message(message)

        variables = {
            "input": {
                "address": address,
                "signature": signature,
                "message": message,
                "addressType": "EVM",
                "publicKey": str(self.chain_id),
            }
        }

        result = self.graphql_client.execute(
            operation_name="SignIn",
            query=self.SIGN_IN_MUTATION,
            variables=variables,
        )

        return {
            "address": address,
            "nonce": nonce,
            "message": message,
            "signature": signature,
            "response": result,
        }

    @staticmethod
    def extract_auth_token(login_result: dict[str, Any]) -> str:
        token = login_result.get("response", {}).get("data", {}).get("signin")
        if not token:
            raise RuntimeError(f"登录未返回 auth token，实际响应: {login_result}")
        return token