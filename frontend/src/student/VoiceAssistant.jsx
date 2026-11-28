import { useEffect, useRef, useState } from "react";
import { askQuestion, askVoice, listIndexedDocuments, welcome } from "../api";
import { DOCUMENT_TYPES, libraryMessage } from "../documentTypes";
import Conversation from "./Conversation";

function beep(frequency, duration) {
  try {
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    const context = new AudioCtx();
    const oscillator = context.createOscillator();
    const gain = context.createGain();
    oscillator.frequency.value = frequency;
    gain.gain.value = 0.1;
    oscillator.connect(gain);
    gain.connect(context.destination);
    oscillator.start();
    setTimeout(() => {
      oscillator.stop();
      context.close();
    }, duration);
  } catch {
    // Sound cues are a bonus; ignore devices that block them.
  }
}

function speakEnglish(text, onEnd) {
  if (!("speechSynthesis" in window)) return false;
  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = "en-US";
  const voice = window.speechSynthesis.getVoices().find((item) => item.lang?.startsWith("en"));
  if (voice) utterance.voice = voice;
  utterance.onend = onEnd;
  utterance.onerror = onEnd;
  window.speechSynthesis.speak(utterance);
  return true;
}

export default function VoiceAssistant() {
  const [lang, setLang] = useState("am");
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState([]);
  const [status, setStatus] = useState("Ready. Press Space or tap ASK, then speak.");
  const [recording, setRecording] = useState(false);
  const [library, setLibrary] = useState([]);
  const [libraryNote, setLibraryNote] = useState("");
  const recorder = useRef(null);
  const chunks = useRef([]);
  const audioRef = useRef(null);
  const lastSpoken = useRef(null);

  useEffect(() => {
    listIndexedDocuments()
      .then(setLibrary)
      .catch((error) => setLibraryNote(libraryMessage(error)));
  }, []);

  function historyPayload(items) {
    return items
      .filter((item) => item.role === "user" || item.role === "assistant")
      .slice(-8)
      .map(({ role, content }) => ({ role, content }));
  }

  function stopSpeaking() {
    audioRef.current?.pause();
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
  }

  function speak(item, doneStatus = "Ready. Press Space or tap ASK.") {
    stopSpeaking();
    lastSpoken.current = item;
    const done = () => setStatus(doneStatus);
    if (item.audio_b64) {
      const audio = new Audio(`data:${item.mime || "audio/mpeg"};base64,${item.audio_b64}`);
      audioRef.current = audio;
      audio.onended = done;
      audio.play().catch(done);
      setStatus("Speaking…");
      return true;
    }
    if (item.lang === "en" && speakEnglish(item.text, done)) {
      setStatus("Speaking…");
      return true;
    }
    return false;
  }

  async function playWelcome() {
    setStatus("Loading instructions…");
    try {
      const data = await welcome(lang);
      setMessages((current) => [...current, { role: "assistant", content: data.answer, sources: [] }]);
      if (!speak({ text: data.answer, audio_b64: data.audio_b64, mime: data.mime, lang })) {
        setStatus(data.answer);
      }
    } catch (error) {
      setStatus(error.message);
    }
  }

  async function submitText(event) {
    event.preventDefault();
    const text = question.trim();
    if (!text) return;
    const prior = messages;
    setMessages([...prior, { role: "user", content: text }]);
    setQuestion("");
    setStatus("Thinking…");
    try {
      const data = await askQuestion(text, lang, historyPayload(prior));
      setMessages((current) => [...current, { role: "assistant", content: data.answer, sources: data.sources || [], found: data.found }]);
      const doneStatus = data.found ? "Answer ready." : "Not found in the documents.";
      if (!speak({ text: data.answer, audio_b64: data.audio_b64, mime: data.mime, lang }, doneStatus)) {
        setStatus(doneStatus);
      }
    } catch (error) {
      setStatus(error.message);
    }
  }

  async function startRecording() {
    stopSpeaking();
    let stream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch {
      setStatus("The microphone is blocked. Allow microphone access in the browser, or type your question below.");
      return;
    }
    const mediaRecorder = new MediaRecorder(stream);
    chunks.current = [];
    mediaRecorder.ondataavailable = (event) => {
      if (event.data.size) chunks.current.push(event.data);
    };
    mediaRecorder.onstop = () => {
      stream.getTracks().forEach((track) => track.stop());
      sendRecording();
    };
    recorder.current = mediaRecorder;
    mediaRecorder.start();
    beep(880, 140);
    setRecording(true);
    setStatus("Listening… speak now. Press Space or tap STOP when you finish.");
  }

  function stopRecording() {
    recorder.current?.stop();
    beep(520, 140);
    setRecording(false);
    setStatus("Thinking…");
  }

  function toggleRecording() {
    if (recording) stopRecording();
    else startRecording();
  }

  async function sendRecording() {
    const blob = new Blob(chunks.current, { type: "audio/webm" });
    const prior = messages;
    try {
      const data = await askVoice(blob, lang, historyPayload(prior));
      setMessages([
        ...prior,
        { role: "user", content: data.transcript },
        { role: "assistant", content: data.answer, sources: data.sources || [], found: data.found },
      ]);
      const doneStatus = data.found ? "Answer ready." : "Not found in the documents.";
      const spoken = speak({ text: data.answer, audio_b64: data.audio_b64, mime: data.mime, lang }, doneStatus);
      if (!spoken) setStatus(`${doneStatus} Voice playback was unavailable, please read the answer on screen.`);
    } catch (error) {
      setStatus(error.message);
    }
  }

  function repeat() {
    if (lastSpoken.current) speak(lastSpoken.current);
  }

  function stopAudio() {
    stopSpeaking();
    setStatus("Stopped. Press Space or tap ASK.");
  }

  useEffect(() => {
    function onKeyDown(event) {
      const tag = event.target?.tagName;
      const typing = ["INPUT", "TEXTAREA", "SELECT", "BUTTON", "SUMMARY"].includes(tag);
      if (event.code === "Space" && !typing) {
        event.preventDefault();
        toggleRecording();
      } else if (event.key === "Escape") {
        stopAudio();
      }
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  });

  const lastAnswerIndex = [...messages].map((item) => item.role).lastIndexOf("assistant");
  const latest = lastAnswerIndex >= 0 ? messages[lastAnswerIndex] : null;
  const latestQuestion =
    lastAnswerIndex > 0 && messages[lastAnswerIndex - 1].role === "user" ? messages[lastAnswerIndex - 1] : null;

  return (
    <main className="voice-first">
      <h1>ASK UNIVOICE</h1>

      <div className="language-switch" role="group" aria-label="Language">
        <button type="button" aria-pressed={lang === "am"} onClick={() => setLang("am")}>
          አማርኛ Amharic
        </button>
        <button type="button" aria-pressed={lang === "en"} onClick={() => setLang("en")}>
          English
        </button>
      </div>

      <button
        type="button"
        className="mic"
        aria-label={recording ? "Stop recording and send your question" : "Ask by voice. Press to start recording"}
        aria-pressed={recording}
        onClick={toggleRecording}
      >
        {recording ? "STOP" : "ASK"}
      </button>
      <p className="keys">Press <kbd>Space</kbd> to ask or send · <kbd>Esc</kbd> to stop the voice</p>

      <p className="status large" role="status" aria-live="polite">{status}</p>

      <div className="voice-actions">
        <button type="button" onClick={repeat} disabled={!lastSpoken.current}>Repeat answer</button>
        <button type="button" className="secondary" onClick={stopAudio}>Stop voice</button>
        <button type="button" className="secondary" onClick={playWelcome}>Hear instructions</button>
      </div>

      <section className="answer-card" aria-label="Latest answer" aria-live="polite">
        {latest ? (
          <>
            {latestQuestion && <p className="you-asked">You asked: {latestQuestion.content}</p>}
            <p className="answer-text" lang={lang}>{latest.content}</p>
            {latest.sources?.length > 0 && (
              <p className="answer-source">
                From: {[...new Set(latest.sources.map((source) => `${source.name} (page ${source.page})`))].join(", ")}
              </p>
            )}
          </>
        ) : (
          <p className="answer-text muted">Your answer will appear here and be read aloud.</p>
        )}
      </section>

      <details className="more">
        <summary>Type a question instead</summary>
        <form onSubmit={submitText}>
          <label htmlFor="question">Your question</label>
          <textarea
            id="question"
            rows="3"
            lang={lang}
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
          />
          <button type="submit" disabled={!question.trim()}>Send</button>
        </form>
      </details>

      <details className="more">
        <summary>Documents the assistant can answer from</summary>
        <div className="type-grid">
          {DOCUMENT_TYPES.map((item) => (
            <article key={item.id} className="type-card">
              <strong>{item.title}</strong>
              <p>{item.detail}</p>
            </article>
          ))}
        </div>
        {library.length === 0 ? (
          <p className="empty">{libraryNote || "No document has been embedded yet."}</p>
        ) : (
          <div className="recent" tabIndex={0} aria-label="Uploaded files. Hover or focus to see all files.">
            <p className="recent-label">Most recent upload</p>
            <article className="library-card">
              <strong>{library[0].name}</strong>
              <p>{library[0].type} · embedded for answers</p>
            </article>
            <p className="recent-hint">
              {library.length > 1 ? `Hover to see all ${library.length} files` : "1 file embedded"}
            </p>
            {library.length > 1 && (
              <div className="recent-all">
                {library.map((document) => (
                  <article key={`${document.name}-${document.created_at}`} className="library-card">
                    <strong>{document.name}</strong>
                    <p>{document.type} · embedded for answers</p>
                  </article>
                ))}
              </div>
            )}
          </div>
        )}
      </details>

      {messages.length > 0 && (
        <details className="more">
          <summary>Conversation history</summary>
          <Conversation messages={messages} />
        </details>
      )}
    </main>
  );
}
