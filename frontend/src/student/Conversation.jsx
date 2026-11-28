export default function Conversation({ messages }) {
  if (messages.length === 0) return null;
  return (
    <ol className="conversation">
      {messages.map((message, index) => (
        <li key={index} className={message.role}>
          <span>{message.role === "user" ? "You" : "Assistant"}</span>
          <p>{message.content}</p>
          {message.sources?.length > 0 && (
            <div className="sources">
              <p className="source-label">Taken from these embedded documents</p>
              {message.sources.map((source, sourceIndex) => (
                <article key={sourceIndex} className="source-card">
                  <header>
                    <strong>{source.name}</strong>
                    <span>{source.type || "Document"} · page {source.page}</span>
                  </header>
                  <p>{source.content}</p>
                </article>
              ))}
            </div>
          )}
        </li>
      ))}
    </ol>
  );
}
