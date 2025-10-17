FROM nvidia/cuda:12.6.3-devel-ubuntu24.04
LABEL org.iqt.name="snowglobe"

# Base deps
RUN apt update && apt install -y \
    python3 python3-pip python3-venv \
    emacs less tree wget \
    cmake git ninja-build \
  && rm -rf /var/lib/apt/lists/*

# User account (no hardcoded GID to avoid collisions)
ARG username=snowglobe
ARG groupname=$username
ARG uid=1000

# Remove ubuntu only if it exists
RUN if id ubuntu >/dev/null 2>&1; then deluser --remove-home ubuntu; fi \
 && groupadd "${groupname}" \
 && useradd --uid "${uid}" --gid "${groupname}" --create-home --shell /bin/bash "${username}"

WORKDIR /home/$username
USER $username

# GPU support argument
ARG ENABLE_GPU=false

# Install project
COPY --chown=$uid:$groupname . /home/$username
RUN python3 -m venv /home/$username/.venv
ENV PATH=/home/$username/.venv/bin:$PATH
RUN pip install --upgrade pip \
 && pip install cmake \
 && if [ "$ENABLE_GPU" = "true" ]; then \
      CMAKE_ARGS="-DGGML_CUDA=on" pip install .; \
    else \
      CMAKE_ARGS="-DGGML_CUDA=off" pip install .; \
    fi \
 && snowglobe_config
