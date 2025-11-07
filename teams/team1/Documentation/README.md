# Open Source Mentor Bot - Web Application

A web-based chatbot interface for the Open Source Mentor Bot hackathon project. This application allows users to upload documentation files, vectorize them, and interact with an AI mentor powered by LiteMAAS.

## 🎯 Features

- **File Upload & Vectorization**: Upload PDF, TXT, MD, and DOCX files
- **Semantic Search**: Find relevant documentation chunks based on queries
- **Chat Interface**: Interactive conversation with AI mentor
- **Dark Mode**: Toggle between light and dark themes
- **Real-time Processing**: Progress tracking for file uploads
- **Statistics Dashboard**: View vectorization metrics
- **Responsive Design**: Works on desktop and mobile devices
- **Red Hat Values**: Built with open collaboration principles

## 🏗️ Architecture

```
┌─────────────────────┐
│   Frontend (React)  │
│  - File Upload      │
│  - Chat Interface   │
│  - Vectorization UI │
└──────────┬──────────┘
           │ HTTP/JSON
┌──────────▼──────────┐
│  FastAPI Backend    │
│  - File Processing  │
│  - Vectorization    │
│  - Query Handling   │
└──────────┬──────────┘
           │
┌──────────▼──────────┐
│   LiteMAAS API      │
│  - LLM Inference    │
│  - Embeddings       │
└─────────────────────┘
```

## 🚀 Quick Start

### Prerequisites

- Docker & Docker Compose (or Podman)
- Python 3.11+ (for local development)
- Node.js (optional, for development tools)

### Development (Local)

1. **Clone and navigate to project**:
   ```bash
   git clone <repo>
   cd mentor-bot
   ```

2. **Create environment file**:
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Start the server**:
   ```bash
   python server.py
   ```

5. **Open browser**:
   ```
   http://localhost:8000
   ```

### Docker Deployment (Recommended)

1. **Build image**:
   ```bash
   podman build -t mentor-bot:latest .
   ```

2. **Run with Compose**:
   ```bash
   podman-compose up -d
   ```

3. **Access application**:
   ```
   http://localhost:8000
   ```

### Production (Traefik/OpenShift)

1. **Set environment variables**:
   ```bash
   export TEAM_SUBDOMAIN=team1
   export HOST_SUFFIX=192.168.1.100.sslip.io
   export LITEMAAS_BASE_URL=http://litemaas:8000
   export LITEMAAS_API_KEY=your-key
   ```

2. **Deploy with compose**:
   ```bash
   podman-compose -f compose.yaml up -d
   ```

3. **Access via Traefik routing**:
   ```
   http://team1.192.168.1.100.sslip.io
   ```

## 📁 Project Structure

```
mentor-bot/
├── index.html           # Main HTML page
├── styles.css          # Styling and layout
├── app.js              # Frontend application logic
├── server.py           # FastAPI backend server
├── requirements.txt    # Python dependencies
├── Containerfile       # Container image definition
├── compose.yaml        # Docker Compose configuration
├── .env.example        # Environment template
└── README.md           # This file
```

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `LITEMAAS_BASE_URL` | LiteMAAS API endpoint | `http://litemaas:8000` |
| `LITEMAAS_API_KEY` | API authentication key | `dev-key` |
| `LITEMAAS_MODEL` | Model to use for inference | `Llama-4-Scout-17B` |
| `TEAM_SUBDOMAIN` | Traefik subdomain | `team1` |
| `HOST_SUFFIX` | Domain suffix (sslip.io) | `localhost` |
| `UPLOAD_DIR` | Directory for uploaded files | `/tmp/mentor_bot_uploads` |
| `PORT` | Server port | `8000` |

### Supported File Formats

- **PDF** (`.pdf`) - Requires pdfplumber for full extraction
- **Markdown** (`.md`) - Full support
- **Text** (`.txt`) - Full support
- **Word** (`.docx`) - Requires python-docx for full extraction

Maximum file size: **10MB**

## 💻 Usage

### Uploading Files

1. Click the upload area or drag files
2. Select supported file formats
3. Wait for vectorization to complete
4. View progress in the stats panel

### Querying the Bot

1. Type a question in the chat input
2. Press Enter or click Send
3. Bot searches vectorized documents
4. Response based on relevant content + LiteMAAS inference

### Managing Files

- View all uploaded files in the sidebar
- See file size, status, and chunk count
- Remove files with the × button
- Stats update automatically

## 🔌 API Endpoints

### Health & Stats

```bash
GET /health
GET /api/stats
```

### File Management

```bash
POST /api/upload
GET /api/files/{file_id}
DELETE /api/files/{file_id}
```

### Query

```bash
POST /api/query
{
  "query": "How to contribute to open source?",
  "context": "Optional additional context"
}
```

## 🧠 Vectorization Process

1. **File Extraction**: Text content extracted from uploaded file
2. **Chunking**: Content split into overlapping ~512 character chunks
3. **Embedding**: Each chunk converted to numerical vector
4. **Storage**: Chunks indexed in-memory (production: use vector DB)
5. **Search**: Query matched against chunks using similarity scoring

### Simple Similarity Scoring

The application uses BM25-like relevance scoring:

```python
matches / max(query_words, 1)
```

