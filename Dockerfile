FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /srv/socrate

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY contracts/ contracts/
COPY engine/ engine/
COPY gateway/ gateway/
COPY app/ app/
COPY prompts/ prompts/

RUN useradd --create-home socrate
USER socrate

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"

CMD ["uvicorn", "gateway.main:app", "--host", "0.0.0.0", "--port", "8000"]
