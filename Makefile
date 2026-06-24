.PHONY: test demo

test:
	@PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3 -B -m unittest discover -s tests -v

demo:
	@PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3 -B -m hermes_cognitive_kernel.cli --demo
