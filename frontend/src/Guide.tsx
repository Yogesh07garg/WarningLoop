import { useRef, useState } from "react";
import {
  MessagesSquare,
  MessageCircleQuestion,
  ArrowRight,
} from "lucide-react";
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
  const answer = useRef<HTMLDivElement>(null);
  function respond(text: string) {
    if (!text.trim()) return;
    ask(text.trim());
    setQuestion("");
    requestAnimationFrame(() => {
      answer.current?.focus({ preventScroll: true });
      answer.current?.scrollIntoView({ block: "nearest" });
    });
  }
  function dismiss() {
    const dialog = modal.current;
    if (!dialog) return;
    if (
      matchMedia("(prefers-reduced-motion: reduce)").matches ||
      !dialog.animate
    ) {
      dialog.close();
      return;
    }
    const exit = dialog.animate(
      [{ opacity: 1 }, { opacity: 0, transform: "translateY(6px)" }],
      { duration: 140, easing: "ease-in" },
    );
    exit.onfinish = () => dialog.close();
  }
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
        onCancel={(e) => {
          e.preventDefault();
          dismiss();
        }}
        onClose={() => {
          ask("");
          setQuestion("");
        }}
      >
        <div className="guide-title">
          <MessageCircleQuestion aria-hidden="true" />
          <h2>WarningLoop Assistant</h2>
          <button onClick={dismiss}>Close</button>
        </div>
        <div className="conversation">
          <p>
            Read-only · {role} drill screen and workflow guide. English keyword
            matching. Questions stay here.
          </p>
          <strong>Suggested questions</strong>
          <div className="suggestions">
            {topics.map(([q]) => (
              <button key={q} onClick={() => respond(q)}>
                {q}
              </button>
            ))}
          </div>
          <div ref={answer} tabIndex={-1} aria-live="polite">
            {stale && (
              <strong>
                Cached or pending · current information unavailable. Reconnect
                and check for saved changes.
              </strong>
            )}
            {asked && (
              <>
                <p className="question">{asked}</p>
                <div className="reply">
                  <MessageCircleQuestion size={22} aria-label="Assistant" />
                  <div>
                    {!topic ||
                    /medical|weather|forecast|safe|evacuat|dispatch|medicine|address|phone|diagnos|emergency|temperature|password|token|coordinates|send a/i.test(
                      asked,
                    ) ? (
                      <p>
                        I can’t verify that. Choose a question above for help
                        with this screen.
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
                          Go to {topic[3]}{" "}
                          <ArrowRight size={18} aria-hidden="true" />
                        </button>
                      </>
                    )}
                  </div>
                </div>
              </>
            )}
          </div>
        </div>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            respond(question);
          }}
        >
          <input
            enterKeyHint="send"
            aria-label="Ask about this drill"
            required
            maxLength={160}
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Ask about this drill"
          />
          <button className="primary">Ask</button>
        </form>
      </dialog>
    </div>
  );
}
