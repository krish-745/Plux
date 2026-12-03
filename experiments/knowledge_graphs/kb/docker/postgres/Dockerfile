FROM apache/age:release_PG16_1.5.0
# pgvector built from a pinned tag on top of the AGE image (Postgres 16)
USER root
RUN apt-get update \
 && apt-get install -y --no-install-recommends git build-essential postgresql-server-dev-16 ca-certificates \
 && git clone --depth 1 --branch v0.8.0 https://github.com/pgvector/pgvector.git /tmp/pgvector \
 && make -C /tmp/pgvector OPTFLAGS="" && make -C /tmp/pgvector install \
 && apt-get purge -y git build-essential postgresql-server-dev-16 && apt-get autoremove -y \
 && rm -rf /var/lib/apt/lists/* /tmp/pgvector
