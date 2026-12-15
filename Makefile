.PHONY: setup update start sync doctor check test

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

test:
	./tests/run.sh
