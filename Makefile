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
	port=$${EKG_TEST_PORT:-}; \
	if [ -z "$$port" ]; then \
		port=$$(printf '%s\n' \
			'import random, socket' \
			'rng = random.SystemRandom()' \
			'for _ in range(256):' \
			'    p = rng.randrange(20000, 49000)' \
			'    try:' \
			'        with socket.socket() as a, socket.socket() as b, socket.socket() as c:' \
			'            a.bind(("127.0.0.1", p))' \
			'            b.bind(("127.0.0.1", p + 1))' \
			'            c.bind(("127.0.0.1", p + 10))' \
			'        print(p)' \
			'        break' \
			'    except OSError:' \
			'        pass' \
			'else:' \
			'    raise SystemExit("no available loopback port")' \
		| env -i PATH="$$PATH" HOME="$$home" TMPDIR="$$home" python3 -); \
	fi; \
	for journey in lifecycle status heartbeats reports; do \
		env -i PATH="$$PATH" HOME="$$home" TMPDIR="$$home" EKG_TEST_PORT="$$port" sh tests/$$journey.sh; \
	done; \
	env -i PATH="$$PATH" HOME="$$home" TMPDIR="$$home" EKG_TEST_PORT="$$port" python3 tests/launch.py

demo: dev
	./ekg demo

.PHONY: site site-assets
BLOOD_WEB_COMMIT := 0cad9e775519704e4b986a0b8c9a15ffa6078bd4
BLOOD_WEB_SHA := ee7a888f44edfa51099a4505876afb41029f27dbbcd28f45e6d875e64fe4b393
site: dev site-assets
	./ekg site
	diff -u skills/ekg/SKILL.md dist/SKILL.md

site-assets:
	mkdir -p dist
	cp -R site/fonts site/legal site/heart.webp site/site.css site/tour.css site/install.sh site/vercel.json dist/
	@if ! echo "$(BLOOD_WEB_SHA)  dist/blood-dom.min.js" | shasum -a 256 -c - >/dev/null 2>&1; then \
		curl -fsSL --retry 3 https://raw.githubusercontent.com/anomalyco/blood-web/$(BLOOD_WEB_COMMIT)/js/blood-dom.min.js -o dist/blood-dom.min.js; \
	fi
	echo "$(BLOOD_WEB_SHA)  dist/blood-dom.min.js" | shasum -a 256 -c -
