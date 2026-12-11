# CarbonX app image. Research prototype: no authentication, see docs/CALCULATOR.md and the README before exposing it.
FROM python:3.13-slim
WORKDIR /app
COPY pyproject.toml requirements.lock alembic.ini ./
COPY src ./src
COPY db ./db
COPY scripts ./scripts
COPY data ./data
RUN pip install --no-cache-dir -c requirements.lock -e .
RUN useradd --create-home carbonx && chown -R carbonx /app
USER carbonx
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/health', timeout=4)"
CMD ["uvicorn", "carbonx.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
