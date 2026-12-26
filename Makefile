.PHONY: setup update start sync doctor check version hide-clutter test

setup:
	./bin/swg-infinity setup

update:
	./bin/swg-infinity update

start:
	./bin/swg-infinity start

sync:
	./bin/swg-infinity sync

doctor:
	./bin/swg-infinity doctor

check:
	./bin/swg-infinity check

version:
	./bin/swg-infinity version

hide-clutter:
	./bin/swg-infinity hide-clutter

test:
	./tests/run.sh
	python3 tests/proxy_loopback.py
	python3 tests/check_docs.py
