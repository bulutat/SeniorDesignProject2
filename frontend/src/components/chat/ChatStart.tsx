import type { ReactNode } from "react";
import { useI18n } from "../../i18n";
import type { QuickAction } from "../../types";
import { BoltIcon, CompareIcon, SavingsIcon, StarIcon } from "./icons";
import LeafMark from "./LeafMark";

const ACTIONS: [QuickAction, () => ReactNode][] = [
  ["energy", BoltIcon], ["rating", StarIcon], ["value", SavingsIcon], ["compare", CompareIcon],
];

interface Props {
  categoryName: string;
  canAsk: boolean; // free questions work right now
  pending: boolean;
  onQuick: (action: QuickAction) => void;
  onAsk: (question: string) => void;
}

// The empty chat: what it can do, shown as things to press.
export default function ChatStart({ categoryName, canAsk, pending, onQuick, onAsk }: Props) {
  const { t } = useI18n();
  return (
    <div className="chat-start">
      <LeafMark className="large" network />
      <h3>{t.chat.welcome}</h3>
      <p>{t.chat.intro}</p>
      {canAsk && (
        <>
          <h4>{t.chat.examplesTitle}</h4>
          <ul className="chat-options">
            {t.chat.examples(categoryName).map((question) => (
              <li key={question}>
                <button type="button" disabled={pending} onClick={() => onAsk(question)}>{question}</button>
              </li>
            ))}
          </ul>
        </>
      )}
      <h4>{t.chat.quickTitle}</h4>
      <ul className="chat-options">
        {ACTIONS.map(([action, Icon]) => (
          <li key={action}>
            <button type="button" disabled={pending} onClick={() => onQuick(action)}>
              <Icon />{t.chat.actions[action]}
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}
