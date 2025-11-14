# Simple Guide to Test CME Requirements API

The API server is running at: **http://localhost:8000**

## Option 1: Use Swagger UI (EASIEST - NO CODE NEEDED)

1. **Open your browser** and go to: http://localhost:8000/api/docs

2. **You'll see a list of all available endpoints**

3. **To test CME endpoints**, you need to authenticate first:
   - There's a registration issue currently, so let me show you the alternative...

## Option 2: Direct Database Query (NO AUTH REQUIRED)

Since the CME data is already in the database, you can query it directly using Python:

```python
cd backend
python
```

Then run these commands:

```python
from app.core.database import SessionLocal
from app.models.cme_requirements import *

# Create database session
db = SessionLocal()

# Query 1: Get all states
states = db.query(StateCMEBaseRequirement).all()
print(f"Total states: {len(states)}")
for state in states:
    print(f"  - {state.state_name} ({state.state_code}): {state.total_hours_required} hours/{state.renewal_period_months} months")

# Query 2: Get California details
ca_md = db.query(StateCMEBaseRequirement).filter_by(state_code="CA-M").first()
print(f"\nCalifornia (MD) Requirements:")
print(f"  Total hours: {ca_md.total_hours_required}")
print(f"  Renewal period: {ca_md.renewal_period_months} months")
print(f"  Hours/year: {ca_md.hours_per_year_equivalent}")

# Query 3: Get content-specific requirements for California
content = db.query(ContentSpecificCME).filter_by(state_code="CA-M").all()
print(f"\nCalifornia Content Requirements: {len(content)} found")
for req in content:
    print(f"  - {req.topic_category}: {req.hours_required} hours")

# Query 4: Get exemptions
exemptions = db.query(ExemptionEquivalent).all()
print(f"\nTotal Exemptions/Equivalents: {len(exemptions)}")

# Query 5: Get board contacts
contacts = db.query(StateBoardContact).all()
print(f"\nTotal Board Contacts: {len(contacts)}")
for contact in contacts:
    print(f"  - {contact.state_code}: {contact.board_name}")

# Close session
db.close()
```

## Option 3: Manual API Testing with curl (After Auth Fix)

Once authentication is working, you can test with curl:

```bash
# 1. Register a user
curl -X POST "http://localhost:8000/api/auth/register" \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"Test123!","first_name":"Test","last_name":"User"}'

# 2. Login
curl -X POST "http://localhost:8000/api/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=test@example.com&password=Test123!"

# 3. Use the token from step 2 to call CME endpoints
curl -X GET "http://localhost:8000/api/cme-requirements/states" \
  -H "Authorization: Bearer YOUR_TOKEN_HERE"
```

## Available CME Endpoints

Once authenticated, these endpoints are available:

1. **GET /api/cme-requirements/states** - List all states
2. **GET /api/cme-requirements/states/{state_code}** - Get specific state details
3. **GET /api/cme-requirements/content** - Get content-specific requirements
4. **GET /api/cme-requirements/exemptions** - Get exemptions/equivalents
5. **GET /api/cme-requirements/special** - Get special population requirements
6. **GET /api/cme-requirements/boards** - Get board contact information
7. **GET /api/cme-requirements/statistics** - Get summary statistics
8. **GET /api/cme-requirements/export/csv/*** - Export data as CSV

## Current Sample Data

The database currently has:
- **6 state/board combinations**: AL, AK, AZ-M, AZ-O, CA-M, CA-O
- **6 content-specific requirements**
- **3 exemptions/equivalents**
- **1 special population requirement**
- **6 board contacts**

## Next Steps

The authentication issue needs to be fixed (User model expects `npi_encrypted` not `npi`). Once that's resolved, all endpoints will work through the API.

For now, you can:
1. ✅ Query the database directly (Option 2 above)
2. ✅ View API documentation at http://localhost:8000/api/docs
3. ⏳ Wait for auth fix to test via API endpoints
