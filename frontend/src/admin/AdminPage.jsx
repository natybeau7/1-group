import { Fragment, useEffect, useState } from "react";
import { deleteDocument, listChunks, listDocuments, login, uploadDocument } from "../api";
import { DOCUMENT_TYPES, libraryMessage } from "../documentTypes";

export default function AdminPage() {
  const [token, setToken] = useState(() => sessionStorage.getItem("adminToken") || "");
  const [password, setPassword] = useState("");
  const [username, setUsername] = useState("");
  const [documents, setDocuments] = useState([]);
  const [file, setFile] = useState(null);
  const [type, setType] = useState("Exams");
  const [status, setStatus] = useState("");
  const [openId, setOpenId] = useState("");
  const [passages, setPassages] = useState([]);

  async function refresh(activeToken = token) {
    const rows = await listDocuments(activeToken);
    setDocuments(rows);
  }

  useEffect(() => {
    if (!token) return;
    refresh(token).catch((error) => setStatus(libraryMessage(error)));
  }, [token]);

  async function submitLogin(event) {
    event.preventDefault();
    setStatus("Checking password...");
    try {
      const data = await login(username, password);
      sessionStorage.setItem("adminToken", data.token);
      setToken(data.token);
      setUsername("");
      setPassword("");
      setStatus("Signed in.");
    } catch (error) {
      setStatus(error.message);
    }
  }

  function signOut() {
    sessionStorage.removeItem("adminToken");
    setToken("");
    setDocuments([]);
    setStatus("Signed out.");
  }

  async function submitUpload(event) {
    event.preventDefault();
    if (!file) return;
    setStatus("Uploading and indexing...");
    try {
      const data = await uploadDocument(token, file, type);
      setFile(null);
      event.target.reset();
      await refresh();
      setStatus(data.status === "indexed" ? "Document indexed." : "Document could not be indexed.");
    } catch (error) {
      setStatus(error.message);
      refresh().catch(() => {});
    }
  }

  async function remove(document) {
    const confirmed = window.confirm(`Delete ${document.name}?`);
    if (!confirmed) return;
    setStatus("Deleting...");
    try {
      await deleteDocument(token, document.id);
      await refresh();
      setStatus("Document deleted.");
    } catch (error) {
      setStatus(error.message);
    }
  }

  async function showPassages(document) {
    if (openId === document.id) {
      setOpenId("");
      setPassages([]);
      return;
    }
    setStatus("Loading embedded text...");
    try {
      const rows = await listChunks(token, document.id);
      setOpenId(document.id);
      setPassages(rows);
      setStatus(rows.length ? `${rows.length} embedded passages from ${document.name}.` : "This file has no embedded text.");
    } catch (error) {
      setStatus(error.message);
    }
  }

  if (!token) {
    return (
      <main>
        <section className="login-card">
          <img className="login-logo" src="/hawassa-logo.jpg" alt="" />
          <h1>Admin login</h1>
          <p>Sign in to upload Hawassa University documents.</p>
          <form onSubmit={submitLogin}>
          <label htmlFor="username">Username</label>
          <input
            id="username"
            type="text"
            value={username}
            onChange={(event) => setUsername(event.target.value)}
            autoComplete="username"
            required
          />
          <label htmlFor="password">Password</label>
          <input
            id="password"
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            autoComplete="current-password"
            required
          />
          <button type="submit">Sign in</button>
        </form>
        <p className="status" role="status" aria-live="polite">{status}</p>
        </section>
      </main>
    );
  }

  return (
    <main>
      <div className="title-row">
        <div>
          <p className="eyebrow">Document library</p>
          <h1>What the assistant can answer from</h1>
        </div>
        <button type="button" className="secondary" onClick={signOut}>Sign out</button>
      </div>

      <section aria-labelledby="types-heading">
        <h2 id="types-heading">Document types</h2>
        <div className="type-grid">
          {DOCUMENT_TYPES.map((item) => (
            <article key={item.id} className="type-card">
              <strong>{item.title}</strong>
              <p>{item.detail}</p>
            </article>
          ))}
        </div>
      </section>

      <section aria-labelledby="upload-heading">
        <h2 id="upload-heading">Upload a PDF</h2>
        <form onSubmit={submitUpload}>
          <label htmlFor="pdf">PDF file</label>
          <input
            id="pdf"
            type="file"
            accept="application/pdf"
            onChange={(event) => setFile(event.target.files?.[0] || null)}
          />
          <label htmlFor="doc-type">Type</label>
          <select id="doc-type" value={type} onChange={(event) => setType(event.target.value)}>
            {DOCUMENT_TYPES.map((item) => (
              <option key={item.id} value={item.id}>{item.title}</option>
            ))}
          </select>
          <button type="submit" disabled={!file}>Upload and index</button>
        </form>
      </section>

      <section aria-labelledby="manage-heading">
        <div className="title-row">
          <h2 id="manage-heading">Manage documents</h2>
          <button type="button" className="secondary" onClick={() => refresh().catch((error) => setStatus(error.message))}>
            Refresh
          </button>
        </div>
        {documents.length === 0 ? (
          <p>No documents uploaded yet.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Document</th>
                <th>Type</th>
                <th>Status</th>
                <th>Embedded text</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {documents.map((document) => (
                <Fragment key={document.id}>
                <tr>
                  <td>{document.name}</td>
                  <td>{document.type}</td>
                  <td>
                    <span className={`badge ${document.status}`}>{document.status}</span>
                    {document.error ? <span className="error-text">{document.error}</span> : null}
                  </td>
                  <td>
                    <button type="button" className="secondary" onClick={() => showPassages(document)}>
                      {openId === document.id ? "Hide text" : "Show embedded text"}
                    </button>
                  </td>
                  <td>
                    <button type="button" className="danger" onClick={() => remove(document)}>
                      Delete
                    </button>
                  </td>
                </tr>
                {openId === document.id && (
                  <tr>
                    <td colSpan="5">
                      {passages.length === 0 ? (
                        <p className="empty">No passages were stored for this file.</p>
                      ) : (
                        passages.map((passage) => (
                          <article key={passage.id} className="passage">
                            <strong>{document.name}</strong> · {document.type} · page {passage.page}
                            <p>{passage.content}</p>
                          </article>
                        ))
                      )}
                    </td>
                  </tr>
                )}
                </Fragment>
              ))}
            </tbody>
          </table>
        )}
      </section>
      <p className="status" role="status" aria-live="polite">{status}</p>
    </main>
  );
}
