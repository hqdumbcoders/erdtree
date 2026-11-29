FROM python:3.15-slim

RUN pip install --no-cache-dir uv

COPY . /root/src/

WORKDIR /root/src
RUN uv sync --locked

ENTRYPOINT ["sh", "/root/src/docker/entrypoint.sh"]
