# CyberVision

## Rules Before Reasoning: Web Vulnerability Scanner Verification

CyberVision is a Python-based cybersecurity research project designed to verify black-box web vulnerability scanner findings using deterministic rules and a bounded Large Language Model fallback.

## Objectives

- Collect and normalize vulnerability scanner findings.
- Reduce false-positive findings.
- Apply deterministic verification rules.
- Use AI only when deterministic evidence is insufficient.
- Compare verification accuracy, consistency, execution time and cost.

## Proposed Architecture

1. Recon Agent
2. Scanning Agent
3. Validation Agent
4. Risk Agent
5. Reporting Agent

## Technology Stack

Python, FastAPI, LangGraph, SQLite, Docker, HTML, CSS and OpenAI API.

## Day 1 Progress

- Development environment setup
- Local cybersecurity testing environment
- HTTP response inspection
- Security header observations
- HTML parsing
- JSON evidence storage

## Run the Initial Prototype

`python app/day1_prototype.py`

## Ethical Usage

CyberVision is intended for authorized cybersecurity research and educational testing in isolated environments. Unauthorized testing of third-party systems is prohibited.