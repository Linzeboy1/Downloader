FROM python:3.13-slim
COPY --from=denoland/deno:bin /deno /usr/local/bin/deno
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir "yt-dlp[default]"
COPY app.py /app.py
ENV HOME=/tmp
CMD ["python", "-u", "/app.py"]
