FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt ./

RUN python -m pip install --no-cache-dir --upgrade pip wheel "setuptools==80.9.0" \
    && python -m pip install --no-cache-dir -r requirements.txt

COPY service/ ./service/

RUN useradd --create-home --user-group theia \
    && chown -R theia:theia /app

USER theia

EXPOSE 8080

CMD ["gunicorn", "--bind=0.0.0.0:8080", "--log-level=info", "service:app"]
