import { forwardRef } from "react";
import { useI18n } from "../i18n";
import IntroFlow from "./IntroFlow";

interface Props {
  leaving: boolean; // a product was selected: fades out before its details appear
  onHowToRead: () => void;
}

// What the site does, shown beside the list until a product is selected.
const Intro = forwardRef<HTMLElement, Props>(function Intro({ leaving, onHowToRead }, ref) {
  const { t } = useI18n();
  return (
    <aside ref={ref} className={leaving ? "detail empty leaving" : "detail empty"}>
      <h2>{t.intro.title}</h2>
      <p>{t.intro.text}</p>
      <IntroFlow />
      <dl>
        {t.intro.points.map(([name, text]) => (
          <div key={name}><dt>{name}</dt><dd>{text}</dd></div>
        ))}
      </dl>
      <p className="intro-next">{t.app.pickProduct}</p>
      <button type="button" className="link" onClick={onHowToRead}>{t.app.howToRead}</button>
    </aside>
  );
});

export default Intro;
