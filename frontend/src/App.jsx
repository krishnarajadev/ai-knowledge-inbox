import {
  useState,
  useEffect,
  useRef,
  useCallback,
} from "react";

import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";


// =====================================
// API REQUEST
// =====================================

async function apiRequest(url, options = {}) {
  const response = await fetch(url, options);

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    throw new Error(
      typeof data.detail === "string"
        ? data.detail
        : "API request failed."
    );
  }

  return data;
}


// =====================================
// MAIN APPLICATION
// =====================================

export default function App() {

  const [page, setPage] = useState("chat");

  const [documents, setDocuments] = useState([]);

  const [file, setFile] = useState(null);

  const [docsLoading, setDocsLoading] = useState(true);

  const [uploading, setUploading] = useState(false);

  const [deleting, setDeleting] = useState(null);

  const [status, setStatus] = useState("");

  const [error, setError] = useState("");

  const [question, setQuestion] = useState("");

  const [messages, setMessages] = useState([]);

  const [loading, setLoading] = useState(false);

  const fileRef = useRef(null);

  const chatEnd = useRef(null);


  // =====================================
  // LOAD DOCUMENTS
  // =====================================

  const loadDocuments = useCallback(async () => {

    setDocsLoading(true);
    setError("");

    try {

      const data = await apiRequest(
        "/api/documents"
      );

      setDocuments(data);

    } catch (err) {

      setError(err.message);

    } finally {

      setDocsLoading(false);

    }

  }, []);


  useEffect(() => {

    loadDocuments();

  }, [loadDocuments]);


  useEffect(() => {

    if (page === "chat") {

      chatEnd.current?.scrollIntoView({
        behavior: "smooth",
      });

    }

  }, [messages, loading, page]);


  // =====================================
  // DOCUMENT UPLOAD
  // =====================================

  async function uploadDocument(e) {

    e.preventDefault();

    if (!file || uploading) return;

    setError("");
    setStatus("");

    if (file.size > 10 * 1024 * 1024) {

      setError("Maximum file size is 10 MB.");

      return;
    }

    setUploading(true);

    const formData = new FormData();

    formData.append("file", file);

    try {

      const data = await apiRequest(
        "/api/documents/upload",
        {
          method: "POST",
          body: formData,
        }
      );

      setStatus(
        `${data.filename} uploaded successfully.`
      );

      setFile(null);

      if (fileRef.current) {

        fileRef.current.value = "";

      }

      await loadDocuments();

    } catch (err) {

      setError(err.message);

    } finally {

      setUploading(false);

    }
  }


  // =====================================
  // DELETE DOCUMENT
  // =====================================

  async function deleteDocument(doc) {

    const confirmed = window.confirm(
      `Delete ${doc.filename} and its knowledge chunks?`
    );

    if (!confirmed) return;

    setDeleting(doc.id);

    setError("");
    setStatus("");

    try {

      await apiRequest(
        `/api/documents/${doc.id}`,
        {
          method: "DELETE",
        }
      );

      setStatus(
        "Document deleted successfully."
      );

      await loadDocuments();

    } catch (err) {

      setError(err.message);

    } finally {

      setDeleting(null);

    }
  }


  // =====================================
  // ASK AI QUESTION
  // =====================================

  async function askQuestion(e) {

    e.preventDefault();

    const text = question.trim();

    if (!text || loading) return;

    setMessages((prev) => [
      ...prev,
      {
        role: "user",
        text,
      },
    ]);

    setQuestion("");

    setLoading(true);

    try {

      const data = await apiRequest(
        "/api/ask",
        {
          method: "POST",

          headers: {
            "Content-Type": "application/json",
          },

          body: JSON.stringify({
            question: text,
          }),
        }
      );

      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: data.answer,
          sources: data.sources || [],
        },
      ]);

    } catch (err) {

      setMessages((prev) => [
        ...prev,
        {
          role: "error",
          text: err.message,
        },
      ]);

    } finally {

      setLoading(false);

    }
  }


  // =====================================
  // NEW CHAT
  // =====================================

  function newChat() {

    setMessages([]);

    setQuestion("");

    setPage("chat");

  }


  // =====================================
  // COPY ANSWER
  // =====================================

  async function copyAnswer(text) {

    try {

      await navigator.clipboard.writeText(text);

    } catch {

      window.alert("Unable to copy answer.");

    }
  }


  return (

    <div className="app">

      {/* SIDEBAR */}

      <aside className="sidebar">

        <div className="brand">

          <div className="logo">
            K
          </div>

          <div>
            <strong>Knowledge Inbox</strong>
            <small>AI Workspace</small>
          </div>

        </div>

        <button
          className="new-chat"
          disabled={loading}
          onClick={newChat}
        >
          + New Chat
        </button>

        <nav>

          <button
            className={`nav-button ${
              page === "chat" ? "active" : ""
            }`}
            onClick={() => setPage("chat")}
          >
            AI Assistant
          </button>

          <button
            className={`nav-button ${
              page === "documents"
                ? "active"
                : ""
            }`}
            onClick={() =>
              setPage("documents")
            }
          >
            Knowledge Library
          </button>

        </nav>

        <div className="sidebar-bottom">

          {docsLoading
            ? "Loading library..."
            : `${documents.length} Knowledge Items`}

        </div>

      </aside>


      {/* MAIN CONTENT */}

      <main className="main">

        {/* HEADER */}

        <header className="header">

          <h3>

            {page === "chat"
              ? "Knowledge Assistant"
              : "Knowledge Library"}

          </h3>

          <div className="model-name">
            Gemini AI
          </div>

        </header>


        {/* DOCUMENT LIBRARY */}

        {page === "documents" && (

          <section className="documents-page">

            <h1>Knowledge Library</h1>

            <p className="muted">
              Upload and manage your documents.
            </p>

            <form
              className="upload-box"
              onSubmit={uploadDocument}
            >

              <div className="upload-icon">
                ↑
              </div>

              <h2>Upload Documents</h2>

              <p>
                PDF, DOCX, TXT and CSV · Up to 10 MB
              </p>

              <input
                ref={fileRef}
                type="file"
                accept=".pdf,.docx,.txt,.csv"
                disabled={uploading}
                onChange={(e) =>
                  setFile(
                    e.target.files[0] || null
                  )
                }
              />

              <button
                className="primary-button"
                type="submit"
                disabled={!file || uploading}
              >

                {uploading
                  ? "Processing document..."
                  : "Upload Document"}

              </button>

            </form>

            {status && (

              <div className="success">
                {status}
              </div>

            )}

            {error && (

              <div className="error">
                {error}
              </div>

            )}

            <div className="section-title">

              <h2>All Documents</h2>

              <button
                className="secondary-button"
                onClick={loadDocuments}
                disabled={docsLoading}
              >
                Refresh
              </button>

            </div>

            {docsLoading ? (

              <p>Loading documents...</p>

            ) : documents.length === 0 ? (

              <p>No documents uploaded yet.</p>

            ) : (

              documents.map((doc) => (

                <div
                  className="document-card"
                  key={doc.id}
                >

                  <div className="file-icon">

                    {String(doc.file_type)
                      .replace(".", "")
                      .toUpperCase()}

                  </div>

                  <div className="document-info">

                    <strong>
                      {doc.filename}
                    </strong>

                    <small>

                      {doc.file_size != null
                        ? `${(
                            doc.file_size / 1024
                          ).toFixed(1)} KB`
                        : doc.file_type}

                      {" · Ready"}

                    </small>

                  </div>

                  <button
                    className="delete-button"
                    disabled={
                      uploading ||
                      deleting !== null
                    }
                    onClick={() =>
                      deleteDocument(doc)
                    }
                  >

                    {deleting === doc.id
                      ? "Deleting..."
                      : "Delete"}

                  </button>

                </div>

              ))

            )}

          </section>

        )}


        {/* AI CHAT */}

        {page === "chat" && (

          <>

            <section className="chat-area">

              {messages.length === 0 && (

                <div className="welcome">

                  <div className="ai-icon">
                    ✦
                  </div>

                  <h1>Ask your knowledge.</h1>

                  <p>
                    Get intelligent answers from
                    your knowledge documents.
                  </p>

                  <button
                    className="secondary-button"
                    onClick={() =>
                      setPage("documents")
                    }
                  >
                    Upload Documents
                  </button>

                  <div className="suggestions">

                    {[
                      "Explain the key points in my documents.",
                      "What information is available?",
                      "Summarize the relevant information.",
                    ].map((text) => (

                      <button
                        key={text}
                        onClick={() =>
                          setQuestion(text)
                        }
                      >
                        {text}
                      </button>

                    ))}

                  </div>

                </div>

              )}


              {/* CHAT MESSAGES */}

              {messages.map((message, index) => (

                <article
                  className={`message ${message.role}`}
                  key={index}
                >

                  <div className="message-header">

                    <strong className="message-label">

                      {message.role === "user"
                        ? "You"
                        : message.role === "error"
                        ? "Error"
                        : "AI Assistant"}

                    </strong>

                    {message.role === "assistant" && (

                      <button
                        className="copy-button"
                        onClick={() =>
                          copyAnswer(message.text)
                        }
                      >
                        Copy
                      </button>

                    )}

                  </div>


                  {/* MARKDOWN ANSWER */}

                  {message.role === "assistant" ? (

                    <div className="answer-markdown">

                      <ReactMarkdown
                        remarkPlugins={[remarkGfm]}
                        skipHtml
                      >
                        {message.text}
                      </ReactMarkdown>

                    </div>

                  ) : (

                    <p>{message.text}</p>

                  )}


                  {/* COLLAPSIBLE SOURCES */}

                  {message.sources?.length > 0 && (

                    <details className="sources">

                      <summary>

                        Sources ({message.sources.length})

                      </summary>

                      <div className="source-list">

                        {message.sources.map(
                          (source, i) => (

                            <div
                              className="source-card"
                              key={i}
                            >

                              <div className="source-header">

                                <strong>
                                  Source {i + 1}
                                </strong>

                                {typeof source.score ===
                                  "number" && (

                                  <span className="score">

                                    Score:{" "}
                                    {source.score.toFixed(4)}

                                  </span>

                                )}

                              </div>

                              <p>{source.content}</p>

                            </div>

                          )
                        )}

                      </div>

                    </details>

                  )}

                </article>

              ))}


              {/* LOADING */}

              {loading && (

                <div className="loading">

                  <div className="spinner"></div>

                  Searching knowledge and generating answer...

                </div>

              )}

              <div ref={chatEnd}></div>

            </section>


            {/* QUESTION INPUT */}

            <footer className="footer">

              <form
                className="input-box"
                onSubmit={askQuestion}
              >

                <input
                  value={question}
                  placeholder="Ask anything about your documents..."
                  onChange={(e) =>
                    setQuestion(e.target.value)
                  }
                />

                <button
                  className="primary-button"
                  type="submit"
                  disabled={
                    loading || !question.trim()
                  }
                >

                  {loading
                    ? "Wait..."
                    : "Ask ↑"}

                </button>

              </form>

              <small>
                AI answers are based on retrieved knowledge.
              </small>

            </footer>

          </>

        )}

      </main>

    </div>

  );
}