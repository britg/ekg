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

JOURNEYS := launch short_video lifecycle installer reports status heartbeats error_groups accounts connect_modes private_inbox youtube_moderation
WORKERS := $(if $(EKG_TEST_PORT),1,3)
.PHONY: ci release draft quick $(addprefix journey-,$(JOURNEYS))

ci:
	sh deploy/local.sh ci

release:
	sh deploy/local.sh release

draft:
	sh deploy/draft.sh

quick:
ifneq ($(filter-out $(JOURNEYS),$(ONLY)),)
	$(error Choose ONLY from $(JOURNEYS))
endif
	@set -eu; cache=$$(git rev-parse --absolute-git-dir)/ekg-quick; \
	mkdir -p "$$cache"; mkdir "$$cache/lock" || { echo "Another quick build is using $$cache" >&2; exit 1; }; \
	trap 'rmdir "$$cache/lock"' EXIT; trap 'exit 1' HUP INT TERM; \
	rsync -ac --delete --exclude=/ekg --exclude=/lock/ --include=/site/ --include=/site/install.sh --exclude='/site/*' \
	    src tests skills site package.blood package.lock Makefile "$$cache/"; \
	cd "$$cache"; $(MAKE) dev; \
	$(MAKE) -j$(WORKERS) $(addprefix journey-,$(if $(ONLY),$(ONLY),$(JOURNEYS)))

test: build
	$(MAKE) -j$(WORKERS) $(addprefix journey-,$(JOURNEYS))

test-built:
	$(MAKE) -j$(WORKERS) $(addprefix journey-,$(filter-out installer,$(JOURNEYS)))

$(addprefix journey-,$(JOURNEYS)):
	@set -eu; home=$$(mktemp -d); trap 'rm -rf "$$home"' EXIT; trap 'exit 1' HUP INT TERM; \
	name="$(patsubst journey-%,%,$@)"; \
	port=$${EKG_TEST_PORT:-$$(python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1])')}; \
	if [ -f "tests/$$name.py" ]; then set -- python3 "tests/$$name.py"; else set -- sh "tests/$$name.sh"; fi; \
	env -i PATH="$$PATH" HOME="$$home" TMPDIR="$$home" EKG_TEST_PORT="$$port" EKG_TEST_ARCHIVE="$${EKG_TEST_ARCHIVE:-}" "$$@"

demo: dev
	./ekg demo

.PHONY: site site-assets
BLOOD_WEB_COMMIT := 0cad9e775519704e4b986a0b8c9a15ffa6078bd4
BLOOD_WEB_SHA := ee7a888f44edfa51099a4505876afb41029f27dbbcd28f45e6d875e64fe4b393
site: dev site-assets
	./ekg site
	diff -u skills/ekg/SKILL.md dist/SKILL.md
	diff -ru skills/ekg/references dist/references

site-assets:
	mkdir -p dist
	cp -R site/fonts site/legal site/integrations.svg site/mech.webp site/uncommon-rares.webp site/site.css site/tour.css site/install.sh site/vercel.json dist/
	@if ! echo "$(BLOOD_WEB_SHA)  dist/blood-dom.min.js" | shasum -a 256 -c - >/dev/null 2>&1; then \
		curl -fsSL --retry 3 https://raw.githubusercontent.com/anomalyco/blood-web/$(BLOOD_WEB_COMMIT)/js/blood-dom.min.js -o dist/blood-dom.min.js; \
	fi
	echo "$(BLOOD_WEB_SHA)  dist/blood-dom.min.js" | shasum -a 256 -c -
	cp -R site/gallery dist/
