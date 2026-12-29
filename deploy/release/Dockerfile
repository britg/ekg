# syntax=docker/dockerfile:1
# BuildKit selects one archive for the target platform and checks it before use.
FROM scratch AS download-amd64
ADD --checksum=sha256:eff58ee6c68e153f168d1da60e28f98b8585f10544379d144ee51cce7214aca5 \
    https://github.com/britg/ekg/releases/download/v0.17.0/ekg-linux-x86_64.tar.gz /ekg.tar.gz

FROM scratch AS download-arm64
ADD --checksum=sha256:c69f20d68cbbd25e0b7321ab79f09b501a53e3df1883e4948f49e4416d48f455 \
    https://github.com/britg/ekg/releases/download/v0.17.0/ekg-linux-arm64.tar.gz /ekg.tar.gz

FROM download-${TARGETARCH} AS archive

FROM ubuntu:24.04@sha256:541f4bc68ba6724c7bbf055e3f8e9fd1be134f690a5521a22e7904249ed82f09
LABEL org.opencontainers.image.source="https://github.com/britg/ekg" \
      org.opencontainers.image.version="0.17.0" \
      org.opencontainers.image.licenses="MIT"
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    ca-certificates tzdata libcurl4t64 && rm -rf /var/lib/apt/lists/* \
    && install -d -m 0700 -o 10001 -g 10001 /data
RUN --mount=type=bind,from=archive,target=/package \
    mkdir -p /usr/share/doc/ekg \
    && tar --no-same-owner -xzf /package/ekg.tar.gz -C /usr/local/bin ekg \
    && tar --no-same-owner -xzf /package/ekg.tar.gz -C /usr/share/doc/ekg LICENSE licenses \
    && chmod 0755 /usr/local/bin/ekg
WORKDIR /data
USER 10001:10001
ENV EKG_HOME=/data/.ekg EKG_LISTEN=0.0.0.0 EKG_DB=/data/ekg.sqlite
RUN ekg version
HEALTHCHECK --interval=30s --timeout=6s --start-period=10s --retries=3 \
    CMD ["ekg", "probe", "http://127.0.0.1:7331/healthz"]
EXPOSE 7331 4317
ENTRYPOINT ["ekg"]
CMD ["start"]
