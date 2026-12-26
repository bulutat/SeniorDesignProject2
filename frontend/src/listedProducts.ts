// The server answers the assistant with our default score. A product that is on the page is shown as
// the list shows it, with the user's own priorities and tariffs. Which products an answer picks, and
// their order, stay the server's.
export function asListed<P extends { id: string }>(products: P[], listed: P[]): P[] {
  const onPage = new Map(listed.map((p) => [p.id, p]));
  return products.map((p) => onPage.get(p.id) ?? p);
}
