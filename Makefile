.PHONY: install test ruff pylint lint check validate-demo check-pdf

PYTHON := .venv/bin/python
PIP := .venv/bin/python -m pip
PYTEST := .venv/bin/python -m pytest
PYLINT := env PYLINTHOME=/private/tmp/cv_generator_pylint .venv/bin/python -m pylint
RUFF := .venv/bin/ruff
CVGEN := .venv/bin/cvgen
XELATEX ?= xelatex

install:
	python3 -m venv .venv
	$(PIP) install -e '.[dev]'

test:
	$(PYTEST)

ruff:
	$(RUFF) check --no-cache src tests

pylint:
	$(PYLINT) src/cv_generator tests

lint: ruff pylint

check: test lint validate-demo

validate-demo:
	$(CVGEN) validate-profile data/examples/fictional_profile.yaml
	$(CVGEN) validate-jd-analysis data/examples/fictional_jd_analysis.yaml
	$(CVGEN) validate-plan data/examples/fictional_profile.yaml data/examples/fictional_cv_plan.yaml
	$(CVGEN) validate-plan data/examples/fictional_profile.yaml data/examples/fictional_cv_plan.yaml --bullet-policy config/bullet_policy.yaml
	$(CVGEN) validate-draft-bullets data/examples/fictional_profile.yaml data/examples/fictional_cv_plan.yaml data/examples/fictional_draft_bullets.yaml --bullet-policy config/bullet_policy.yaml
	$(CVGEN) assemble-draft-cv data/examples/fictional_profile.yaml data/examples/fictional_cv_plan.yaml data/examples/fictional_draft_bullets.yaml --bullet-policy config/bullet_policy.yaml --output /private/tmp/cv_generator_fictional_draft_cv.yaml
	$(CVGEN) validate-draft-cv data/examples/fictional_profile.yaml data/examples/fictional_cv_plan.yaml /private/tmp/cv_generator_fictional_draft_cv.yaml --draft-bullets data/examples/fictional_draft_bullets.yaml
	$(CVGEN) render-latex /private/tmp/cv_generator_fictional_draft_cv.yaml --output /private/tmp/cv_generator_fictional_cv.tex
	$(CVGEN) validate-latex /private/tmp/cv_generator_fictional_cv.tex --draft-cv /private/tmp/cv_generator_fictional_draft_cv.yaml
	$(CVGEN) validate-profile data/examples/second_profile.yaml
	$(CVGEN) validate-jd-analysis data/examples/second_jd_analysis.yaml
	$(CVGEN) validate-plan data/examples/second_profile.yaml data/examples/second_cv_plan.yaml --bullet-policy config/bullet_policy.yaml
	$(CVGEN) validate-draft-bullets data/examples/second_profile.yaml data/examples/second_cv_plan.yaml data/examples/second_draft_bullets.yaml --bullet-policy config/bullet_policy.yaml

check-pdf:
	$(CVGEN) assemble-draft-cv data/examples/fictional_profile.yaml data/examples/fictional_cv_plan.yaml data/examples/fictional_draft_bullets.yaml --bullet-policy config/bullet_policy.yaml --output /private/tmp/cv_generator_fictional_draft_cv.yaml
	$(CVGEN) render-latex /private/tmp/cv_generator_fictional_draft_cv.yaml --output /private/tmp/cv_generator_fictional_cv.tex
	$(CVGEN) compile-pdf /private/tmp/cv_generator_fictional_cv.tex --draft-cv /private/tmp/cv_generator_fictional_draft_cv.yaml --xelatex $(XELATEX) --max-pages 2
