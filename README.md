# api-auto-test

Galxe API automation tests built with Python, pytest, requests, and Allure.

## What It Covers

- Galxe GraphQL API requests
- Wallet-based login flow
- SIWE message construction
- EVM message signing with `eth-account`
- Scenario data driven by YAML

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create a local `.env` file for secrets:

```bash
GALXE_PRIVATE_KEY=your_private_key
GALXE_GRAPHQL_URL=https://graphigo.prd.galaxy.eco/query
```

## Run Tests

```bash
pytest
```

Generate the Allure report:

```bash
python main.py
```
