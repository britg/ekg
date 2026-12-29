BLOOD ?= $(if $(wildcard $(HOME)/.blood/bin/blood),$(HOME)/.blood/bin/blood,blood)
export BLOOD_CC ?= $(if $(wildcard /usr/bin/clang),/usr/bin/clang,clang)

.PHONY: build dev test test-built check demo

build:
	$(BLOOD) build -o ./ekg

dev:
	$(BLOOD) build --dev -o ./ekg

check:
	$(BLOOD) check
	$(BLOOD) lint

test: build
	$(MAKE) test-built
	sh tests/installer.sh

test-built:
	@set -eu; home=$$(mktemp -d); trap 'rm -rf "$$home"' EXIT; trap 'exit 1' HUP INT TERM; \
	port=$${EKG_TEST_PORT:-$$(env -i PATH="$$PATH" HOME="$$home" TMPDIR="$$home" python3 -c \
		'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1])')}; \
	for journey in lifecycle status heartbeats reports error_groups; do \
		env -i PATH="$$PATH" HOME="$$home" TMPDIR="$$home" EKG_TEST_PORT="$$port" sh tests/$$journey.sh; \
	done; \
	env -i PATH="$$PATH" HOME="$$home" TMPDIR="$$home" EKG_TEST_PORT="$$port" python3 tests/launch.py

demo: dev
	./ekg demo

.PHONY: site site-assets
BLOOD_WEB_COMMIT := 0cad9e775519704e4b986a0b8c9a15ffa6078bd4
BLOOD_WEB_SHA := ee7a888f44edfa51099a4505876afb41029f27dbbcd28f45e6d875e64fe4b393
MARKET_SHA := 54963524bdc6fda8a349ced8bcbff1ca6e9765f00c4023e0f5b417eddaaa1d12
site: dev site-assets
	./ekg site
	diff -u skills/ekg/SKILL.md dist/SKILL.md

site-assets:
	mkdir -p dist
	cp -R site/fonts site/legal site/mech.webp site/site.css site/tour.css site/install.sh site/vercel.json dist/
	@if ! echo "$(MARKET_SHA)  dist/market.webp" | shasum -a 256 -c - >/dev/null 2>&1; then \
		curl -fsSL --retry 3 https://uncommonrares.com/presskit/previews/uncommon-rares-02-market-daily.webp -o dist/market.webp; \
	fi
	echo "$(MARKET_SHA)  dist/market.webp" | shasum -a 256 -c -
	@if ! echo "$(BLOOD_WEB_SHA)  dist/blood-dom.min.js" | shasum -a 256 -c - >/dev/null 2>&1; then \
		curl -fsSL --retry 3 https://raw.githubusercontent.com/anomalyco/blood-web/$(BLOOD_WEB_COMMIT)/js/blood-dom.min.js -o dist/blood-dom.min.js; \
	fi
	echo "$(BLOOD_WEB_SHA)  dist/blood-dom.min.js" | shasum -a 256 -c -
