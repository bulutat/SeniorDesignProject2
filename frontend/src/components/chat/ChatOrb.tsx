import { useEffect, useRef, useState } from "react";
import { noMotion } from "../../motion";
import { hasWebGL } from "../../scene3d/webgl";

// Decoration only: left out for people who asked for less motion, and without WebGL.
export default function ChatOrb() {
  const [wanted] = useState(() => !noMotion() && hasWebGL());
  const host = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!wanted) return;
    let stop: (() => void) | undefined;
    let gone = false;
    import("./orbScene")
      .then(({ startOrb }) => {
        if (!gone && host.current) stop = startOrb(host.current);
      })
      .catch(() => undefined); // without it the chat works as before
    return () => {
      gone = true;
      stop?.();
    };
  }, [wanted]);

  return wanted ? <div ref={host} className="chat-orb" aria-hidden="true" /> : null;
}
