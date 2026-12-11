# TaBand server image. With the AI engines (Demucs, Beat This!, Basic Pitch, tuttut):
#   docker build --build-arg WITH_AI=1 -t taband .
FROM python:3.12-slim
ARG WITH_AI=0
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg libsndfile1 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements-web.txt .
COPY install_engines.py .
RUN pip install --no-cache-dir -r requirements-web.txt \
 && if [ "$WITH_AI" = "1" ]; then pip install --no-cache-dir torch torchaudio --index-url https://download.pytorch.org/whl/cpu && PIP_NO_CACHE_DIR=1 python install_engines.py; fi
COPY . .
ENV TABAND_DATA=/data
VOLUME /data
EXPOSE 8000
CMD ["python", "serve.py", "--host", "0.0.0.0", "--port", "8000"]
