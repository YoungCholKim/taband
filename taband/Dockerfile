# TaBand server image. Build with Demucs:  docker build --build-arg WITH_DEMUCS=1 -t taband .
FROM python:3.12-slim
ARG WITH_DEMUCS=0
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg libsndfile1 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements-web.txt .
RUN pip install --no-cache-dir -r requirements-web.txt \
 && if [ "$WITH_DEMUCS" = "1" ]; then pip install --no-cache-dir torch torchaudio --index-url https://download.pytorch.org/whl/cpu && pip install --no-cache-dir demucs; fi
COPY . .
ENV TABAND_DATA=/data
VOLUME /data
EXPOSE 8000
CMD ["python", "serve.py", "--host", "0.0.0.0", "--port", "8000"]
