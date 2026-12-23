import type { ReactNode } from "react";

interface Props {
  title: string;
  intro?: string; // how to read what is below, in the same band as the title
  action?: ReactNode;
  children: ReactNode;
}

// One boxed part of the detailed comparison: a band with its title and explanation, then the content.
export default function Panel({ title, intro, action, children }: Props) {
  return (
    <section className="panel">
      <div className="panel-head">
        <div>
          <h3>{title}</h3>
          {intro && <p>{intro}</p>}
        </div>
        {action}
      </div>
      <div className="panel-body">{children}</div>
    </section>
  );
}
