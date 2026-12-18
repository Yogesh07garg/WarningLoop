import { useRef, useState } from "react";
import { MessagesSquare } from "lucide-react";
type Topic = [string, RegExp, string, string];
export function Guide({
  role,
  stale,
  topics,
}: {
  role: string;
  stale: boolean;
  topics: Topic[];
}) {
  const modal = useRef<HTMLDialogElement>(null);
  const [question, setQuestion] = useState("");
  const [asked, ask] = useState("");
  const topic =
    topics.find(([title]) => title === asked) ??
    topics.find(([, pattern]) => pattern.test(asked));
  const workflowOnly =
    role === "household" ||
    topic?.[3] === "location" ||
    topic?.[3] === "controls" ||
    topic?.[0].startsWith("Why did");
  return (
    <div className="guide">
      <button onClick={() => modal.current?.showModal()}>
        <MessagesSquare size={19} /> Guided assistant
      </button>
      <dialog
        aria-label="WarningLoop Assistant"
        ref={modal}
        onClose={() => {
          ask("");
          setQuestion("");
        }}
      >
        <button className="float-right" onClick={() => modal.current?.close()}>
          Close
        </button>
        <small>Guided assistant</small>
        <h2>WarningLoop Assistant</h2>
        <p>
          Read-only · {role} drill screen and workflow guide. English keyword
          matching. Questions stay here.
        </p>
        {topics.map(([q]) => (
          <button
            key={q}
            onClick={() => {
              ask(q);
              setQuestion("");
            }}
          >
            {q}
          </button>
        ))}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            ask(question.trim());
            setQuestion("");
          }}
        >
          <input
            aria-label="Ask about this drill"
            required
            maxLength={160}
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Ask about this drill"
          />
          <button className="primary">Ask</button>
        </form>
        <div aria-live="polite">
          {stale && (
            <strong>
              Cached or pending · current information unavailable. Reconnect and
              check for saved changes.
            </strong>
          )}
          {asked && (
            <>
              <p>{asked}</p>
              {!topic ||
              /medical|weather|forecast|safe|evacuat|dispatch|medicine|address|phone|diagnos|emergency|temperature|password|token|coordinates|send a/i.test(
                asked,
              ) ? (
                <p>
                  I can’t verify that. Choose a question above for help with
                  this screen.
                </p>
              ) : (
                <>
                  {(!stale || workflowOnly) && <p>{topic[2]}</p>}
                  <button
                    onClick={() => {
                      modal.current?.close();
                      const el = document.getElementById(topic[3]);
                      el?.focus();
                      el?.scrollIntoView({ block: "start" });
                    }}
                  >
                    Go to {topic[3]}
                  </button>
                </>
              )}
            </>
          )}
        </div>
      </dialog>
    </div>
  );
}
