# What package-windows.sh builds the Windows rules in: the same Debian as the Linux ones, with the
# compiler that makes Windows programs.
FROM docker.io/library/node:22
RUN apt-get update \
 && apt-get install -y --no-install-recommends g++-mingw-w64-x86-64-posix \
 && rm -rf /var/lib/apt/lists/*
