VENV := .venv
PYTHON := $(VENV)/bin/python3
PIP := $(VENV)/bin/pip3

-include .env

.PHONY: install mineru-install run docker-build docker-up docker-down

install:
	python3 -m venv $(VENV)
	$(PIP) install -e ".[dev]"

# PDF parsing: MinerU in its own venv (see README, PDF parsing)
# MinerU 3.0.9 needs Python 3.10-3.13; override with MINERU_PYTHON=python3.x
MINERU_PYTHON ?= python3.12
mineru-install:
	$(MINERU_PYTHON) -m venv .mineru-venv
	.mineru-venv/bin/pip install "mineru[pipeline]==3.0.9" six torch==2.15.0 torchvision==0.29.2

run:
	$(PYTHON) -m uvicorn src.voitta.main:app --reload --host 0.0.0.0

docker-build:
	docker compose build

docker-up:
	mkdir -p $(VOITTA_ROOT_PATH)/qdrant $(VOITTA_ROOT_PATH)/fs
	touch $(VOITTA_ROOT_PATH)/voitta.db
	docker compose up -d

docker-down:
	docker compose down
