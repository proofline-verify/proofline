# Proofline with every required tool: clang, cbmc, z3-solver, pycparser.
#   docker build -t proofline .
#   cd your-repo && docker run --rm --network none -v "$PWD:/repo:ro" proofline check --base main --head HEAD
# --network none: the code under analysis is compiled and run inside the container; it needs no network.
ARG BASE=ubuntu:24.04
FROM ${BASE}
ENV DEBIAN_FRONTEND=noninteractive PIP_DISABLE_PIP_VERSION_CHECK=1
RUN apt-get update -q \
 && apt-get install -y -q --no-install-recommends git clang cbmc gcc libc6-dev python3 python3-venv \
      llvm libclang-rt-18-dev ca-certificates \
 && rm -rf /var/lib/apt/lists/* \
 && git config --system --add safe.directory '*'
COPY pyproject.toml README.md LICENSE /src/
COPY mcdc /src/mcdc
RUN python3 -m venv /opt/proofline && /opt/proofline/bin/pip install -q /src && rm -rf /root/.cache
ENV PATH=/opt/proofline/bin:$PATH
WORKDIR /repo
ENTRYPOINT ["proofline"]
CMD ["--help"]
