"""Small Subora client. Requires Python 3.11+ and no packages."""

import argparse
import getpass
import ipaddress
import json
import os
import re
import socket
import sys
import tempfile
from http.client import HTTPSConnection, HTTPException
from pathlib import Path

HOST = "api.subora.ru"
PATH = "/v1/subdomains"
DOMAIN = re.compile(r"[a-z0-9][a-z0-9-]{0,61}[a-z0-9]\.subora\.(ru|online)")
ERRORS = {
    401: "invalid_token",
    403: "account_or_quota_restricted",
    409: "name_unavailable",
    422: "invalid_or_reserved_input",
    429: "rate_limited",
    502: "dns_provider_error",
    503: "temporarily_busy",
}


class ClientError(Exception):
    """Only local, non-sensitive error labels are safe for display."""


def record(name, ip):
    if not isinstance(name, str) or not DOMAIN.fullmatch(name.lower()):
        raise ClientError("invalid_domain")
    if not isinstance(ip, str) or "%" in ip:
        raise ClientError("invalid_ip")
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        raise ClientError("invalid_ip") from None
    return {
        "full_domain": name.lower(),
        "ip_address": str(addr),
        "record_type": "A" if addr.version == 4 else "AAAA",
    }


def credential_path():
    return Path.home() / ".subora" / ("token.dpapi" if os.name == "nt" else "token")


def windows_protect(value, decrypt=False):
    """Use native current-user DPAPI without passing secrets to a subprocess."""
    import ctypes as ct
    from ctypes import wintypes

    class Blob(ct.Structure):
        _fields_ = [("size", wintypes.DWORD), ("data", ct.c_void_p)]

    raw = bytes.fromhex(value) if decrypt else value.encode("ascii")
    buffer = ct.create_string_buffer(raw)
    source = Blob(len(raw), ct.cast(buffer, ct.c_void_p))
    target = Blob()
    crypto = ct.WinDLL("crypt32")
    transform = crypto.CryptUnprotectData if decrypt else crypto.CryptProtectData
    # CRYPTPROTECT_UI_FORBIDDEN. No machine-wide access or interactive prompts.
    if not transform(ct.byref(source), None, None, None, None, 1, ct.byref(target)):
        raise ClientError("credential_store_error")
    try:
        result = ct.string_at(target.data, target.size)
        return result.decode("ascii") if decrypt else result.hex()
    finally:
        ct.memset(target.data, 0, target.size)
        ct.WinDLL("kernel32").LocalFree(ct.c_void_p(target.data))


def save_token(token):
    path = credential_path()
    path.parent.mkdir(mode=0o700, exist_ok=True)
    if path.parent.is_symlink():
        raise ClientError("unsafe_storage_directory")
    if os.name != "nt":
        info = path.parent.stat()
        if info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ClientError("unsafe_storage_permissions")
    value = windows_protect(token) if os.name == "nt" else token
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        temp = Path(tmp.name)
        tmp.write(value.encode("ascii"))
    try:
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def read_token():
    if os.getenv("SUBORA_TOKEN"):
        return os.environ["SUBORA_TOKEN"].strip()
    path = credential_path()
    if not path.is_file() or path.is_symlink():
        raise ClientError("connect_or_set_SUBORA_TOKEN")
    value = path.read_text(encoding="ascii").strip()
    return windows_protect(value, decrypt=True) if os.name == "nt" else value


def request(payload=None, *, token=None):
    if token is None:
        token = read_token()
    if not re.fullmatch(r"subora_[a-zA-Z0-9_-]{43}", token):
        raise ClientError("set_SUBORA_TOKEN_from_Telegram")
    conn = HTTPSConnection(HOST, timeout=20)
    try:
        headers = {"Authorization": "Bearer " + token, "Accept": "application/json"}
        if payload is None:
            conn.request("GET", PATH, headers=headers)
        else:
            headers["Content-Type"] = "application/json"
            conn.request("POST", PATH, body=json.dumps(payload), headers=headers)
        response = conn.getresponse()
        if response.status not in (200, 201):
            raise ClientError(ERRORS.get(response.status, "unexpected_http_status"))
        return response.status, json.loads(response.read(1_048_576))
    finally:
        conn.close()


def run(action, name=None, ip=None):
    if action == "connect":
        if os.getenv("SUBORA_TOKEN"):
            raise ClientError("SUBORA_TOKEN_already_set_use_list_or_unset")
        token = (
            getpass.getpass("Subora token: ")
            if sys.stdin.isatty()
            else sys.stdin.readline(128)
        ).strip()
        _, data = request(token=token)
        if not isinstance(data, dict) or not isinstance(data.get("subdomains"), list):
            raise ClientError("invalid_response")
        save_token(token)
        return {"status": "connected", "used": len(data["subdomains"])}
    if action == "list":
        _, data = request()
        limit = data["limit"]
        if limit is not None and (type(limit) is not int or limit < 0):
            raise ClientError("invalid_response")
        items = [record(x["full_domain"], x["ip_address"]) for x in data["subdomains"]]
        return {
            "limit": limit,
            "remaining": None if limit is None else max(0, limit - len(items)),
            "subdomains": items,
        }

    expected = record(name, ip)
    domain, address = expected["full_domain"], expected["ip_address"]
    if action == "check":
        try:
            answers = socket.getaddrinfo(domain + ".", None, type=socket.SOCK_STREAM)
        except socket.gaierror:
            return {"status": "unresolved", **expected}
        matches = any(
            ipaddress.ip_address(a[4][0]) == ipaddress.ip_address(address)
            for a in answers
        )
        return {"status": "matched" if matches else "mismatch", **expected}

    if action != "create":
        raise ClientError("unknown_action")
    label, zone = domain.split(".", 1)
    status, data = request({"name": label, "zone": zone, "ip": address})
    if any(data[key] != value for key, value in expected.items()):
        raise ClientError("invalid_response")
    return {"status": "created" if status == 201 else "already_exists", **expected}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("list")
    actions.add_parser("connect")
    for action in ("create", "check"):
        sub = actions.add_parser(action)
        sub.add_argument("name")
        sub.add_argument("ip")
    try:
        print(json.dumps(run(**vars(parser.parse_args()))))
        return 0
    except ClientError as exc:
        error = str(exc)
    except (OSError, HTTPException):
        error = "network_error_check_list_before_retry"
    except (ValueError, KeyError, TypeError, RecursionError):
        error = "invalid_response"
    print(json.dumps({"error": error}), file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
