# Quick Reference - Open Source Mentor Bot

## 🚀 Quick Start (5 minutes)

### Development Server

```bash
# Setup
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# Run
python server.py
# Open: http://localhost:8000
```

### Docker

```bash
# Build & Run
podman build -t mentor-bot .
podman-compose up -d
# Open: http://localhost:8000
```

## 📁 File Structure

| File | Purpose | Lines |
|------|---------|-------|
| `index.html` | Frontend structure | ~150 |
| `styles.css` | All styling + dark mode | ~500 |
| `app.js` | Chat, vectorization logic | ~900 |
| `server.py` | FastAPI, LiteMAAS integration | ~600 |
| `Containerfile` | Docker build definition | ~25 |
| `requirements.txt` | Python dependencies | ~6 |
| `compose.yaml` | Docker Compose config | ~40 |

## 🔧 Configuration

```bash
# Environment Variables
LITEMAAS_BASE_URL=http://litemaas:8000
LITEMAAS_API_KEY=your-key
LITEMAAS_MODEL=Llama-4-Scout-17B
TEAM_SUBDOMAIN=team1
HOST_SUFFIX=192.168.1.100.sslip.io
UPLOAD_DIR=/tmp/mentor_bot_uploads
PORT=8000
```

## 💬 API Endpoints

```bash
# Health
GET  /health

# Files
POST   /api/upload              # Upload file
GET    /api/files/{file_id}     # Get status
DELETE /api/files/{file_id}     # Delete file
GET    /api/stats               # Get statistics

# Query
POST   /api/query               # Query knowledge base

# Frontend
GET    /                        # Main HTML
```

## 📊 Vectorization Process

1. **Upload**: File received, validated, stored
2. **Extract**: Text extracted from file format
3. **Chunk**: Text split into ~512 character chunks with overlap
4. **Embed**: Each chunk converted to numerical vector
5. **Store**: Chunks indexed for semantic search
6. **Search**: Query matched against chunks
7. **Query**: Relevant chunks + context → LiteMAAS → Response

## 🎨 Frontend Components

| Component | File | Purpose |
|-----------|------|---------|
| Header | index.html | Branding, theme toggle |
| Sidebar | index.html | File upload, documents list |
| Chat | index.html | Message display, input |
| Styles | styles.css | All CSS (responsive, dark mode) |
| Logic | app.js | File handling, chat, vectorization |

## 🛠️ Common Development Tasks

### Add a new file format

```python
# In server.py, extract_text_content()
elif ext == ".new":
    # Add extraction logic
    return content
```

### Improve vectorization

```python
# In create_text_chunks()
chunk_size=1024  # Increase from 512
overlap=100      # Increase from 50
```

### Change model

```bash
# In .env
LITEMAAS_MODEL=Llama-4-Scout-7B  # Different model
```

### Styling changes

```css
/* In styles.css */
:root {
    --primary-color: #d32f2f;  /* Change color */
}
```

## 📈 Performance Tips

- Increase chunk size for longer context
- Cache embeddings for frequently asked questions
- Use vector database for large document sets
- Implement request rate limiting
- Add response caching with Redis

## 🔍 Debugging

```bash
# View logs
podman-compose logs -f mentor-bot

# Test API
curl http://localhost:8000/api/stats

# Check environment
env | grep LITEMAAS

# Browser DevTools (F12)
# - Console: JavaScript errors
# - Network: API calls
# - Application: localStorage
```

## 📝 Commit Message Format

```
feat: add feature
fix: fix bug
docs: update documentation
style: formatting changes
refactor: code restructuring
perf: performance improvements
test: add tests
chore: maintenance
```

## 🧪 Testing Checklist

- [ ] Upload file → Processing indicator shows
- [ ] File appears in list with status
- [ ] Ask question → Response appears
- [ ] Response uses uploaded document content
- [ ] Delete file → Removed from list
- [ ] Dark mode toggle works
- [ ] Responsive on mobile
- [ ] No console errors

## 📱 CSS Breakpoints

```css
/* Mobile first */
/* Desktop: 768px+ */
@media (max-width: 768px) {
    /* Mobile adjustments */
}
```

## 🚨 Common Issues

| Problem | Solution |
|---------|----------|
| Port 8000 in use | `lsof -i :8000` then `kill -9 <PID>` |
| Container won't start | `podman logs mentor-bot` |
| API not responding | Check `LITEMAAS_BASE_URL` is correct |
| No documents found | Upload files first |
| Slow responses | Reduce chunk size or increase timeout |

## 📚 Documentation Map

| Document | For |
|----------|-----|
| README.md | Overview & features |
| DEPLOYMENT.md | Production setup |
| DEVELOPMENT.md | Code changes & extensions |
| QUICKSTART_PODMAN.md* | Container basics |
| FAQ.md* | Common questions |
| ARCHITECTURE_OVERVIEW.md* | System design |

*See parent repository

## 🔐 Security Reminders

- ⚠️ No authentication (add before production)
- ⚠️ No input validation (add sanitization)
- ⚠️ In-memory storage (use database)
- ⚠️ No HTTPS (use reverse proxy)
- ⚠️ No rate limiting (add protection)

## 🎯 Red Hat Values

- **Open**: Source code public, easy to fork
- **Transparent**: Clear logging, documented decisions
- **Community**: Helps others learn, encourages contributions
- **Automated**: Containerized, composable
- **Trustworthy**: Simple, auditable code

## 🔗 Quick Links

- [FastAPI Docs](https://fastapi.tiangolo.com/)
- [Podman Docs](https://docs.podman.io/)
- [LiteMAAS Repo](https://github.com/)
- [MDN Web Docs](https://developer.mozilla.org/)
- [Red Hat Docs](https://www.redhat.com/en/technologies)

## 💡 Next Steps

1. Start with local development
2. Make a small change (test it works)
3. Read DEVELOPMENT.md for details
4. Contribute improvements
5. Document what you change

---

**Last Updated**: November 2024
**Maintained by**: Red Hat Hackathon Team
**License**: GPL-3.0
