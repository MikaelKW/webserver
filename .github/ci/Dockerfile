# Build and test environment for the CI workflow (.github/workflows/ci.yml).
#
# BASE is the distribution image, for example ubuntu:24.04 or debian:13.
# PYTHON is the interpreter package to install: python3, python2 (Ubuntu
# 22.04) or none, for a system without Python.
ARG BASE=ubuntu:24.04
FROM ${BASE}
ARG PYTHON=python3
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       build-essential autoconf automake libtool libtool-bin gettext autopoint \
       pkg-config libssl-dev libpam0g-dev libldap-dev php-cgi ca-certificates \
    && if [ "$PYTHON" != none ]; then \
         apt-get install -y --no-install-recommends "$PYTHON"; fi \
    && (apt-get install -y --no-install-recommends libpcre3-dev \
        || echo "libpcre3-dev is not available: using the bundled PCRE") \
    && rm -rf /var/lib/apt/lists/*
# The QA suite runs as an unprivileged user
RUN (id -u 1000 >/dev/null 2>&1 && userdel -r "$(id -nu 1000)" || true) \
    && useradd -m -u 1000 builder
USER builder
WORKDIR /home/builder
