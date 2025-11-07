# Development Guide - Open Source Mentor Bot

## 🛠️ Getting Started with Development

This guide helps developers contribute to and extend the Open Source Mentor Bot application.

## Project Structure

```
mentor-bot/
├── Frontend
│   ├── index.html          # Main HTML structure
│   ├── styles.css          # All styling (responsive)
│   └── app.js              # Frontend logic (900+ lines)
│
├── Backend
│   ├── server.py           # FastAPI application (600+ lines)
│   ├── requirements.txt     # Python dependencies
│   └── Containerfile        # Container image definition
│
├── Configuration
│   ├── compose.yaml         # Docker Compose setup
│   ├── .env.example         # Environment template
│   └── .gitignore           # Git ignore patterns
│
└── Documentation
    ├── README.md            # Main documentation
    ├── DEPLOYMENT.md        # Deployment guide
    └── DEVELOPMENT.md       # This file
```

## Development Setup

### Prerequisites

```bash
# Check versions
python3 --version      # Should be 3.11+
podman --version       # Optional, for containerization
curl --version         # For API testing
```

### Local Setup (Non-Docker)

1. **Clone repository**:
   ```bash
   git clone https://github.com/dhirmadi/opensourcementor
   cd opensourcementor
   ```

2. **Create virtual environment**:
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # Linux/Mac
   # or
   venv\Scripts\activate     # Windows
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Set environment variables**:
   ```bash
   export LITEMAAS_BASE_URL=http://localhost:8000
   export LITEMAAS_API_KEY=dev-key
   export PORT=8000
   ```

5. **Run server**:
   ```bash
   python server.py
   ```

6. **Open browser**:
   Navigate to `http://localhost:8000`

### Docker Development Setup

```bash
# Build image
podman build -t mentor-bot:dev .

# Run container
podman run -it -p 8000:8000 \
  -e LITEMAAS_BASE_URL=http://host.docker.internal:8000 \
  -v $(pwd):/app \
  mentor-bot:dev

# Or use compose
podman-compose up -d
```

## Frontend Development

### Key Files

**index.html** - Structure and layout
- Header with theme toggle
- Sidebar for file management
- Chat container
- Input area
- Footer

**styles.css** - All styling
- CSS variables for theming
- Mobile-responsive design
- Dark mode support
- Smooth animations

**app.js** - Frontend application
- Main `MentorBot` class
- File handling
- Chat logic
- API communication

### Modifying Frontend

#### Adding a New Feature

Example: Adding a "Clear Chat" button

1. **Update HTML** (index.html):
   ```html
   <button id="clearChatBtn" class="clear-btn">Clear Chat</button>
   ```

2. **Add CSS** (styles.css):
   ```css
   .clear-btn {
     background: var(--error-color);
     color: white;
     border: none;
     padding: 0.5rem 1rem;
     border-radius: 4px;
     cursor: pointer;
   }
   ```

3. **Add JavaScript** (app.js):
   ```javascript
   // In setupEventListeners()
   document.getElementById('clearChatBtn').addEventListener('click', () => {
       this.clearChat();
   });

   // New method
   clearChat() {
       const chatMessages = document.getElementById('chatMessages');
       chatMessages.innerHTML = '';
       this.addMessage('bot', 'Chat cleared. Ready to help!');
   }
   ```

#### Styling Changes

All colors use CSS variables in `:root`:

```css
:root {
    --primary-color: #d32f2f;
    --bg-light: #f5f5f5;
    --text-dark: #212121;
    /* ... more variables ... */
}
```

Dark mode overrides:
```css
body.dark-mode {
    --bg-light: #1e1e1e;
    --text-dark: #e0e0e0;
}
```

### Testing Frontend

```bash
# Open Developer Console
# Press F12 in browser

# Test file upload
- Drag and drop file
- Check console for vectorization logs
- Verify stats update

# Test chat
- Type question
- Press Enter
- Check API calls in Network tab

# Test responsive
- F12 > Toggle device toolbar (Ctrl+Shift+M)
- Resize window
- Verify layout adapts
```

## Backend Development

### Key Files

**server.py** - Main application

- FastAPI setup
- Route handlers
- File processing
- Vectorization logic
- LiteMAAS integration

**requirements.txt** - Dependencies
```
fastapi==0.104.1
uvicorn==0.24.0
httpx==0.25.2
# ... more packages
```

### Modifying Backend

#### Adding a New Endpoint

Example: Add endpoint to export chat history

1. **Create new route** (server.py):
   ```python
   @app.get("/api/export/chat")
   async def export_chat_history():
       """Export chat history as JSON"""
       return {
           "messages": chat_history,
           "exported_at": datetime.utcnow().isoformat()
       }
   ```

