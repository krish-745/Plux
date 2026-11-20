# Spike: PG16 + pgvector (base image) + AGE from the PGDG apt package, nothing compiled.
FROM pgvector/pgvector:pg16
RUN apt-get update \
 && apt-get install -y --no-install-recommends postgresql-16-age \
 && rm -rf /var/lib/apt/lists/*
CMD ["postgres", "-c", "shared_preload_libraries=age"]
