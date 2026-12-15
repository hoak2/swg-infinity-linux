.PHONY: setup update start doctor check test

setup:
	./bin/swg-infinity setup

update:
	./bin/swg-infinity update

start:
	./bin/swg-infinity start

doctor:
	./bin/swg-infinity doctor

check:
	./bin/swg-infinity check

test:
	./tests/run.sh