2. **Add to frontend** (app.js):
   ```javascript
   async exportChat() {
       const response = await fetch('/api/export/chat');
       const data = await response.json();
       
       // Create download
       const blob = new Blob([JSON.stringify(data, null, 2)], 
                            {type: 'application/json'});
       const url = URL.createObjectURL(blob);
       const a = document.createElement('a');
       a.href = url;
       a.download = 'chat_history.json';
       a.click();
   }
   ```

#### Modifying Vectorization

Current vectorization chain:
```
File → Extract Text → Create Chunks → Generate Embeddings → Store
```

**To improve chunk size**:
```python
# In process_file_vectorization()
chunks = create_text_chunks(
    content, 
    chunk_size=1024,  # Change from 512
    overlap=100       # Change from 50
)
```

**To use real embeddings**:
```python
async def generate_embedding(text: str):
    # Replace the fallback with actual API call
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{LITEMAAS_BASE_URL}/v1/embeddings",
            json={"input": text, "model": "text-embedding-3-large"}
        )
        return response.json()["data"][0]["embedding"]
```

#### Improving Search Quality

Replace simple string matching with semantic search:

```python
def calculate_similarity(query: str, text: str) -> float:
    """Improved similarity using embeddings"""
    query_emb = generate_embedding_sync(query)
    text_emb = generate_embedding_sync(text)
    
    # Cosine similarity
    dot_product = sum(a*b for a,b in zip(query_emb, text_emb))
    magnitude1 = sum(a*a for a in query_emb) ** 0.5
    magnitude2 = sum(a*a for a in text_emb) ** 0.5
    
    return dot_product / (magnitude1 * magnitude2)
```

### Testing Backend

```bash
# Start in one terminal
python server.py

# In another terminal, test endpoints

# Health check
curl http://localhost:8000/health

# Upload file
curl -X POST -F "file=@test.md" http://localhost:8000/api/upload

# Query
curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{"query": "Tell me about vectorization"}'

# Get stats
curl http://localhost:8000/api/stats
```

### API Documentation

FastAPI auto-generates Swagger docs:

```
http://localhost:8000/docs
```

Visit this URL to explore all endpoints and test them interactively.

## File Format Support

### Adding PDF Support

1. **Install library**:
   ```bash
   pip install pdfplumber
   ```

2. **Update requirements.txt**:
   ```
   pdfplumber==0.10.0
   ```

3. **Update extract_text_content()** (server.py):
   ```python
   elif ext == ".pdf":
       import pdfplumber
       with pdfplumber.open(file_path) as pdf:
           return "\n".join(page.extract_text() 
                           for page in pdf.pages)
   ```

4. **Update frontend** (app.js):
   ```javascript
   config = {
       // ... existing config ...
       chunkSize: 1024,  // Adjust for PDFs
   }
   ```

### Adding DOCX Support

1. **Install library**:
   ```bash
   pip install python-docx
   ```

2. **Update extract_text_content()** (server.py):
   ```python
   elif ext == ".docx":
       from docx import Document
       doc = Document(file_path)
       return "\n".join(para.text for para in doc.paragraphs)
   ```

## Database Integration

### Replacing In-Memory Storage

Current: Uses Python lists
```python
documents_db = []  # Loses data on restart
```

**Option 1: SQLite (Simple)**

```python
import sqlite3

def init_db():
    conn = sqlite3.connect('mentor_bot.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY,
            file_id TEXT UNIQUE,
            filename TEXT,
            content TEXT,
            created_at TIMESTAMP
        )
    ''')
    conn.commit()
    return conn

def save_document(file_id, filename, content):
    conn = sqlite3.connect('mentor_bot.db')
    cursor = conn.cursor()
    cursor.execute(
        'INSERT INTO documents VALUES (NULL, ?, ?, ?, ?)',
        (file_id, filename, content, datetime.utcnow())
    )
    conn.commit()
```

**Option 2: PostgreSQL with pgvector**

See DEPLOYMENT.md for setup instructions.

## Code Style & Quality

### Python Code Style

Follow PEP 8:
```python
# Good
def process_file_vectorization(file_id: str, file_path: str) -> None:
    """Process file and create embeddings."""
    pass

# Bad
def processFileVectorization(fileId, filePath):
    pass
```

### JavaScript Code Style

```javascript
// Use meaningful names
const chatMessages = document.getElementById('chatMessages');

// Add JSDoc comments
/**
 * Find relevant chunks for query
 * @param {string} query - Search query
 * @param {number} topK - Number of results
 * @returns {Array} Relevant chunks
 */
function findRelevantChunks(query, topK = 3) {
    // implementation
}
```

### Running Linters

