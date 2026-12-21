# Payment and subscription behavior

A new registration creates a workspace, an owner, a Free subscription and a registration history entry together. Sign-in uses the existing cookie and CSRF mechanism.

1. The owner chooses Professional or Business. The server validates the requested plan, loads its price and locks the current subscription. A unique request UUID identifies retries. A second request for the same unfinished plan reopens the existing pending transaction. A different checkout requires resolving the pending one first.
2. Checkout shows a simulated method, currency, interval, total and terms. The owner can confirm, simulate failure or cancel. There is no card field. The local adapter maps those three test actions to terminal outcomes. No public payment-status setter exists.
3. The server locks the subscription, reads the current plan in a fresh database snapshot and locks the workspace payment. An already completed transaction returns its recorded outcome. A superseded revision or changed quote cancels the payment.
4. Settlement records one terminal event. Only success updates the subscription and writes an invoice and history entry. All effects commit together. Invoice downloads use the saved transaction amount and plan name. Failed or cancelled checkouts confer no access and never become receipts.
5. The frontend refreshes entitlements. The administrator sees the resulting projection on opening or refreshing the dashboard.

## Timing

- Paid upgrades and paid plan changes take effect immediately at the full listed monthly price. Prior time is not credited. There is no proration, refund or tax calculation.
- Simulated renewal requires confirmation and extends the current end by one calendar month. No background job charges the customer.
- Cancel subscription disables renewal and removes future MRR immediately. Access continues through the current period. The expiry date remains visible.
- Downgrade to Free is immediate. Simulate expiration performs the same access change with an expired status. Normal time-based expiry is applied lazily on the next authorized access or administrator revenue read.
- Pending transactions are closed when the subscription is cancelled or returns to Free. A late confirmation cannot restore the obsolete plan. An expired workspace can purchase again through a fresh simulated checkout.

[Checkout screenshot](screenshots/checkout.png) · [Billing history](screenshots/history.png)
