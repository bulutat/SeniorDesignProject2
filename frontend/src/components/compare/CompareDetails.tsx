import { sameCategory, winners } from "../../compareDetails";
import type { Criterion, ProductDetail, ProductSummary } from "../../types";
import AllValues from "./AllValues";
import CompareHeads from "./CompareHeads";
import CostBars from "./CostBars";
import CriteriaBars from "./CriteriaBars";
import PriceScoreChart from "./PriceScoreChart";
import ReviewTopics from "./ReviewTopics";

interface Props {
  items: ProductDetail[];
  criteria: Criterion[];
  products: ProductSummary[]; // the list on the page: the whole category, without the filters
}

// The detailed comparison (decision 35): the same products and numbers as the summary table, with charts.
export default function CompareDetails({ items, criteria, products }: Props) {
  const wins = winners(items);
  const listed = sameCategory(items, products);
  return (
    <div className="compare-details">
      <CompareHeads items={items} listed={listed} wins={wins} />
      <CriteriaBars items={items} criteria={criteria} />
      <div className="compare-pair">
        <CostBars items={items} />
        {listed.length > 0 && <PriceScoreChart items={items} listed={listed} />}
      </div>
      <ReviewTopics items={items} />
      <AllValues items={items} wins={wins} />
    </div>
  );
}
