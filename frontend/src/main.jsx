import React, { useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import "./styles.css";

const API_URL = "http://localhost:8000";

function App() {
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState("");
  const [sources, setSources] = useState([]);
  const [status, setStatus] = useState("");
  const [recording, setRecording] = useState(false);
  const [pdf, setPdf] = useState(null);
  const mediaRecorder = useRef(null);
  const chunks = useRef([]);

  async function uploadDocument(event) {
    event.preventDefault();
    if (!pdf) return;
    setStatus("Uploading and indexing document...");
    const form = new FormData();
    form.append("file", pdf);
    const response = await fetch(`${API_URL}/api/documents/upload`, {
      method: "POST",
      body: form,
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Upload failed");
    setStatus(`Document ready: ${data.chunk_count} text sections indexed.`);
  }

  async function askQuestion(event) {
    event.preventDefault();
    setStatus("Searching...");
    setAnswer("");
    setSources([]);
    const form = new FormData();
    form.append("question", question);
    const response = await fetch(`${API_URL}/api/assistant/ask`, {
      method: "POST",
      body: form,
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Question failed");
    setAnswer(data.answer);
    setSources(data.sources || []);
    setStatus("Answer ready.");
  }

  async function startRecording() {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    mediaRecorder.current = new MediaRecorder(stream);
    chunks.current = [];
    mediaRecorder.current.ondataavailable = (event) => {
      if (event.data.size) chunks.current.push(event.data);
    };
    mediaRecorder.current.onstop = sendRecording;
    mediaRecorder.current.start();
    setRecording(true);
  }

  function stopRecording() {
    mediaRecorder.current?.stop();
    setRecording(false);
  }

  async function sendRecording() {
    setStatus("Transcribing and searching...");
    const blob = new Blob(chunks.current, { type: "audio/webm" });
    const form = new FormData();
    form.append("audio", blob, "question.webm");
    const response = await fetch(`${API_URL}/api/assistant/voice`, {
      method: "POST",
      body: form,
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Voice question failed");
    setQuestion(data.question || "");
    setAnswer(data.answer);
    setSources(data.sources || []);
    if (data.audio) {
      const audio = new Audio(data.audio);
      audio.play();
    }
    setStatus("Voice answer ready.");
  }

  return (
    <main>
      <h1>UniVoice Campus</h1>

      <section aria-labelledby="upload-heading">
        <h2 id="upload-heading">University document</h2>
        <form onSubmit={uploadDocument}>
          <label htmlFor="pdf">Choose a PDF</label>
          <input
            id="pdf"
            type="file"
            accept="application/pdf"
            onChange={(event) => setPdf(event.target.files?.[0] || null)}
          />
          <button type="submit" disabled={!pdf}>Upload document</button>
        </form>
      </section>

      <section aria-labelledby="question-heading">
        <h2 id="question-heading">Ask in Amharic</h2>
        <form onSubmit={askQuestion}>
          <label htmlFor="question">Your question</label>
          <textarea
            id="question"
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            lang="am"
            rows="3"
          />
          <div className="actions">
            <button type="submit" disabled={!question.trim()}>Ask</button>
            <button
              type="button"
              onClick={recording ? stopRecording : startRecording}
              aria-pressed={recording}
            >
              {recording ? "Stop recording" : "Record voice"}
            </button>
          </div>
        </form>
      </section>

      <p className="status" role="status" aria-live="polite">{status}</p>

      {answer && (
        <section aria-labelledby="answer-heading">
          <h2 id="answer-heading">Answer</h2>
          <p className="answer" lang="am">{answer}</p>
          {sources.length > 0 && (
            <>
              <h3>Sources</h3>
              <ul>
                {sources.map((source, index) => (
                  <li key={index}>
                    {source.filename}, page {source.page}
                  </li>
                ))}
              </ul>
            </>
          )}
        </section>
      )}
    </main>
  );
}

createRoot(document.getElementById("root")).render(<App />);
