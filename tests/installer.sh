#!/bin/sh
# Exercise the release installer against a local fixture, including corrupt and incomplete archives.
set -eu
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
trap 'exit 1' HUP INT TERM
mkdir -p "$tmp/mock" "$tmp/snapshot"
export EKG_INSTALL_DIR="$tmp/bin with spaces"
export FIXTURE_DIR="$tmp/snapshot"
export PATH="$tmp/mock:$PATH"
cat > "$tmp/mock/curl" <<'MOCK'
#!/bin/sh
set -eu
while [ "$1" != '-o' ]; do shift; done
case "$3" in
    https://github.com/britg/ekg/releases/download/v*/SHA256SUMS|https://github.com/britg/ekg/releases/download/v*/ekg-*.tar.gz)
        cp "$FIXTURE_DIR/${3##*/}" "$2" ;;
    *) exit 1 ;;
esac
MOCK
chmod +x "$tmp/mock/curl"
case "$(uname -s)/$(uname -m)" in
    Darwin/*) platform=macos-arm64 ;;
    Linux/aarch64|Linux/arm64) platform=linux-arm64 ;;
    Linux/*) platform=linux-x86_64 ;;
esac
name="ekg-$platform.tar.gz"
if [ -n "${EKG_TEST_ARCHIVE:-}" ]; then cp "$EKG_TEST_ARCHIVE" "$FIXTURE_DIR/$name"
else tar czf "$FIXTURE_DIR/$name" ekg skills/ekg
fi
tar xzf "$FIXTURE_DIR/$name" -C "$tmp" skills/ekg
diff -ru skills/ekg "$tmp/skills/ekg"
(
    cd "$FIXTURE_DIR"
    if command -v sha256sum >/dev/null; then sha256sum "$name"
    else shasum -a 256 "$name"
    fi > SHA256SUMS
)
sh site/install.sh
cmp ./ekg "$EKG_INSTALL_DIR/ekg"
printf 'damaged' >> "$FIXTURE_DIR/$name"
if sh site/install.sh; then echo 'Installed a damaged archive' >&2; exit 1; fi
cmp ./ekg "$EKG_INSTALL_DIR/ekg"
echo 'no checksum' > "$FIXTURE_DIR/SHA256SUMS"
if sh site/install.sh; then echo 'Installed without a checksum' >&2; exit 1; fi
cmp ./ekg "$EKG_INSTALL_DIR/ekg"
origin=''
if [ -f .site-origin ]; then origin=$(cat .site-origin); fi
# Generate the landing page from the freshly installed binary, away from any existing dist.
(
    cd "$tmp"
    HOME="$tmp" "$EKG_INSTALL_DIR/ekg" site
    HOME="$tmp" "$EKG_INSTALL_DIR/ekg" skill > installed-skill.md
    cmp installed-skill.md dist/SKILL.md
    HOME="$tmp" "$EKG_INSTALL_DIR/ekg" skill --list --json > guides-list.json
    cmp guides-list.json dist/guides.json
    HOME="$tmp" python3 - "$EKG_INSTALL_DIR/ekg" "$origin" <<'PYTHON'
import json, subprocess, sys
from pathlib import Path

binary, origin = sys.argv[1:]
index = json.loads(Path("guides-list.json").read_text())
assert index["default_guide"] == origin + "/SKILL.md"
assert "ekg " + index["version"] == subprocess.check_output([binary, "version"], text=True).strip()
skill = Path("installed-skill.md").read_text()
manual = Path("dist/mcp.html").read_text()
topics = [entry["topic"] for entry in index["topics"]]
assert topics and sorted(topics) == sorted(p.stem for p in Path("skills/ekg/references").glob("*.md"))
for entry in index["topics"]:
    path = entry["packaged_path"]
    assert entry["url"] == f"{origin}/{path}"
    assert f"]({path})" in skill and f'href="/{path}"' in manual and entry["mcp_uri"] in manual
    assert subprocess.check_output([binary, "skill", entry["topic"]]) == Path("dist", path).read_bytes()
PYTHON
    first_prompt=$(grep -m 1 'data-bw-copy=' dist/index.html)
    repo=https://github.com/britg/ekg
    if [ -n "$origin" ]; then
        skill="$origin/SKILL.md"
        installer="$origin/install.sh"
        providers="$origin/integrations"
        mcp="$origin/mcp"
        grep -qF "Sitemap: $origin/sitemap.xml" dist/robots.txt
        grep -qF "<loc>$origin/demo/trace</loc>" dist/sitemap.xml
    else
        skill=https://raw.githubusercontent.com/britg/ekg/main/skills/ekg/SKILL.md
        installer="$repo/releases/latest/download/install.sh"
        providers="$repo/blob/main/docs/accounts.md"
        mcp="$repo/blob/main/docs/setup.md#connect-an-agent"
        test ! -e dist/sitemap.xml
        if grep -qF 'Sitemap:' dist/robots.txt; then exit 1; fi
        if grep -qiF '>Log in' dist/index.html; then exit 1; fi
    fi
    printf '%s\n' "$first_prompt" | grep -qF "data-bw-copy=\"Set up ekg for my project using $skill"
    grep -qF "use the setup guide at $skill" dist/demo/trace.html
    for page in dist/index.html dist/docs.html; do
        grep -qF "data-bw-copy=\"curl -fsSL $installer | sh" "$page"
    done
    grep -qF "[install.sh]($installer)" installed-skill.md
    grep -qF "[provider details]($providers)" installed-skill.md
    grep -qF "[tool reference]($mcp)" installed-skill.md
    grep -qF "rel=\"canonical\" href=\"$origin/\"" dist/index.html
    grep -qF "rel=\"canonical\" href=\"$origin/demo/trace\"" dist/demo/trace.html
    grep -qF "property=\"og:image\" content=\"$origin/mech.webp\"" dist/docs.html
    grep -qF "[OpenAPI 3.1]($origin/openapi.json)" dist/llms.txt
    grep -qF 'mcp --profile setup' dist/mcp.html
    grep -qF 'ekg_setup_status' dist/mcp.html
    grep -qF "[Workflow guides]($origin/guides.json)" dist/llms.txt
    grep -qF 'href="/install.sh"' dist/docs.html
    grep -qF 'https://github.com/britg/ekg/releases/latest' dist/docs.html
    grep -qF 'href="/demo/trace"' dist/demo.html
    grep -qF 'Uncommon Rares' dist/demo.html
    grep -qF 'Fictional data' dist/demo.html
    for channel in X 'YouTube Shorts' 'Instagram Reels' TikTok; do
        grep -qF ">$channel</strong>" dist/demo/publishing.html
        grep -qF ">$channel</strong>" dist/demo/impact.html
    done
    grep -qF 'steam_click' dist/demo/impact.html
    grep -qF 'GET /api/market/preview' dist/demo/trace.html
    grep -qF 'Steam playtest' dist/demo/inbox.html
    grep -qF '504 Gateway Timeout' dist/demo/inbox.html
    grep -qF 'href="/demo/trace#market-trace"' dist/demo/inbox.html
    grep -qF 'id="market-trace"' dist/demo/trace.html
    grep -qF 'items:byId' dist/demo/trace.html
)
cmp "$tmp/skills/ekg/SKILL.md" "$tmp/dist/SKILL.md"
diff -ru "$tmp/skills/ekg/references" "$tmp/dist/references"
echo 'Installer and published setup verified'
