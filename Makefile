.PHONY: test test-python test-terraform forecast-sample fmt

test: test-python test-terraform

test-python:
	python3 -m unittest discover -s tests -v

forecast-sample:
	python3 -m quota_forecast.forecast samples/usage.csv 2000 || true

fmt:
	terraform fmt -recursive terraform

test-terraform:
	terraform -chdir=terraform/environments/dev init -backend=false -input=false
	terraform -chdir=terraform/environments/dev validate
	terraform -chdir=terraform/environments/dev test
