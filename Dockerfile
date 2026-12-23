FROM python:3.12-slim

# libgl1 and libglib2.0-0 are needed by OpenCV inside the MinerU venv
RUN apt-get update && apt-get install -y --no-install-recommends git openssh-client libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/* \
    && git config --global --add safe.directory '*'

WORKDIR /app

# Install dependencies only (cached unless pyproject.toml changes)
COPY pyproject.toml .
RUN --mount=type=cache,target=/root/.cache/pip \
    python3 -c "import tomllib,pathlib;d=tomllib.loads(pathlib.Path('pyproject.toml').read_text());pathlib.Path('_deps.txt').write_text('\n'.join(d['project']['dependencies']))" \
    && pip install -r _deps.txt \
    && rm _deps.txt

# MinerU (PDF parsing, including OCR of scanned pages) runs in its own venv,
# called as a subprocess by src/voitta/services/parsers/pdf_parser.py.
# Pinned to 3.0.9, the last MinerU release under AGPL-3.0 (later releases use
# the MinerU Open Source License). CPU torch keeps the image smaller; models
# download on the first PDF parse into the Hugging Face cache volume.
# six: MinerU's OCR code imports it without declaring it (only arrives
# transitively, e.g. via python-dateutil, and not in every resolution).
# torch pinned: 2.16 refuses MinerU's legacy (non-zip) OCR checkpoints under
# weights_only=True, so every PDF fails to parse.
RUN --mount=type=cache,target=/root/.cache/pip \
    python3 -m venv /app/.mineru-venv \
    && /app/.mineru-venv/bin/pip install --index-url https://download.pytorch.org/whl/cpu torch==2.15.0 torchvision==0.29.2 \
    && /app/.mineru-venv/bin/pip install "mineru[pipeline]==3.0.9" six \
    && /app/.mineru-venv/bin/python -c "from mineru.cli.common import do_parse, read_fn; import mineru.model.utils.tools.infer.predict_det"
COPY scripts/mineru_parse.py scripts/

# Copy source and install package (fast — deps already cached)
COPY src/ src/
COPY static/ static/
COPY entrypoint.sh .
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --no-deps .

EXPOSE 8000

ENTRYPOINT ["/app/entrypoint.sh"]
CMD ["python3", "-m", "uvicorn", "src.voitta.main:app", "--host", "0.0.0.0", "--port", "8000"]
