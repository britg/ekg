ARG COMPILER=ekg-verify:arm64
FROM --platform=$BUILDPLATFORM $COMPILER AS compiler
FROM ubuntu:24.04
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    ca-certificates tzdata clang curl git libcurl4-openssl-dev make && rm -rf /var/lib/apt/lists/*
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    python3 && rm -rf /var/lib/apt/lists/*
COPY --from=compiler /opt/blood /opt/blood
# Both targets use the same pinned package sources.
COPY --from=compiler /root/.cache/blood/v1/pkgs /root/.cache/blood/v1/pkgs
COPY --from=compiler /lib/aarch64-linux-gnu/ld-linux-aarch64.so.1 /lib/
COPY --from=compiler /lib/aarch64-linux-gnu/ /lib/aarch64-linux-gnu/
COPY --from=compiler /lib/llvm-18/lib/libLLVM.so.1 /opt/arm64-llvm.so
ENV BLOOD_LIBLLVM=/opt/arm64-llvm.so
ENV PATH="/opt/blood:$PATH" BLOOD_CPU=generic
WORKDIR /src
RUN blood --version && clang --version
