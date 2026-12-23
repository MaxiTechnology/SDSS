"""Operator terminal only. No account listing, reset, upgrade or seed command."""
import argparse
from getpass import getpass, GetPassWarning
import os
import sys
import warnings

import auth
import billing
import database
import hosted
from deployment_config import resolve_environment


def add_owner(data):
    if not hosted.requested(os.environ):
        raise RuntimeError("Hosted mode required.")
    with database.connect() as c:
        hosted.verify(c)
        user = billing.create_customer(c, data)
        c.execute("UPDATE auth_users SET must_change=true WHERE id=%s", (user['id'],))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['init','owner'])
    args = parser.parse_args()
    resolve_environment(os.environ)
    if not sys.stdin.isatty() or not hosted.requested(os.environ):
        raise SystemExit("Use a trusted private terminal with academic deployment settings.")
    warnings.simplefilter("error", GetPassWarning)
    name = auth.username(input("Synthetic username: "))
    display = input("Fictional display name: ").strip()
    if not 1 <= len(display) <= 100:
        raise ValueError("Invalid display name")
    password = auth.password(getpass("Unique password (hidden, 15-128 characters): "))
    if password != getpass("Confirm password: "):
        raise ValueError("Passwords differ")
    if args.action == "init":
        hosted.initialize()
        auth.bootstrap_administrator(name,display,password)
    else:
        add_owner(billing.Registration(username=name,display_name=display,password=password))
    print("Account created. Owners must replace their temporary password at first sign-in.")


if __name__ == "__main__":
    try:
        main()
    except (Exception, KeyboardInterrupt):
        raise SystemExit("Setup stopped. Check the dedicated database, mode, role and account inputs. Never reset an existing database.") from None
