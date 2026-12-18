import { useEffect, useRef, useState } from "react";

// Android engines can discard a paused utterance. Replay one whole sentence.
export function useSpeech(text: string, hindi: boolean) {
  const [audio, setAudio] = useState("Listen"),
    [message, say] = useState("");
  const current = useRef<SpeechSynthesisUtterance | null>(null),
    index = useRef(0),
    timer = useRef(0);
  function cancel() {
    window.clearTimeout(timer.current);
    const active = current.current;
    current.current = null;
    if (active) window.speechSynthesis?.cancel();
  }
  function stopAudio() {
    cancel();
    index.current = 0;
    setAudio("Listen");
    say("");
  }
  useEffect(() => {
    stopAudio();
    return cancel;
  }, [text, hindi]);
  function toggle() {
    if (audio === "Pause") {
      cancel();
      setAudio("Resume");
      say("Paused. Resume repeats this sentence.");
      return;
    }
    const sentences = text.split(/(?<=[.!?।])\s+/u);
    function speak() {
      const u = new SpeechSynthesisUtterance(sentences[index.current]);
      current.current = u;
      u.lang = hindi ? "hi-IN" : "en-IN";
      setAudio("Starting…");
      say("Waiting for speech…");
      function failed() {
        if (current.current !== u) return;
        stopAudio();
        say("Audio unavailable. Read the transcript or try Listen again.");
      }
      timer.current = window.setTimeout(failed, 8000);
      u.onstart = () => {
        if (current.current === u) {
          clearTimeout(timer.current);
          setAudio("Pause");
          say("");
        }
      };
      u.onerror = failed;
      u.onend = () => {
        if (current.current !== u) return;
        clearTimeout(timer.current);
        current.current = null;
        if (++index.current < sentences.length) speak();
        else stopAudio();
      };
      try {
        speechSynthesis.speak(u);
      } catch {
        failed();
      }
    }
    speak();
  }
  return { audio, message, toggle, stopAudio };
}
