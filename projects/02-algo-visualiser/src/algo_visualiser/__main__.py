"""Allows `python -m algo_visualiser` to start the web app on http://127.0.0.1:8000."""

import uvicorn

uvicorn.run("algo_visualiser.api:app", host="127.0.0.1", port=8000)
