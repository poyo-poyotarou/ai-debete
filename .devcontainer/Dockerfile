FROM mcr.microsoft.com/devcontainers/python:1-3.11-bookworm

RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    chromium xvfb x11vnc novnc websockify \
    fonts-noto-cjk fonts-liberation \
    && rm -rf /var/lib/apt/lists/*

ENV PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1
