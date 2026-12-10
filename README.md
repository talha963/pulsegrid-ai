<div align="center">

# ⚡ PulseGrid AI

### *Event Ingestion & Partitioned S3 Data Lake Engine*

<p align="center">
  <img src="https://readme-typing-svg.demolab.com?font=JetBrains+Mono&weight=600&size=22&pause=1000&color=38BDF8&center=true&vCenter=true&width=640&lines=Real-Time+Event+Ingestion+with+FastAPI;Partitioned+Raw+Data+Lake+on+Amazon+S3;Dockerized+%E2%80%A2+Pytest+Verified+%E2%80%A2+CI+Driven;Next+Up%3A+Idempotent+ELT+%26+Curated+Layer" alt="Typing SVG" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/FastAPI-0.115-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/AWS_S3-Data_Lake-569A31?style=for-the-badge&logo=amazons3&logoColor=white" alt="AWS S3" />
  <img src="https://img.shields.io/badge/Docker-Ready-2496ED?style=for-the-badge&logo=docker&logoColor=white" alt="Docker" />
  <img src="https://img.shields.io/badge/Pytest-Passing-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white" alt="Pytest" />
</p>

<p align="center">
  <a href="#-architecture">Architecture</a> •
  <a href="#-api-endpoints">API Endpoints</a> •
  <a href="#-quick-start">Quick Start</a> •
  <a href="#-roadmap">Roadmap</a>
</p>

</div>

---

## 🌟 Overview

**PulseGrid AI** is a modular backend data-ingestion service built with **FastAPI**, **Pydantic**, and **Boto3**. It validates incoming event streams, stamps each record with a unique `event_id` and UTC `ingested_at` timestamp, and persists structured JSON payloads into a date- and source-partitioned **Amazon S3** raw data lake—with a zero-config **local filesystem fallback** for fast unit testing and offline development.

---

## 🏗 Architecture

```text
  ┌───────────────┐      POST /v1/ingest       ┌──────────────────────┐
  │ Client / App  │ ─────────────────────────▶ │   FastAPI Service    │
  │  & Swagger UI │ ◀───────────────────────── │  (Pydantic Schema &  │
  └───────────────┘     200 OK + storage info  │   dotenv Config)     │
                                               └──────────┬───────────┘
                                                          │
                       ┌──────────────────────────────────┴──────────────────────────────────┐
                       ▼                                                                     ▼
       ┌───────────────────────────────┐                                     ┌───────────────────────────────┐
       │   S3_BUCKET_NAME is set       │                                     │   S3_BUCKET_NAME is empty    │
       │  (Production / Cloud Lake)    │                                     │  (Local / Pytest Fallback)    │
       └───────────────┬───────────────┘                                     └───────────────┬───────────────┘
                       ▼                                                                     ▼
  s3://<bucket>/raw/source=<src>/                                      ./local_lake/raw/source=<src>/
       dt=YYYY-MM-DD/evt_<id>.json                                          dt=YYYY-MM-DD/evt_<id>.json
