PY ?= python

doctor:
	$(PY) -m siftlock doctor

simulate:
	$(PY) -m siftlock simulate

test:
	$(PY) -m unittest discover -s tests -q

examples:
	$(PY) scripts/run_examples.py

gates:
	$(PY) scripts/verify_all.py --fast

verify:
	$(PY) scripts/verify_all.py

claims:
	$(PY) tools/bump_claims.py

serve:
	$(PY) -m siftlock serve --port 8080

.PHONY: doctor simulate test examples gates verify claims serve
