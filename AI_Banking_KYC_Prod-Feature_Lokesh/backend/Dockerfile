FROM python:3.10-slim

WORKDIR /app

# Install tesseract and build deps for better compatibility
RUN apt-get update \
	&& apt-get install -y --no-install-recommends \
	   tesseract-ocr \
	   tesseract-ocr-eng \
	   libtesseract-dev \
	   libleptonica-dev \
	   pkg-config \
	   poppler-utils \
	&& rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN apt-get update && apt-get install -y ca-certificates
RUN pip install --no-cache-dir --trusted-host pypi.org --trusted-host files.pythonhosted.org -r requirements.txt

COPY app ./app

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
