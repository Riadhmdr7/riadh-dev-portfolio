# Riadh · AI & Computer Science Portfolio

[![CI](https://github.com/Riadhmdr7/riadh-dev-portfolio/actions/workflows/ci.yml/badge.svg)](https://github.com/Riadhmdr7/riadh-dev-portfolio/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Second-year BSc Computer Science with Artificial Intelligence student at the University of Sussex.
I build practical tools, machine learning models and LLM agents, and I'm available for small freelance projects.

## Skills

| Area | Tools |
| --- | --- |
| Languages | Python, Java, SQL, JavaScript |
| Machine learning | NumPy, pandas, scikit-learn, PyTorch |
| LLMs and agents | LLM APIs, prompt engineering, tool use, RAG |
| Engineering | Git, GitHub Actions, pytest, Linux |

## Projects

| # | Project | What it does | Tech | Status |
| --- | --- | --- | --- | --- |
| 01 | [depot-tools](projects/01-depot-tools/) | Validates shipping container numbers (ISO 6346) one at a time or from CSV files, with clear reasons for invalid numbers. The first of a set of tools for a container depot. | Python, argparse, csv, pytest | Validator done; more tools planned |
| 02 | [algo-visualiser](projects/02-algo-visualiser/) | Animates sorting (bubble, insertion, merge, quick) and pathfinding (BFS, DFS, Dijkstra, A*) step by step. The algorithms are my own implementations, served through a REST API, with their Big-O checked by tests. | Python, FastAPI, JavaScript, pytest, Docker | Runs locally; live demo planned |

Each project lives in [`projects/`](projects/) with its own README covering the problem, a demo, how to run it and what I learned.

## Repository layout

```
projects/          one folder per project (01-name, 02-name, ...)
learning/          notes and exercises on CS and AI foundations
templates/project/ starter copied for each new project
docs/              conventions and roadmap
.github/workflows/ CI: lint and tests for every project
```

To start a new project: `cp -r templates/project projects/02-my-project`, then edit its README.

## Contact

Open to freelance work and internships. Reach me through my [GitHub profile](https://github.com/Riadhmdr7).
