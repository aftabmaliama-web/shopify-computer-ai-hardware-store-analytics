PYTHON ?= python

.PHONY: calibrate generate validate all clean
calibrate:
	$(PYTHON) src/generate_data/calibrate_reference_data.py

generate:
	$(PYTHON) src/generate_data/generate.py --seed 314159 --customers 30000 --orders 100000

validate:
	$(PYTHON) src/validation/validate.py

all: calibrate generate validate

clean:
	$(PYTHON) src/validation/clean_generated.py
