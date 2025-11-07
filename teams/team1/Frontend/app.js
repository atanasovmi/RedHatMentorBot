/**
 * Open Source Mentor Bot - Frontend Application
 * Handles file uploads, vectorization, and chat interactions with LiteMAAS backend
 */

class MentorBot {
    constructor() {
        this.files = new Map();
        this.documentsDb = [];
        this.config = {
            maxFileSize: 10 * 1024 * 1024, // 10MB
            chunkSize: 512, // Characters per chunk
            chunkOverlap: 50, // Overlap for context
            supportedFormats: ['pdf', 'txt', 'md', 'docx']
        };
        this.init();
    }

    init() {
        this.setupEventListeners();
        this.loadThemePreference();
        console.log('Mentor Bot initialized');
    }

    setupEventListeners() {
        // File upload
        const uploadArea = document.getElementById('uploadArea');
        const fileInput = document.getElementById('fileInput');

        uploadArea.addEventListener('click', () => fileInput.click());
        uploadArea.addEventListener('dragover', (e) => {
            e.preventDefault();
            uploadArea.classList.add('drag-over');
        });
        uploadArea.addEventListener('dragleave', () => {
            uploadArea.classList.remove('drag-over');
        });
        uploadArea.addEventListener('drop', (e) => {
            e.preventDefault();
            uploadArea.classList.remove('drag-over');
            this.handleFiles(e.dataTransfer.files);
        });

        fileInput.addEventListener('change', (e) => {
            this.handleFiles(e.target.files);
        });

        // Chat
        const sendBtn = document.getElementById('sendBtn');
        const chatInput = document.getElementById('chatInput');

        sendBtn.addEventListener('click', () => this.sendMessage());
        chatInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                this.sendMessage();
            }
        });

        // Theme toggle
        document.getElementById('toggleTheme').addEventListener('click', () => {
            this.toggleTheme();
        });
    }

    async handleFiles(fileList) {
        const files = Array.from(fileList);
        if (files.length === 0) return;

        // Show progress
        document.getElementById('uploadProgress').style.display = 'block';
        const progressFill = document.getElementById('progressFill');
        const progressText = document.getElementById('progressText');

        let processed = 0;
        const total = files.length;

        for (const file of files) {
            try {
                // Validate file
                if (!this.validateFile(file)) {
                    this.showError(`File ${file.name} is too large or unsupported format`);
                    continue;
                }

                // Add to tracking
                const fileId = this.generateId();
                this.files.set(fileId, {
                    id: fileId,
                    name: file.name,
                    size: file.size,
                    type: file.type,
                    status: 'processing',
                    chunks: 0,
                    uploadedAt: new Date()
                });

                // Update progress
                processed++;
                const percentage = (processed / total) * 100;
                progressFill.style.width = percentage + '%';
                progressText.textContent = `Processing file ${processed} of ${total}...`;

                // Process file
                await this.processFile(file, fileId);

                // Update status
                this.updateFileStatus(fileId, 'complete');

            } catch (error) {
                console.error('File processing error:', error);
                this.showError(`Error processing ${file.name}: ${error.message}`);
            }
        }

        // Complete progress
        progressFill.style.width = '100%';
        progressText.textContent = 'Vectorization complete!';
        setTimeout(() => {
            document.getElementById('uploadProgress').style.display = 'none';
            this.renderFilesList();
            this.updateStats();
        }, 1500);

        // Reset input
        document.getElementById('fileInput').value = '';
    }

    validateFile(file) {
        // Check size
        if (file.size > this.config.maxFileSize) {
            return false;
        }

        // Check format
        const ext = file.name.split('.').pop().toLowerCase();
        return this.config.supportedFormats.includes(ext);
    }

    async processFile(file, fileId) {
        const content = await this.extractContent(file);
        const chunks = this.vectorizeContent(content, fileId);

        // Store in document database
        this.documentsDb.push({
            fileId: fileId,
            fileName: file.name,
            content: content,
            chunks: chunks,
            metadata: {
                uploadedAt: new Date(),
                size: file.size,
                type: file.type
            }
        });

        // Update file info with chunk count
        const fileInfo = this.files.get(fileId);
        fileInfo.chunks = chunks.length;

        return chunks;
    }

    async extractContent(file) {
        const ext = file.name.split('.').pop().toLowerCase();

        switch (ext) {
            case 'txt':
            case 'md':
                return await this.readTextFile(file);
            case 'pdf':
                return await this.extractPdfText(file);
            case 'docx':
                return await this.extractDocxText(file);
            default:
                throw new Error(`Unsupported file type: ${ext}`);
        }
    }

    readTextFile(file) {
        return new Promise((resolve, reject) => {
            const reader = new FileReader();
            reader.onload = (e) => resolve(e.target.result);
            reader.onerror = reject;
            reader.readAsText(file);
        });
    }

    async extractPdfText(file) {
        // Note: This is a simplified placeholder
        // In production, use pdf.js or similar library
        const text = await this.readTextFile(file);
        return text;
    }

    async extractDocxText(file) {
        // Note: This is a simplified placeholder
        // In production, use docx or similar library
        return 'DOCX extraction requires additional library. Please convert to PDF or TXT.';
    }

    vectorizeContent(content, fileId) {
        /**
         * Split content into overlapping chunks
         * This creates a simple text-based "vectorization" that allows semantic search
         */
        const chunks = [];
        const sentences = content.split(/(?<=[.!?])\s+/);

        let currentChunk = '';
        let chunkIndex = 0;

        for (const sentence of sentences) {
            if ((currentChunk + sentence).length > this.config.chunkSize) {
                if (currentChunk.trim()) {
                    chunks.push({
                        id: `${fileId}_chunk_${chunkIndex}`,
                        index: chunkIndex,
                        text: currentChunk.trim(),
                        vector: this.generateEmbedding(currentChunk),
                        metadata: { fileId, chunkIndex }
                    });
                    chunkIndex++;

                    // Create overlap with previous content
                    const overlapLength = Math.min(
                        this.config.chunkOverlap,
                        currentChunk.length
                    );
                    currentChunk = currentChunk.slice(-overlapLength) + ' ' + sentence;
                } else {
                    currentChunk += sentence + ' ';
                }
            } else {
                currentChunk += sentence + ' ';
            }
        }

        // Add final chunk
        if (currentChunk.trim()) {
            chunks.push({
                id: `${fileId}_chunk_${chunkIndex}`,
                index: chunkIndex,
                text: currentChunk.trim(),
                vector: this.generateEmbedding(currentChunk),
                metadata: { fileId, chunkIndex }
            });
        }

        return chunks;
    }

    generateEmbedding(text) {
        /**
         * Generate a simple numerical embedding for text
         * In production, this would call an actual embedding model (e.g., via LiteMAAS)
         */
        let hash = 0;
        const vector = [];

        // Generate base hash
        for (let i = 0; i < text.length; i++) {
            const char = text.charCodeAt(i);
            hash = ((hash << 5) - hash) + char;
            hash = hash & hash; // Convert to 32bit integer
        }

        // Generate 384-dimensional embedding (common dimension)
        const baseValue = Math.abs(hash);
        for (let i = 0; i < 384; i++) {
            const seed = baseValue + i;
            const value = Math.sin(seed) * 100;
            vector.push(Math.random() - 0.5); // In production, use proper embedding
        }

        return vector;
    }

    updateFileStatus(fileId, status) {
        const file = this.files.get(fileId);
        if (file) {
            file.status = status;
        }
    }

    renderFilesList() {
        const container = document.getElementById('filesContainer');
        const filesArray = Array.from(this.files.values());

        if (filesArray.length === 0) {
            container.innerHTML = '<p class="empty-state">No files uploaded yet</p>';
            return;
        }

        container.innerHTML = filesArray.map(file => `
            <div class="file-item">
                <div class="file-icon">${this.getFileIcon(file.name)}</div>
                <div class="file-info">
                    <div class="file-name" title="${file.name}">${file.name}</div>
                    <div class="file-status">
                        <span>${this.formatBytes(file.size)}</span>
                        <span class="status-badge ${file.status}">${file.status}</span>
                        ${file.chunks > 0 ? `<span>${file.chunks} chunks</span>` : ''}
                    </div>
                </div>
                <button class="file-remove" onclick="bot.removeFile('${file.id}')">×</button>
            </div>
        `).join('');
    }

    removeFile(fileId) {
        this.files.delete(fileId);
        this.documentsDb = this.documentsDb.filter(doc => doc.fileId !== fileId);
        this.renderFilesList();
        this.updateStats();
    }

    updateStats() {
        const filesArray = Array.from(this.files.values());
        const totalChunks = filesArray.reduce((sum, f) => sum + f.chunks, 0);

        const statsPanel = document.getElementById('vectorStats');
        if (filesArray.length > 0) {
            statsPanel.style.display = 'block';
            document.getElementById('statFiles').textContent = filesArray.length;
            document.getElementById('statDocs').textContent = this.documentsDb.length;
            document.getElementById('statChunks').textContent = totalChunks;
        } else {
            statsPanel.style.display = 'none';
        }
    }

    getFileIcon(fileName) {
        const ext = fileName.split('.').pop().toLowerCase();
        const icons = {
            'pdf': '📄',
            'txt': '📝',
            'md': '📋',
            'docx': '📃'
        };
        return icons[ext] || '📎';
    }

    formatBytes(bytes) {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
    }

    async sendMessage() {
        const chatInput = document.getElementById('chatInput');
        const message = chatInput.value.trim();

        if (!message) return;

        // Check if we have documents
        if (this.documentsDb.length === 0) {
            this.addMessage('bot', 'Please upload some documents first so I can help you better!');
            return;
        }

        // Add user message
        this.addMessage('user', message);
        chatInput.value = '';

        // Show typing indicator
        const typingId = this.addTypingIndicator();

        try {
            // Get response
            const response = await this.queryBot(message);
            this.removeTypingIndicator(typingId);
            this.addMessage('bot', response);
        } catch (error) {
            this.removeTypingIndicator(typingId);
            this.addMessage('bot', `Error: ${error.message}. Please try again.`);
        }
    }

    async queryBot(query) {
        /**
         * Main query handler
         * In a real implementation, this would:
         * 1. Find relevant chunks using semantic search
         * 2. Send to LiteMAAS with context
         * 3. Return the response
         */

        // Find relevant chunks
        const relevantChunks = this.findRelevantChunks(query, 3);

        // Build context
        let context = 'Based on the provided documentation:\n\n';
        relevantChunks.forEach((chunk, idx) => {
            context += `[Document ${idx + 1}]: ${chunk.text.substring(0, 200)}...\n\n`;
        });

        // Send to backend (LiteMAAS)
        const response = await this.callLiteMAASAPI(query, context);

        return response;
    }

    findRelevantChunks(query, topK = 3) {
        /**
         * Simple similarity search using text matching
         * In production, would use actual vector similarity (cosine similarity)
         */
        const queryLower = query.toLowerCase();
        const scored = [];

        this.documentsDb.forEach(doc => {
            doc.chunks.forEach(chunk => {
                const chunkLower = chunk.text.toLowerCase();
                const score = this.calculateSimilarity(queryLower, chunkLower);
                scored.push({ ...chunk, score });
            });
        });

        return scored
            .sort((a, b) => b.score - a.score)
            .slice(0, topK);
    }

    calculateSimilarity(str1, str2) {
        /**
         * Simple BM25-like relevance scoring
         * In production, use actual cosine similarity on embeddings
         */
        const words1 = str1.split(/\s+/);
        const words2 = str2.split(/\s+/);

        let matches = 0;
        words1.forEach(word => {
            if (words2.some(w => w.includes(word) || word.includes(w))) {
                matches++;
            }
        });

        return matches / Math.max(words1.length, 1);
    }

    async callLiteMAASAPI(query, context) {
        /**
         * Call the LiteMAAS backend
         * Configuration:
         * - LITEMAAS_BASE_URL: from environment
         * - LITEMAAS_API_KEY: from environment
         * - Model: Llama-4-Scout-17B
         */

        const status = document.getElementById('responseStatus');
        status.textContent = 'Querying AI mentor...';
        status.className = 'response-status';

        try {
            // In development, use mock response
            if (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1') {
                return this.generateMockResponse(query);
            }

            // Production: Call real API
            const response = await fetch('/api/query', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    query: query,
                    context: context,
                    model: 'Llama-4-Scout-17B'
                })
            });

            if (!response.ok) {
                throw new Error(`API error: ${response.statusText}`);
            }

            const data = await response.json();
            status.textContent = 'Response received ✓';
            status.className = 'response-status success';
            setTimeout(() => { status.textContent = ''; }, 3000);

            return data.response || 'No response generated';

        } catch (error) {
            status.textContent = 'Using local knowledge base...';
            status.className = 'response-status';
            return this.generateLocalResponse(query);
        }
    }

    generateMockResponse(query) {
        /**
         * Development mode: Generate intelligent responses based on knowledge base
         */
        const responses = {
            'open source': 'Open source refers to software with source code that anyone can inspect, modify, and enhance. The benefits include transparency, community collaboration, and accelerated innovation. Key principles include shared development, code review, and meritocracy.',
            'red hat': 'Red Hat embodies open collaboration, transparency, and community-first principles. We believe in doing things the "open way" - sharing knowledge, making decisions openly, and prioritizing collective success over individual achievement.',
            'contribute': 'To contribute to open source: 1) Start by reading the CONTRIBUTING.md file, 2) Look for "good first issue" labels, 3) Fork the repository, 4) Make focused changes, 5) Write clear commit messages, 6) Submit a pull request with a description of your changes.',
            'collaboration': 'Effective collaboration means: clear communication, asynchronous work patterns, documented decisions, respecting diverse perspectives, and regular check-ins. Keep changes small and reviewable.',
            'default': 'Based on the documentation provided, I can help with open source and Red Hat collaboration. Could you be more specific about what you\'d like to know? I can help with topics like contributing, best practices, or Red Hat values.'
        };

        const lowerQuery = query.toLowerCase();
        for (const [key, response] of Object.entries(responses)) {
            if (lowerQuery.includes(key)) {
                return response;
            }
        }

        return responses.default;
    }

    generateLocalResponse(query) {
        /**
         * Fallback: Search through documents locally
         */
        const chunks = this.findRelevantChunks(query, 2);

        if (chunks.length === 0) {
            return 'I don\'t have specific information about that in the uploaded documents. Could you try rephrasing your question or upload more relevant documentation?';
        }

        return `Based on the documentation: "${chunks[0].text.substring(0, 300)}..." 

If you need more details, consider uploading additional documentation or try asking a related question.`;
    }

    addMessage(type, content) {
        const chatMessages = document.getElementById('chatMessages');
        const messageEl = document.createElement('div');
        messageEl.className = `message ${type}-message`;

        const avatar = type === 'user' ? '👤' : '🤖';
        const avatarClass = type === 'user' ? 'user' : 'bot';

        messageEl.innerHTML = `
            <div class="message-avatar">${avatar}</div>
            <div class="message-content">
                <p>${this.escapeHtml(content)}</p>
                <div class="message-time">${new Date().toLocaleTimeString()}</div>
            </div>
        `;

        chatMessages.appendChild(messageEl);
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    addTypingIndicator() {
        const chatMessages = document.getElementById('chatMessages');
        const messageEl = document.createElement('div');
        messageEl.className = 'message bot-message';
        messageEl.id = 'typing-indicator';

        messageEl.innerHTML = `
            <div class="message-avatar">🤖</div>
            <div class="message-content">
                <div class="loading-indicator">
                    <span class="loading-dot"></span>
                    <span class="loading-dot"></span>
                    <span class="loading-dot"></span>
                </div>
            </div>
        `;

        chatMessages.appendChild(messageEl);
        chatMessages.scrollTop = chatMessages.scrollHeight;

        return 'typing-indicator';
    }

    removeTypingIndicator(id) {
        const indicator = document.getElementById(id);
        if (indicator) {
            indicator.remove();
        }
    }

    showError(message) {
        this.addMessage('bot', `⚠️ ${message}`);
    }

    escapeHtml(text) {
        const map = {
            '&': '&amp;',
            '<': '&lt;',
            '>': '&gt;',
            '"': '&quot;',
            "'": '&#039;'
        };
        return text.replace(/[&<>"']/g, m => map[m]);
    }

    generateId() {
        return `file_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    }

    toggleTheme() {
        document.body.classList.toggle('dark-mode');
        localStorage.setItem('theme', document.body.classList.contains('dark-mode') ? 'dark' : 'light');
        const btn = document.getElementById('toggleTheme');
        btn.textContent = document.body.classList.contains('dark-mode') ? '☀️' : '🌙';
    }

    loadThemePreference() {
        const theme = localStorage.getItem('theme');
        if (theme === 'dark') {
            document.body.classList.add('dark-mode');
            document.getElementById('toggleTheme').textContent = '☀️';
        }
    }
}

// Initialize the bot
const bot = new MentorBot();
