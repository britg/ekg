BLOOD ?= $(if $(wildcard $(HOME)/.blood/bin/blood),$(HOME)/.blood/bin/blood,blood)
export BLOOD_CC ?= $(if $(wildcard /usr/bin/clang),/usr/bin/clang,clang)

.PHONY: build dev test check demo

build:
	$(BLOOD) build -o ./ekg

dev:
	$(BLOOD) build --dev -o ./ekg

check:
	$(BLOOD) check
	$(BLOOD) lint

test:
	$(BLOOD) test

demo: dev
	./ekg demo
