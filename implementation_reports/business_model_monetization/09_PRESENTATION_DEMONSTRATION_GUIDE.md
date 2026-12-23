# Run the academic presentation

## Start on this workstation

In an interactive PowerShell window at the repository root run

```powershell
wsl.exe -d Ubuntu -- bash presentation.sh reset
```

The launcher uses the recovered Ubuntu Stage 1 environment, its guarded PostgreSQL cluster and offline dependency cache. It builds the current frontend in a fresh directory, prompts privately for a new disposable password of 15–128 characters and starts a dedicated presentation. Do not reuse a real account password. Keep the printed schema name for later.

Open [Pricing and Plans](http://127.0.0.1:5175/#/pricing). The login screen appears first. The verified API health URL is [local health](http://127.0.0.1:8000/api/health). The Vite preview proxies API requests on 5175. Use Ctrl+C to stop the presentation. To resume, replace `reset` with the full printed name beginning with `sdss_demo_`. Reset creates a new schema without deleting the previous presentation. There is no need to run Stage 1's database reset script.

For a separate local computer follow the [portable setup instructions](../../README.md#portable-local-setup). Standard launch commands for an activated backend environment are `python demo.py reset` followed by the printed `python demo.py serve` command with the schema name. The frontend commands are `npm ci`, `npm run build` and `npx vite preview --host 127.0.0.1 --port 5175 --strictPort`.

## Fictional accounts

| Username | Starting state |
| --- | --- |
| demo-free | Free, one declined checkout |
| demo-professional | Professional, one simulated invoice |
| demo-business | Business, one simulated invoice |
| demo-admin | Original-team administrator with revenue access |

The four accounts initially share the password you chose and confirmed when creating this specific schema. Each customer has a separate office-chair evaluation with three suppliers, approved manual weights and a saved TOPSIS calculation. New registrations choose their own credentials. Use the account menu to sign out between roles.

## Recover a seeded account without restarting

Use [My Subscription](http://127.0.0.1:5175/#/subscription) for customer accounts and [Revenue & Subscriptions](http://127.0.0.1:5175/#/revenue) for the administrator. Sign out before switching users or open a private browser window. A customer who opens the revenue URL will see an access denial even after a successful sign-in.

Keep the server running. From the repository root in another interactive PowerShell window, run **only the line for the affected account**.

```powershell
wsl.exe -d Ubuntu -- bash presentation.sh recover-user demo-free
wsl.exe -d Ubuntu -- bash presentation.sh recover-user demo-professional
wsl.exe -d Ubuntu -- bash presentation.sh recover-user demo-business
wsl.exe -d Ubuntu -- bash presentation.sh recover-user demo-admin
```

The original `wsl.exe -d Ubuntu -- bash presentation.sh recover-admin` command is equivalent to the last line. An administrator password change never changes the Business password.

1. Check the displayed presentation schema and username. Use Ctrl+C to cancel if either is unexpected.
2. Enter a new 15–128 character password and confirm it. Input is hidden. Keep it out of command arguments and chat.
3. After the success message, sign in with that account and the new password. No restart is needed. The account's old sessions are revoked and its failed-login and password-change counters are cleared. If a shared IP limit is active, wait for the five-minute block to expire.
4. For Business, check the plan and Workspace members on My Subscription. Recovery preserves the current subscription, including any previous plan change or expiration.

The launcher verifies the running local server and isolated PostgreSQL database. Recovery accepts only active seeded workspace owners and the internal demo administrator. It rejects ordinary registrations and team members. If the server is stopped, resume the original schema first. Never use `reset` to recover an account.

For the portable setup, from the backend directory with the original private local connection configured, use `python demo.py recover-user SCHEMA USERNAME` with the exact existing presentation schema and one of the four usernames above. The portable administrator alias `python demo.py recover-admin SCHEMA` also remains available.

## Suggested live sequence

1. Sign in as demo-admin and open **Revenue & Subscriptions**. Show three customers, $64 simulated MRR, $768 annualized recurring revenue and zero real revenue. Sign out.
2. Choose **Register for Free**. Use fictional information. Open **Plans & Billing** and confirm Free and the remaining project allowance. Compare plans.
3. Create a project and add two suppliers. Save at least two scoring criteria, choose Manual, distribute to 100%, approve and enter eligible supplier measurements. Calculate rankings. Alternatively use the prepared demo-free project for the calculation segment. The next steps assume the newly registered customer makes the purchase.
4. Open AHP or sensitivity analysis and show the upgrade prompt. Select Professional. Simulate failure and confirm Free remains. Repeat and cancel checkout. Choose Professional again and confirm simulated payment. Refresh the page.
5. Open **Billing History**, compare the three statuses and download the successful DEMO invoice. Reopen AHP or sensitivity analysis. For [live AI](../cloudflare_ai/VERIFICATION.md), enter synthetic priorities, check the outbound fields, consent and request a suggestion. Edit and approve the weights before recalculating TOPSIS. Only explicit offline mode uses the labeled equal-share example. Confirm a decision before exporting the advanced PDF.
6. On **Pricing and Plans**, submit a fictional Enterprise request. Sign back in as demo-admin. Four customers and three paid plans now yield $79 simulated MRR, $948 ARR and 75% lifetime conversion. Filter recent transactions and show the inquiry.
7. Return to the paid customer. Use **Simulate renewal** and confirm it. Receipts increase while MRR stays constant. Upgrade to Business and follow the team walkthrough below.
8. Cancel the subscription and observe the period end. Simulate expiration to return to Free immediately. Alternatively choose Downgrade to Free. Reopen the saved project and on-screen report. Show that team access and premium exports are paused. No project is deleted.
9. Stop with Ctrl+C. Resume the same schema to demonstrate persistence.

## Business Team Management

If the presentation predates the team page, stop the launcher with Ctrl+C and resume with the same printed schema name. This rebuilds the preview and applies migration 018. Keep the existing schema to retain prior accounts, projects and payments.

1. Sign in as `demo-business`. Select **Team Management** below **Plans & Billing**, or open [the team page](http://127.0.0.1:5175/#/team). The owner uses one of ten seats in a newly seeded Business workspace.
2. Select **Invite Member**. Enter a fictional name, an unused username, a role and a private temporary password of 15–128 characters twice. Select **Create invitation**. Share the username and password securely. The app creates an account immediately and sends no email.
3. Use a separate private browser window to sign in as the invited person. Replace the initial password. An ordinary member can work in the workspace but cannot administer it. In the owner window select **Refresh** to see **Invited** change to **Active**.
4. Choose **Edit** to change the role or check **Team manager**. Save, then sign in again as the changed member. Officers prepare evaluations. Approvers review decisions. Managers can administer ordinary members. Only the owner can appoint or remove managers. Global **User Accounts** stays restricted to administrators.
5. To release a seat, select **Remove** and confirm. The account is deactivated, its sessions end and the username stays reserved. Invitations also use seats. At ten occupied seats the button is disabled and the server rejects additional invitations.

See the [initial roster](screenshots/team-owner.png), [invitation form](screenshots/team-invite.png), [permission controls](screenshots/team-permissions.png), [populated roster](screenshots/team.png), [tablet](screenshots/team-768.png) and [mobile](screenshots/team-390.png) views.

## Troubleshooting

If the launcher reports occupied ports, stop only your previous presentation or wait for it to finish. Use the same numeric loopback address throughout. The demo rejects remote databases, privileged roles and production origins. Keep any evidence synthetic and trusted. If an earlier checkout remains pending, resume it under Billing History before changing plans.
