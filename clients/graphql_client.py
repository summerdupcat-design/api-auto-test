# clients/graphql_client.py

from typing import Any

import requests


class GraphQLClient:
    def __init__(
        self,
        url: str,
        headers: dict[str, str] | None = None,
        timeout: int = 15,
    ):
        self.url = url
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(
            {
                "accept": "*/*",
                "content-type": "application/json",
                **(headers or {}),
            }
        )

    def set_authorization(self, token: str) -> None:
        self.session.headers["authorization"] = token

    def update_headers(self, headers: dict[str, str]) -> None:
        self.session.headers.update(headers)

    def execute(
        self,
        operation_name: str,
        query: str,
        variables: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        payload = {
            "operationName": operation_name,
            "variables": variables or {},
            "query": query,
        }

        response = self.session.post(
            self.url,
            json=payload,
            timeout=self.timeout,
        )

        response.raise_for_status()
        body = response.json()

        # GraphQL 即使 HTTP 200，也可能返回 errors
        if body.get("errors"):
            raise RuntimeError(
                f"GraphQL 请求失败: {body['errors']}"
            )

        return body