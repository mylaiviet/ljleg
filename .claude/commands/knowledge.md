---
description: Capture and log knowledge discovered during development in real-time
---

# Knowledge Capture - Log as You Discover

Capture important learning **immediately** when discovered. Don't batch at session end.

## 📚 Log New Knowledge

When you discover important information during work:

```bash
python scripts/credctl.py knowledge add \
  --title "[Knowledge topic/title]" \
  --category ${CATEGORY} \
  --content "[What you learned - detailed notes]" \
  --tags "[tag1,tag2,tag3]" \
  --session-id [SESSION_ID]
```

**Categories**:
- **Architecture** - System design patterns, microservices layouts
- **API** - Endpoint discovery, parameter details, response formats
- **Database** - Schema structures, query optimization, relationships
- **Security** - Authentication, encryption, permission patterns
- **Testing** - Test strategies, edge cases, mock setups
- **Performance** - Optimization techniques, bottlenecks, caching
- **DevOps** - Deployment, containers, CI/CD, infrastructure
- **Config** - Configuration patterns, environment setup, secrets

**Examples**:

```bash
# API Discovery
python scripts/credctl.py knowledge add \
  --title "JWT Token Refresh Endpoint" \
  --category API \
  --content "POST /api/auth/refresh expects: { refresh_token: string }
Returns: { access_token, token_type: 'Bearer', expires_in: 3600 }
Max 5 refresh calls per token before re-login required.
Token rotation happens every 7 days." \
  --tags "authentication,jwt,endpoints" \
  --session-id SID-20251112-001

# Database Insight
python scripts/credctl.py knowledge add \
  --title "License Table Index Performance" \
  --category Database \
  --content "Added composite index on (provider_id, license_type, status) for license lookup.
Query time reduced from 2.3s to 89ms for common filters.
Remember: Never add index without checking foreign key constraints first." \
  --tags "database,performance,indexes,licensing" \
  --session-id SID-20251112-001

# Testing Strategy
python scripts/credctl.py knowledge add \
  --title "Mock External API Calls in Tests" \
  --category Testing \
  --content "Use pytest-mock with fixture patterns. Key tip: Mock at service layer, not HTTP layer.
Pattern:
  @pytest.fixture
  def mock_bedrock(mocker):
    return mocker.patch('backend.services.ml.bedrock_client')
Works for all Bedrock call types: invoke_model, batch_invoke, etc." \
  --tags "testing,mocking,pytest,bedrock" \
  --session-id SID-20251112-001

# Configuration Pattern
python scripts/credctl.py knowledge add \
  --title "Environment Variable Override Pattern" \
  --category Config \
  --content "Config loading priority: CLI args > env vars > .env file > defaults
To override database URL: export DATABASE_URL=postgresql://...
Boolean vars must be: 'true', 'false' (lowercase) or '1', '0'" \
  --tags "config,environment,settings,devops" \
  --session-id SID-20251112-001
```

**Save the Knowledge_ID** - useful for referencing later

---

## 📖 View Knowledge from Session

**See all knowledge captured this session**:
```bash
python scripts/credctl.py knowledge list --session-id [SESSION_ID]
```

**Search by category**:
```bash
python scripts/credctl.py knowledge list --category API --limit 20
```

**Search by tags**:
```bash
python scripts/credctl.py knowledge list --tags "jwt,authentication"
```

---

## 🔍 Knowledge Item Structure

Each knowledge entry includes:
- **Knowledge_ID** - Unique identifier
- **Title** - Topic name
- **Category** - API | Database | Security | etc
- **Content** - Detailed notes (can be lengthy)
- **Tags** - Searchable keywords (comma-separated)
- **Session_ID** - Traced to originating session
- **Created_Date** - When discovered
- **Updated_Date** - Last modified
- **External_Links** - URLs to docs, tickets, etc (optional)

---

## 💡 Types of Knowledge to Capture

### API Discoveries
```
- New endpoint found
- Parameter requirements
- Response structure
- Authentication needed
- Rate limits
- Error codes and meanings
```

### Database Insights
```
- Table relationships
- Index strategies
- Query optimization tips
- Migration patterns
- Schema quirks to remember
```

### Security Learnings
```
- Authentication flows
- Token management
- Permission models
- Encryption approaches
- Secrets management
```

### Performance Optimizations
```
- Caching strategies
- Database query improvements
- Code bottlenecks
- Load testing results
- Optimization techniques
```

### Testing Approaches
```
- Mock patterns
- Test data setup
- Edge cases found
- Coverage insights
- Testing libraries and configs
```

### DevOps Patterns
```
- Deployment procedures
- Container setup
- CI/CD quirks
- Monitoring setup
- Infrastructure insights
```

---

## 🎯 When to Log Knowledge

| Discovery | Action | Timing |
|-----------|--------|--------|
| Solve a bug | Log solution | Right after fix |
| Find new endpoint | Log endpoint details | When discovered |
| Performance improvement | Log technique | Immediately |
| Configuration discovered | Log pattern | When learned |
| Database optimization | Log strategy | After testing |
| Security insight | Log approach | When realized |
| Testing pattern | Log approach | After implementation |

---

## 📝 Knowledge Logging Best Practices

1. **Log IMMEDIATELY** - Don't wait until end of session
2. **Be specific** - Include code examples, URLs, parameters
3. **Include gotchas** - What surprised you, what to remember
4. **Tag thoroughly** - Use multiple tags for discoverability
5. **Format clearly** - Use markdown, code blocks, bullet points
6. **Link related items** - Reference tickets, docs, other knowledge
7. **Include examples** - Show how-to, not just theory

**Good example**:
```
Title: "FastAPI Background Task Pattern"
Content:
## Key Points
- Use BackgroundTasks from fastapi
- Register task BEFORE returning response
- Pattern:
  from fastapi import BackgroundTasks
  async def my_endpoint(background_tasks: BackgroundTasks):
    background_tasks.add_task(slow_function, param1, param2)
    return {"status": "queued"}

## Gotcha
- Task must be NOT async
- If you need async, use Celery instead
- Background tasks run in SAME process

## Examples
- License processing: background_tasks.add_task(process_license, license_id)
- Email sending: background_tasks.add_task(send_email, to, subject, body)
```

---

## 🔗 Knowledge Lifecycle

```
Working on code
  ↓
Discover important pattern/info
  ↓
/knowledge add [details]
  ↓ [Knowledge_ID created]
  ↓
Write to KNOWLEDGE_BASE.csv
  ↓
Tagged and searchable
  ↓
Session end summary includes knowledge
```

---

## 🔄 Session Summary Integration

At session end, all captured knowledge appears in:
- KNOWLEDGE_BASE.csv (persistent searchable database)
- Session summary report
- Knowledge topics discovered list
- Learning metrics

---

## 📈 Building Team Knowledge

Knowledge entries are:
- **Shared** - Whole team can search and learn
- **Timestamped** - Knows when discovered
- **Traceable** - Linked to session and agent
- **Searchable** - By category, tags, keywords
- **Versioned** - Can track knowledge updates

---

## Next Commands

After capturing knowledge:
- Continue development
- Use `/tracker` for related work
- Use `/issue` if knowledge reveals problems
- Use `/metrics` at session end
- Use `/end` to close session with knowledge summary

---

## 💾 Storage Details

Knowledge captured in **KNOWLEDGE_BASE.csv** with:
- Persistence across sessions
- Full-text searchable
- Category filterable
- Tag-based discovery
- Session linkage
- Timestamp tracking
- Contributor tracking

Enables building institutional knowledge over time!
