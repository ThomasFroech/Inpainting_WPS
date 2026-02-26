FROM python:3.10

# System dependencies
RUN apt-get update && apt-get install -y \
    libgdal-dev python3-gdal && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV PYTHONUNBUFFERED=1

CMD ["gunicorn", "-b", "0.0.0.0:8000", "app:application"]