In production, would use:
- Cosine similarity on embeddings
- Vector databases (Weaviate, Pinecone, Milvus)
- Real embedding models (via LiteMAAS or specialized services)

## 🔄 Integration with LiteMAAS

The bot integrates with LiteMAAS for:

1. **LLM Inference**: Generate responses based on context
2. **Embeddings**: Generate numerical vectors for semantic search
3. **Model Selection**: Switch between available models

**Fallback Behavior**:
- If LiteMAAS unavailable: Uses local response generation
- If embedding fails: Uses deterministic hash-based vectors
- Graceful degradation ensures application stays functional

## 🎨 Frontend Features

### Components

- **Header**: Branding, theme toggle
- **Sidebar**: File upload, document list, stats
- **Chat Area**: Message display, input field
- **Theme Toggle**: Light/Dark mode (persisted to localStorage)

### Responsive Breakpoints

- **Desktop**: Full sidebar + chat layout
- **Tablet**: Flexible layout
- **Mobile**: Stacked layout with scrolling

## 🧪 Testing

### Manual Testing

1. Upload a markdown file with documentation
2. Ask questions about the content
3. Verify responses use uploaded documents
4. Test file deletion
5. Toggle dark mode
6. Test on mobile

### API Testing

```bash
# Upload file
curl -X POST -F "file=@document.pdf" http://localhost:8000/api/upload

# Query
curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{"query": "Tell me about open source"}'

# Get stats
curl http://localhost:8000/api/stats
```

## 🚨 Error Handling

- **File too large**: Shows error, doesn't upload
- **Unsupported format**: Rejects with helpful message
- **API unavailable**: Falls back to local responses
- **No documents**: Prompts user to upload files

All errors logged to server console for debugging.

## 📊 Vectorization Stats

The stats panel shows:
- **Total Files**: Number of uploaded documents
- **Documents**: Processed documents
- **Total Chunks**: Combined text chunks from all files

Example: 3 files → 4 documents (with redundancy) → 247 chunks

## 🔐 Security Considerations

### Current Implementation (Development)

- ⚠️ No authentication
- ⚠️ No input validation
- ⚠️ In-memory storage (lost on restart)

### Production Recommendations

- [ ] Add authentication (OAuth, API keys)
- [ ] Validate file content, not just extension
- [ ] Use persistent database (PostgreSQL + vector extension)
- [ ] Implement rate limiting
- [ ] Sanitize LLM inputs
- [ ] Add audit logging
- [ ] Use HTTPS/TLS
- [ ] Containerize with read-only root filesystem

## 🎓 Red Hat Values in This Project

### Open Collaboration

- Source code publicly available
- Clear architecture documentation
- Template setup for team contributions
- Encouraged to fork and modify

### Transparency

- Logging of all operations
- Clear error messages
- Stats visible to users
- Architecture clearly documented

### Community First

- Helps beginners learn open source
- Answers questions from uploaded docs
- Encourages documentation sharing
- Built for hackathon collaboration

### Automation

- Containerized deployment
- Automated vectorization pipeline
- Background file processing
- Health checks built-in

### Trust

- Respects user uploads
- No external data tracking
- Clear data handling practices
- Simple, auditable code

## 📚 Further Development

### Enhancements

- [ ] Vector database integration (Weaviate)
- [ ] Advanced RAG (Retrieval-Augmented Generation)
- [ ] Multi-language support
- [ ] User authentication & file permissions
- [ ] File preview in UI
- [ ] Streaming responses
- [ ] Export chat history
- [ ] Admin dashboard

### Deployment

- [ ] Kubernetes manifests
- [ ] OpenShift deployment templates
- [ ] GitOps integration (ArgoCD)
- [ ] CI/CD pipeline (GitHub Actions)

## 🤝 Contributing

To contribute improvements:

1. Make changes in isolated branch
2. Document your changes
3. Test locally
4. Submit PR with description
5. Follow Red Hat values principles

See CONTRIBUTING.md for detailed guidelines.

## 📝 License

GPL-3.0 (as per parent project)

## 🆘 Troubleshooting

### Application won't start

```bash
# Check logs
podman logs mentor-bot

# Verify port availability
lsof -i :8000

# Check environment variables
env | grep LITEMAAS
```

### Files not uploading

- Check file size (max 10MB)
- Verify file format (PDF, TXT, MD, DOCX)
- Check disk space in UPLOAD_DIR
- View browser console for errors

### Responses not generated

- Verify LiteMAAS is running and accessible
- Check LITEMAAS_API_KEY is correct
- Look for API errors in server logs
- Try local response generation (disable API temporarily)

### Performance issues

- Reduce chunk size in config
- Limit number of documents indexed
- Use persistent database instead of in-memory
- Implement caching for frequent queries

## 📞 Support

- Check logs: `podman logs mentor-bot`
- Review API endpoints: `http://localhost:8000/docs` (Swagger)
- See configuration: Check `.env` file
- Red Hat documentation: [Red Hat Knowledge Base](https://access.redhat.com)

## 🙏 Acknowledgments

- Built for Red Hat Hackathon: "Open Source Mentor Bot"
- Uses LiteMAAS for LLM inference
- Inspired by Red Hat open collaboration principles
- Community contributions welcome!
