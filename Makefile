PYTHON ?= python3

.PHONY: all check
all:
	$(PYTHON) tools/build.py
check:
	$(PYTHON) tools/build.py --check

.PHONY: lab
lab:
	$(PYTHON) tools/lab.py

.PHONY: web
web:
	$(PYTHON) tools/build.py --web --check
