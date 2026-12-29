FROM ubuntu:24.04 AS toolchain
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    ca-certificates tzdata clang curl git libcurl4-openssl-dev make && rm -rf /var/lib/apt/lists/*
ARG TARGETARCH
RUN set -eu; \
    case "${TARGETARCH:-$(dpkg --print-architecture)}" in \
      arm64) arch=arm64; digest=68a0dd09f4386ee8a39c4120857e015fc94afa1830ca98341bb7a0fb294b2249 ;; \
      amd64) arch=x86_64; digest=0c5e90877eda2a174500dbe02f37b35b0c5e771a7e60919b3eb42cb517fd7e84 ;; \
      *) exit 1 ;; \
    esac; \
    curl --fail --location --retry 3 "https://github.com/anomalyco/blood/releases/download/v0.0.25/blood-0.0.25-linux-$arch.tar.gz" -o /tmp/blood.tar.gz; \
    echo "$digest  /tmp/blood.tar.gz" | sha256sum -c -; \
    mkdir /opt/blood; tar xzf /tmp/blood.tar.gz -C /opt/blood; rm /tmp/blood.tar.gz
ENV PATH="/opt/blood:$PATH" BLOOD_CPU=generic
WORKDIR /src
COPY package.blood package.lock ./
RUN blood --version && blood pkg fetch

FROM toolchain AS verification
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    python3 && rm -rf /var/lib/apt/lists/*

FROM toolchain AS build
COPY src/ ./src/
RUN blood --frozen check && blood --frozen lint && blood --frozen build -o /out-ekg && /out-ekg version

FROM ubuntu:24.04 AS runtime
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    ca-certificates tzdata libcurl4t64 && rm -rf /var/lib/apt/lists/* && mkdir /data && chown 10001:10001 /data
COPY --from=build /out-ekg /usr/local/bin/ekg
COPY LICENSE /usr/share/doc/ekg/LICENSE
COPY licenses /usr/share/doc/ekg/licenses
WORKDIR /data
USER 10001:10001
ENV EKG_HOME=/data/.ekg EKG_LISTEN=0.0.0.0 EKG_DB=/data/ekg.sqlite
EXPOSE 7331 4317
ENTRYPOINT ["ekg"]
CMD ["serve"]
