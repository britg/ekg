"""Export a committed revision to a new directory for an explicitly configured build."""

import argparse
import os
from pathlib import Path
import re
import subprocess


def origin(name):
    value = os.environ.get(name, "")
    label = r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?"
    if len(value) > len("https://") + 253 or not re.fullmatch(
        rf"https://(?:{label}\.)+[a-zA-Z]{{2,63}}", value
    ):
        raise SystemExit(f"{name} must be https:// followed by a DNS hostname only")
    return value.lower()


def replace_once(path, before, after):
    text = path.read_text(encoding="utf-8")
    if text.count(before) != 1:
        raise SystemExit(f"Expected one configuration point in {path.name}")
    path.write_text(text.replace(before, after), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--revision", default="HEAD")
    args = parser.parse_args()
    site = origin("EKG_SITE_ORIGIN")
    connect = origin("EKG_CONNECT_ORIGIN")
    login = origin("EKG_LOGIN_ORIGIN") if "EKG_LOGIN_ORIGIN" in os.environ else ""
    modes = os.environ.get("EKG_CONNECT_DEFAULT_MODES")
    if modes is not None and modes != "none":
        choices = modes.split()
        if not choices or not all(re.fullmatch(r"(youtube|instagram|tiktok|x):(read|publish)", m)
                                  for m in choices):
            raise SystemExit("EKG_CONNECT_DEFAULT_MODES must be none or a list of network:mode pairs")
        modes = " ".join(dict.fromkeys(choices))
    code = os.environ.get("EKG_BROWSER_CODE")
    browser = ""
    if code is not None or "EKG_BROWSER_ORIGIN" in os.environ:
        browser = origin("EKG_BROWSER_ORIGIN")
        if not re.fullmatch(r"[A-Za-z0-9_.-]{1,23}", code or "") or code in (".", ".."):
            raise SystemExit("EKG_BROWSER_CODE must be a public browser site code")

    root = Path(__file__).resolve().parents[1]
    dest = args.destination.resolve()
    if dest.is_relative_to(root) or dest.exists():
        parser.error("Choose a new directory outside the checkout")
    archive = subprocess.check_output(["git", "archive", "--format=tar", args.revision], cwd=root)
    dest.mkdir(mode=0o700)
    subprocess.run(["tar", "xf", "-"], cwd=dest, input=archive, check=True)

    website = dest / "src/site/site.blood"
    replace_once(website, "priv const SITE: str = REPO", f'priv const SITE: str = "{site}"')
    if login:
        replace_once(website, 'priv const LOGIN_ORIGIN: str = ""',
                     f'priv const LOGIN_ORIGIN: str = "{login}"')
    if browser:
        replace_once(dest / "src/site/site_analytics.blood", 'priv const BROWSER_SCRIPT: str = ""',
                     f'priv const BROWSER_SCRIPT: str = "{browser}/b/{code}/v1.js"')
        replace_once(dest / "site/vercel.json", "script-src 'self';",
                     f"script-src 'self' {browser}; connect-src {browser};")
    pairing = dest / "src/social/oauth/pairing.blood"
    if pairing.exists():
        replace_once(pairing, 'priv const CONNECT_ORIGIN:str=""',
                     f'priv const CONNECT_ORIGIN:str="{connect}"')
        if modes is not None:
            replace_once(pairing, 'priv const CONNECT_DEFAULT_MODES:str=""',
                         f'priv const CONNECT_DEFAULT_MODES:str="{modes}"')

    repo = "https://github.com/britg/ekg"
    skill = dest / "skills/ekg/SKILL.md"
    replace_once(skill, f"{repo}/releases/latest/download/install.sh", f"{site}/install.sh")
    replace_once(skill, f"{repo}/blob/main/docs/accounts.md", f"{site}/integrations")
    replace_once(skill, f"{repo}/blob/main/docs/setup.md#connect-an-agent", f"{site}/mcp")
    (dest / ".site-origin").write_text(site + "\n", encoding="ascii")


if __name__ == "__main__":
    main()
