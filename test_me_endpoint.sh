#!/bin/bash

# Test the /api/auth/me endpoint with a valid token
TOKEN="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI2OTY4NWE1OS0yOTg2LTQ5NzEtYTdmZC0wNGU2YWYwZWYxNzciLCJlbWFpbCI6ImFkbWluQHRlc3QuY29tIiwiZXhwIjoxNzYyODMzNDI1LCJpYXQiOjE3NjI4MzE2MjUsInR5cGUiOiJhY2Nlc3MifQ.HjBuh2N3ysJfzLEu56HIa9I0nmzP91Het6ISiqgIRiM"

echo "Testing /api/auth/me endpoint with valid token..."
echo ""
echo "Request: GET /api/auth/me with Authorization: Bearer $TOKEN"
echo ""

curl -s -X GET http://localhost:8000/api/auth/me \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" | python -m json.tool 2>&1

echo ""
echo "Done"
