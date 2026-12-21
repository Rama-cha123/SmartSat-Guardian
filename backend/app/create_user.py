"""Create a local login after migrating the database."""

import argparse, getpass
from argon2 import PasswordHasher
from .db import engine, users

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("name")
    p.add_argument("role", choices=["Administrator", "Engineer", "Observer"])
    args = p.parse_args()
    if not args.name.isidentifier() or args.name == "demo" or len(args.name) > 80:
        p.error("Use an identifier other than demo")
    pw = getpass.getpass("New password: ")
    if not 12 <= len(pw) <= 256 or pw != getpass.getpass("Confirm password: "):
        p.error("Check length (12-256) and confirmation")
    with engine.begin() as db:
        db.execute(
            users.insert().values(
                id=args.name, role=args.role, data={"hash": PasswordHasher().hash(pw)}
            )
        )
