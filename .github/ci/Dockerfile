# Build and test environment for the CI workflow (.github/workflows/ci.yml).
#
# BASE is the distribution image, for example ubuntu:24.04 or debian:13.
# PACKAGES are the extra packages to install: the Python 3 interpreter that
# the build and the QA suite need, python2 for cherokee-admin, and the PCRE
# library (libpcre2-dev or libpcre3-dev; without one, the bundled PCRE is
# used). zlib, Brotli and Zstandard are installed for the encoders;
# zlib older than 1.2.12 (Ubuntu 22.04) needs configure --without-zlib.
ARG BASE=ubuntu:24.04
FROM ${BASE}
ARG PACKAGES="python3 libpcre2-dev"
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       build-essential autoconf automake libtool libtool-bin gettext autopoint \
       pkg-config libssl-dev libpam0g-dev libldap-dev php-cgi ca-certificates \
       zlib1g-dev libbrotli-dev libzstd-dev \
       openssl $PACKAGES \
    && rm -rf /var/lib/apt/lists/*
# The QA suite runs as an unprivileged user
RUN (id -u 1000 >/dev/null 2>&1 && userdel -r "$(id -nu 1000)" || true) \
    && useradd -m -u 1000 builder
USER builder
WORKDIR /home/builder
