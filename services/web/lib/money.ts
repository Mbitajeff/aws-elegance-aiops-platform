/** Kenya shillings are whole numbers. Format only at the edge, for people. */
export function formatKes(amount: number): string {
  if (!Number.isInteger(amount)) throw new TypeError("amount must be whole shillings");
  const sign = amount < 0 ? "-" : "";
  return `${sign}KSh ${Math.abs(amount).toLocaleString("en-KE")}`;
}
