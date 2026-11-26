FROM ghcr.io/home-assistant/aarch64-base-python:3.13-alpine3.24

COPY rootfs/ /
WORKDIR /app

RUN pip3 install --no-cache-dir -r /app/requirements.txt