```bash
# Python
pip install pylint flake8
flake8 server.py
pylint server.py

# JavaScript (if using Node)
npm install -D eslint
eslint app.js
```

## Logging & Debugging

### Server Logging

Already implemented with Python `logging`:

```python
logger.info("Application started")
logger.warning("LiteMAAS unavailable, using fallback")
logger.error(f"Upload error: {str(e)}")
```

### Frontend Logging

```javascript
// Use meaningful messages
console.log('Mentor Bot initialized');
console.info('File uploaded:', fileId);
console.warn('No documents available');
console.error('API error:', error);
```

### Debug Mode

Create `DEBUG.py`:
```python
import json
from server import documents_db, uploaded_files

# Print current state
print("Uploaded Files:", json.dumps(dict(uploaded_files), indent=2))
print("Documents:", json.dumps(documents_db, indent=2, default=str))
```

Run with:
```bash
python DEBUG.py
```

## Performance Optimization

### Frontend

```javascript
// Debounce search
function debounce(func, wait) {
    let timeout;
    return function(...args) {
        clearTimeout(timeout);
        timeout = setTimeout(() => func.apply(this, args), wait);
    };
}

// Use in query handler
const debouncedQuery = debounce(this.sendMessage.bind(this), 300);
```

### Backend

```python
# Cache embeddings
from functools import lru_cache

@lru_cache(maxsize=1000)
async def get_cached_embedding(text: str):
    return await generate_embedding(text)
```

## Common Development Tasks

### Hot Reload (Development)

```bash
pip install watchdog

# Watch for changes
watchmedo auto-restart -d . -p '*.py' -- python server.py
```

### Testing with Sample Files

Create test files:

```bash
# Create markdown
cat > test.md << EOF
# Open Source Guide

Open source means the source code is publicly available.

## Getting Started
1. Fork the repository
2. Make changes
3. Submit PR
EOF

# Create text
cat > test.txt << EOF
Red Hat values open collaboration, transparency, and community.
We believe in contributing to projects that benefit society.
EOF
```

Upload and test through UI.

### API Testing with cURL

```bash
# Upload
curl -X POST -F "file=@test.md" \
  http://localhost:8000/api/upload

# Query
curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{"query": "What is open source?"}'

# Export stats
curl http://localhost:8000/api/stats | jq
```

## Deployment for Development

### Test in Container

```bash
podman build -t mentor-bot:test .
podman run -it -p 8000:8000 mentor-bot:test
```

### Share with Team

```bash
# Push to registry
podman push localhost/mentor-bot:latest

# Share URL for team access
echo "Access at: http://localhost:8000"
```

## Contributing Code

### Workflow

1. **Create branch**:
   ```bash
   git checkout -b feature/vectorization-improvements
   ```

2. **Make changes** and test thoroughly

3. **Commit with descriptive messages**:
   ```bash
   git commit -m "feat: improve chunk overlap for better context"
   ```

4. **Push and create PR**:
   ```bash
   git push origin feature/vectorization-improvements
   ```

### Code Review Checklist

- [ ] Code follows style guide
- [ ] Tests pass
- [ ] Documentation updated
- [ ] No secrets committed
- [ ] Performance acceptable
- [ ] Error handling implemented

### Commit Message Format

```
feat: add PDF support
^--- Type: feat, fix, docs, style, refactor, perf, test, chore

body: Detailed explanation of changes
- Added pdfplumber dependency
- Updated extract_text_content() function
- Tests cover new functionality
```

## Troubleshooting Development

### Port Already in Use

```bash
# Find process
lsof -i :8000

# Kill process
kill -9 <PID>
```

### Module Import Errors

```bash
# Verify dependencies
pip list

# Reinstall
pip install --force-reinstall -r requirements.txt
```

### LiteMAAS Connection Issues

```bash
# Test connectivity
curl http://localhost:8000/health

# Check environment
env | grep LITEMAAS

# Test from Python
python3 -c "
import httpx
import os
r = httpx.get(f\"{os.getenv('LITEMAAS_BASE_URL')}/health\")
print(r.status_code, r.text)
"
```

### Frontend Console Errors

Use browser DevTools:
- F12 to open
- Console tab for JavaScript errors
- Network tab for API calls
- Application tab for local storage

## Resources

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Python Documentation](https://docs.python.org/3/)
- [Mozilla MDN Web Docs](https://developer.mozilla.org/)
- [Git Documentation](https://git-scm.com/doc)
- [Red Hat OpenShift Docs](https://docs.openshift.com)

## Next Steps

1. Set up development environment
2. Make a small change to understand workflow
3. Test locally
4. Review and follow code style
5. Commit and push changes
6. Collaborate with team

Happy coding! 🚀
