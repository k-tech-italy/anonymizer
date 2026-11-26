FROM python:3.12-slim-bookworm
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 OMP_THREAD_LIMIT=1 TESSDATA_PREFIX=/usr/share/tesseract-ocr/5/tessdata
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr-ita tesseract-ocr-eng fonts-dejavu-core && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py documents.py detector.py recovery.py ./
COPY VERSION LICENSE ./
COPY templates ./templates
COPY static ./static
USER 65534:65534
EXPOSE 8080
CMD ["waitress-serve", "--listen=0.0.0.0:8080", "--threads=2", "--max-request-body-size=40000000", "--inbuf-overflow=40000000", "app:app"]
