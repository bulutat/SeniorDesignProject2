import type { ReactNode } from "react";
import { shortName } from "../../compareDetails";
import type { ProductDetail } from "../../types";

interface Props {
  corner: string; // what the rows are
  items: ProductDetail[];
  note?: (p: ProductDetail) => string; // after the product's short name
  children: ReactNode; // the rows
}

// One table of the detailed comparison: a column per product, always in the same order.
export default function CompareGrid({ corner, items, note, children }: Props) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th scope="col">{corner}</th>
            {items.map((p, i) => (
              <th key={p.id} scope="col">{shortName(p, i)}{note && <span className="muted">, {note(p)}</span>}</th>
            ))}
          </tr>
        </thead>
        <tbody>{children}</tbody>
      </table>
    </div>
  );
}
