# Explainable Insider Threat Detection (EITD) System

## Overview
The **Explainable Insider Threat Detection (EITD) System** is a behavior-based security solution designed to detect and explain abnormal employee email activity. By leveraging unsupervised machine learning and blockchain technology, it provides a tamper-proof and transparent auditing mechanism for organizational security.

## Core Features
- **Behavioral Analytics**: Aggregates raw email logs into daily behavioral features (e.g., external email ratio, BCC usage, after-hours activity).
- **AI-Powered Anomaly Detection**: Uses **Isolation Forest** to identify suspicious patterns without requiring labeled data.
- **Explainable AI (XAI)**: Integrates **SHAP** to provide clear reasons why a user was flagged (e.g., "300% spike in attachment size").
- **Blockchain Auditing**: Hashes and stores flagged logs on-chain when risk scores cross a threshold, ensuring data integrity and preventing "trail covering" by insiders or admins.
- **Interactive Dashboard**: Real-time risk scoring, behavior trends, and explanation panels.

## Technical Architecture
1. **Data Pipeline**: Python-based feature engineering (Pandas).
2. **Machine Learning**: Scikit-learn (Isolation Forest), SHAP for explainability.
3. **Backend**: FastAPI for high-performance API endpoints.
4. **Frontend**: React.js for a modern, responsive security dashboard.
5. **Blockchain**: Solidity/Web3.js (or similar) for tamper-proof logging of alerts.

## Problem Statement
Traditional security systems often miss insider threats because they focus on external perimeter defense. Insiders have legitimate access, making their malicious actions (data exfiltration, unauthorized sharing) hard to distinguish from normal work. EITD solves this by learning "normal" behavior and flagging deviations.

## Why Blockchain?
To ensure that even if an attacker (or a compromised administrator) gains control over the logs or the dashboard, they cannot delete or alter the history of flagged incidents. The on-chain hash serves as an immutable source of truth for forensic audits.
