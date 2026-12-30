#!/usr/bin/python3
"""Set Zuluru admin password, email and domain to serve

Option:
    --pass=     unless provided, will ask interactively
    --email=    unless provided, will ask interactively
    --domain=   unless provided, will ask interactively
                DEFAULT=www.example.com
"""

import getopt
import os
import re
import subprocess
import sys

from libinithooks import inithooks_cache
from libinithooks.dialog_wrapper import Dialog

DEFAULT_DOMAIN = "www.example.com"
CACHE = "/var/www/zuluru/tmp/cache"
ENV_FILE = "/var/www/zuluru/config/.env"
ADMIN = "/usr/local/share/turnkey-zuluru/admin.php"


def usage(s=None):
    if s:
        print("Error:", s, file=sys.stderr)
    print(f"Syntax: {sys.argv[0]} [options]", file=sys.stderr)
    print(__doc__, file=sys.stderr)
    sys.exit(1)


def main():
    try:
        opts, _ = getopt.gnu_getopt(
            sys.argv[1:], "h", ["help", "pass=", "email=", "domain="])
    except getopt.GetoptError as e:
        usage(e)

    password = os.environ.get("APP_PASS", "")
    email = ""
    domain = ""
    for opt, val in opts:
        if opt in ("-h", "--help"):
            usage()
        elif opt == "--pass":
            password = val
        elif opt == "--email":
            email = val
        elif opt == "--domain":
            domain = val

    dialog = Dialog("TurnKey Linux - First boot configuration")

    if not password:
        password = dialog.get_password(
            "Zuluru password",
            "Enter new password for the Zuluru 'admin' account.")

    if not email:
        email = dialog.get_email(
            "Zuluru email",
            "Enter email address for the Zuluru 'admin' account.",
            "admin@example.com")
    # the dialog library accepts only well formed emails, the command line not
    if not re.fullmatch(r"[^\s\"\\$]+@[^\s\"\\$]+", email):
        usage("invalid email")
    inithooks_cache.write("APP_EMAIL", email)

    if not domain:
        domain = dialog.get_input(
            "Zuluru domain",
            "Enter the domain to serve Zuluru.",
            DEFAULT_DOMAIN)
    if domain == "DEFAULT":
        domain = DEFAULT_DOMAIN
    if not re.fullmatch(r"[A-Za-z0-9.-]+(:[0-9]+)?", domain):
        usage("invalid domain")
    inithooks_cache.write("APP_DOMAIN", domain)

    url = f"https://{domain}"
    subprocess.run(["systemctl", "start", "mariadb"], check=True)
    subprocess.run(
        ["php", ADMIN],
        env={**os.environ, "ZULURU_PASS": password, "ZULURU_MAIL": email,
             "ZULURU_URL": url},
        check=True)

    with open(ENV_FILE) as fob:
        content = fob.read()
    content = re.sub(r"(?m)^export SITE_BASE_URL=.*$",
                     f'export SITE_BASE_URL="{url}"', content)
    content = re.sub(r"(?m)^export EMAIL_FROM=.*$",
                     f'export EMAIL_FROM="{email}"', content)
    with open(ENV_FILE, "w") as fob:
        fob.write(content)
    # settings kept in the cache
    subprocess.run(["find", CACHE, "-type", "f", "-delete"], check=True)


if __name__ == "__main__":
    main()
