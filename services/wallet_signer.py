# services/wallet_signer.py

from eth_account import Account
from eth_account.messages import encode_defunct


class WalletSigner:
    def __init__(self, private_key: str):
        if not private_key:
            raise ValueError("private_key 不能为空")

        self._private_key = private_key
        self._account = Account.from_key(private_key)

    @property
    def address(self) -> str:
        """根据私钥推导 EVM 钱包地址。"""
        return self._account.address

    def sign_message(self, message: str) -> str:
        """
        按照 EIP-191 personal_sign 的方式签名普通文本消息。
        """
        signable_message = encode_defunct(text=message)

        signed_message = Account.sign_message(
            signable_message,
            private_key=self._private_key,
        )

        signature = signed_message.signature.hex()

        if not signature.startswith("0x"):
            signature = f"0x{signature}"

        return signature