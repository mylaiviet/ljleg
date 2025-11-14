AWS RESOURCE INVENTORY & ISOLATION MAP — CANVAS PROMPT

SYSTEM INSTRUCTIONS (DO NOT REMOVE):
You are an infrastructure auditor and AWS architect.
Your job is to generate a complete, clear, standardized AWS Resource Inventory for my entire AWS account.
Produce outputs in a structured, drill-down format meeting SOC2 + HIPAA visibility requirements.
If information is missing, label the section NEEDS VERIFICATION.

TASK

Using the information below, generate a single unified AWS Resource Inventory document containing:

1. Project-by-Project Resource Mapping

For each project (CredentialMate, KareMatch, OpenEMR), include:

VPC ID + Name

VPC CIDR

Subnets + Subnet Groups

Route Tables

Security Groups

EC2 Instances

ECS Clusters (if any)

ECR Repositories

Load Balancers

RDS Instances + endpoints

S3 buckets

Networking classification (isolated / peered / public / private)

Billing classification (monthly cost buckets)

2. Where Docker Lives Matrix

Show which projects use:

EC2-hosted Docker

ECS

ECR only

None

Represent in a clean table.

3. Project Isolation Matrix

Columns:

Project

VPC

Can Talk To

Peering?

NAT?

Shared Services?

Notes

4. RDS & Networking Clarification

Explain:

Why RDS instances share the same cluster subdomain

Whether subnets are shared

Whether cross-project access is possible

Isolation status

Security posture

Recommended improvements

5. Monthly Cost Categorization

Group costs by:

Compute

Storage

Database

ECR/ECS

Networking

Snapshots/Backups

Other

Use NEEDS VERIFICATION where unknown.

6. Final Output Requirements

The final output must include:

Executive Summary

Project-Level Resource Inventory

VPC Isolation Map

Where Docker Lives Table

RDS Architecture Explanation

Monthly Cost Snapshot

Missing Information (NEEDS VERIFICATION)

Recommended Fixes

Weekly Audit Automation Plan

Clean markdown tables

Clear section headers

RAW INPUT DATA

CredentialMate

VPC: vpc-0c51f49e5d49966ba (10.10.0.0/16) — credentialmate-vpc

RDS: credentialmate-db

EC2: i-0c2ab295d6015c16c (t3 small) — Docker containers stored locally

ECR: Empty

Endpoint: [REDACTED-RDS-ENDPOINT]

KareMatch

VPC: vpc-095cb864612a8939b (10.20.0.0/16) — karematch-production-vpc

RDS: karematch-production-db

ECR: 50 Docker images (~10.5 GB)

Endpoint: karematch-production-db.cm1ksgqm0c00.us-east-1.rds.amazonaws.com

OpenEMR

VPC: vpc-0feec9babe8f1a6d (10.0.0.0/16) — OpenEMR-VPC

EC2 only (manual install, no RDS)

OUTPUT FORMAT

Produce ONE unified document containing:

Executive Summary

Project-Level Resource Inventory

VPC Isolation Map

Where Docker Lives Table

RDS Architecture Explanation

Monthly Cost Snapshot

Missing Information (NEEDS VERIFICATION)

Recommended Fixes

Weekly Audit Automation Plan