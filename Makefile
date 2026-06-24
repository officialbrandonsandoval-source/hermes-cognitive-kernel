.PHONY: test demo visual-demo

PYTHON ?= python3.11

test:
	@PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src $(PYTHON) -B -m unittest discover -s tests -v

demo:
	@PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src $(PYTHON) -B -m hermes_cognitive_kernel.cli --demo

visual-demo:
	@PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src $(PYTHON) -B -m hermes_cognitive_kernel.cli --demo --persistence-summary --visual-demo --demo-mode advanced --demo-duration 60
