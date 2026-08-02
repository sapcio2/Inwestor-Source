from __future__ import annotations
import argparse, sys
from getpass import getpass
from app.core.services.identity import IdentityError, IdentityService, UserConflictError, UserRole
from app.database.db import connect, init_schema

def build_parser():
    parser = argparse.ArgumentParser(description="Tworzy administratora Inwestora 5.0.")
    parser.add_argument("--username", default="admin")
    parser.add_argument("--display-name", default="Administrator")
    parser.add_argument("--password-stdin", action="store_true")
    parser.add_argument("--no-force-change", action="store_true")
    return parser

def _password(stdin: bool) -> str:
    if stdin:
        value = sys.stdin.readline()
        if not value:
            raise ValueError("Nie otrzymano hasła na stdin.")
        return value.rstrip("\r\n")
    first = getpass("Hasło administratora: ")
    second = getpass("Powtórz hasło: ")
    if first != second:
        raise ValueError("Podane hasła nie są identyczne.")
    return first

def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        password = _password(args.password_stdin)
        conn = connect()
        try:
            init_schema(conn)
            user = IdentityService(conn).create_user(
                username=args.username,
                password=password,
                display_name=args.display_name,
                role=UserRole.ADMIN,
                enabled=True,
                must_change_password=not args.no_force_change,
            )
        finally:
            conn.close()
    except UserConflictError as exc:
        print(f"BŁĄD: {exc}", file=sys.stderr)
        return 2
    except (IdentityError, ValueError) as exc:
        print(f"BŁĄD: {exc}", file=sys.stderr)
        return 1
    print("ADMIN USER CREATED")
    print(f"ID: {user.id}")
    print(f"Username: {user.username}")
    print(f"Role: {user.role}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
