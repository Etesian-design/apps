# What tests/local.sh runs in: the workflow's Python, a JDK (keytool, jarsigner, apksigner) and unzip.
FROM python:3.12-slim
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends default-jdk-headless unzip git curl && rm -rf /var/lib/apt/lists/*
