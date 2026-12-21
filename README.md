# AI Knowledge Inbox

AI Knowledge Inbox is a full-stack AI-powered knowledge management application built using Retrieval-Augmented Generation (RAG).

It allows users to upload documents, retrieve relevant information through semantic search, and generate contextual answers using Google Gemini AI.

## Features

- PDF, DOCX, TXT and CSV document upload
- Document text extraction
- Text chunking and embedding generation
- Semantic search
- Gemini AI question answering
- Source citations and relevance scores
- Smart answer caching
- Document upload and deletion
- Markdown-formatted answers
- Expandable source references
- Responsive user interface

## Technology Stack

- Frontend: React, Vite, CSS
- Backend: Python, FastAPI
- Database: SQLite
- ORM: SQLAlchemy
- AI Model: Google Gemini Flash-Lite
- Architecture: Retrieval-Augmented Generation (RAG)
- Caching: TTL Cache

## Application Workflow

Document Upload → Text Extraction → Chunking → Embeddings → Database → Semantic Search → Gemini AI → Answer with Sources

## Current Limitations

- Scanned PDFs require OCR.
- Maximum upload size is 10 MB with a 20-chunk limit.
- Chat history is not persistent.
- Authentication and production deployment are pending.

## Author

Ramakrishna Raja