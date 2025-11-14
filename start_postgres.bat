@echo off
cd C:\credentialmate
docker-compose up -d postgres
docker ps -a
