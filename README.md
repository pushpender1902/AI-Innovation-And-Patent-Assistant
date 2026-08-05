
# AI Innovation and Patent Assistant

![Python](https://img.shields.io/badge/Python-3.11-blue)
![Flask](https://img.shields.io/badge/Flask-Backend-black)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-336791)
![ChromaDB](https://img.shields.io/badge/ChromaDB-VectorDB-orange)

## Overview

AI Innovation and Patent Assistant is a multi-agent AI platform that analyzes innovative ideas, performs patent and research analysis, generates patent drafts, evaluates claims, and produces an executive report. The application uses Retrieval-Augmented Generation (RAG) with ChromaDB and supports real-time streaming analysis.

## Features

- Multi-Agent AI Workflow
- Innovation Analysis
- Research Analysis
- Patent Search
- Novelty Analysis
- Patent Draft Generation
- Claim Analysis
- Executive Report
- RAG with ChromaDB
- PostgreSQL
- Docker Deployment
- Streaming UI
- Export JSON

## Architecture

```text
Idea
 │
 ▼
Innovation Agent
 │
 ▼
Research Agent
 │
 ▼
Patent Agent
 │
 ▼
Novelty Agent
 │
 ▼
Patent Draft Agent
 │
 ▼
Claim Analysis Agent
 │
 ▼
Report Agent
 │
 ▼
Dashboard
```

## Tech Stack

- Frontend: HTML, CSS, JavaScript
- Backend: Flask, Python
- Database: PostgreSQL
- Vector DB: ChromaDB
- AI: Ollama, Together AI
- DevOps: Docker, Docker Compose, Nginx

## Installation

```bash
git clone <repository-url>
cd project
cp Backend/.env.example Backend/.env
docker compose up --build -d
```

Open:

```
http://localhost
```

## Environment

Do not commit your real `.env`.

Use `.env.example` and provide your own API keys.

## Project Structure

```text
Backend/
Frontend/
docker-compose.yml
README.md
```

## Future Scope

- Cloud Deployment
- Docker Hub
- CI/CD
- Kubernetes
- Authentication
- PDF Reports

## Author

Pushpender Rajput

B.Tech Information Technology
