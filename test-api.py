#!/usr/bin/env python3

import sys
import json
import requests
from urllib.parse import urlparse, parse_qs
import uuid

def login():
    login_url = "http://localhost:8080/api/v1/login"
    login_payload = {
        "user_id": "blotout@airflow.com",
        "password": "blotout-703303254153"
    }
    resp = requests.post(login_url, json=login_payload)
    if resp.status_code != 200:
        return None, f"Login failed: {resp.status_code} {resp.text}"

    data = resp.json()
    url = data.get("url")
    if not url:
        return None, "Token URL missing in login response"

    parsed_url = urlparse(url)
    query_params = parse_qs(parsed_url.query)
    token = query_params.get("bo", [None])[0]
    if not token:
        return None, "Token parameter 'su' missing in URL"
    return token, None

def run_query(token, query, schema):
    query_url = "http://localhost:8080/api/v1/operations/run_query"
    headers = {
        "Content-Type": "application/json",
        "token": token
    }
    payload = {
        "query": query,
        "schema": schema
    }
    resp = requests.post(query_url, json=payload, headers=headers)
    if resp.status_code != 200:
        return None, f"Query failed: {resp.status_code} {resp.text}"
    return resp.json(), None

def main():
    # Read JSON-RPC request from stdin
    raw = sys.stdin.read()
    try:
        request = json.loads(raw)
    except Exception as e:
        error_response = {
            "jsonrpc": "2.0",
            "id": None,
            "error": {
                "code": -32700,
                "message": "Parse error: Invalid JSON input",
                "data": str(e)
            }
        }
        print(json.dumps(error_response))
        sys.exit(1)

    request_id = request.get("id", None)
    params = request.get("params", {})

    # Extract query and schema from params
    query = params.get("query")
    schema = params.get("schema", "public")

    if not query:
        error_response = {
            "jsonrpc": "2.0",
            "id": request_id,
            "error": {
                "code": -32602,
                "message": "Invalid params: 'query' parameter is required"
            }
        }
        print(json.dumps(error_response))
        sys.exit(1)

    # Perform login
    token, login_err = login()
    if login_err:
        error_response = {
            "jsonrpc": "2.0",
            "id": request_id,
            "error": {
                "code": -32000,
                "message": "Login failed",
                "data": login_err
            }
        }
        print(json.dumps(error_response))
        sys.exit(1)

    # Run the query
    result, query_err = run_query(token, query, schema)
    if query_err:
        error_response = {
            "jsonrpc": "2.0",
            "id": request_id,
            "error": {
                "code": -32001,
                "message": "Query failed",
                "data": query_err
            }
        }
        print(json.dumps(error_response))
        sys.exit(1)

    # Return success result in JSON-RPC format
    success_response = {
        "jsonrpc": "2.0",
        "id": request_id,
        "result": result
    }
    print(json.dumps(success_response))

if __name__ == "__main__":
    main()
