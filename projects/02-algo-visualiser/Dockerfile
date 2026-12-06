# Build:  docker build -t algo-visualiser .
# Run:    docker run -p 8000:8000 algo-visualiser   then open http://localhost:8000
FROM python:3.11-slim

WORKDIR /app

# Only the two packages the app needs at run time (the test tools stay out of the image).
COPY requirements.txt .
RUN grep -E '^(fastapi|uvicorn)==' requirements.txt > runtime.txt \
    && pip install --no-cache-dir -r runtime.txt

COPY src ./src

# Hosts such as Render set PORT; 8000 is the default everywhere else.
ENV PORT=8000
EXPOSE 8000
CMD ["sh", "-c", "uvicorn algo_visualiser.api:app --app-dir src --host 0.0.0.0 --port $PORT"]
