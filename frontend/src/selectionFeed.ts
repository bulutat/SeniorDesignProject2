// While the assistant is open, its answer about the selected products follows the selection on the
// page. This decides what that does to the conversation.

interface Message { id: number; selection?: unknown } // `selection`: an answer about the selection

// `turn` is the question and answer about the new selection, null when nothing is selected.
export function followSelection<M extends Message>(messages: M[], turn: [M, M] | null, count: number): M[] {
  if (messages[messages.length - 1]?.selection) {
    const rest = messages.slice(0, -2);
    if (!turn) return rest;
    const [asked, answered] = messages.slice(-2);
    // The same ids: only what the answer says changes on screen, not the whole conversation.
    return [...rest, { ...turn[0], id: asked.id }, { ...turn[1], id: answered.id }];
  }
  // A conversation that has moved on is only interrupted by a comparison.
  if (!turn || (messages.length > 0 && count < 2)) return messages;
  return [...messages, ...turn];
}
