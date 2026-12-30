# SUPPLIER-SMART DSS · Software Engineering assignment

This guide covers the Stage 3.1 local candidate. The [public repository](https://github.com/MaxiTechnology/SDSS) and [hosted application](https://ssdss-vras.onrender.com/) still correspond to the earlier release. Read the [Stage 2 implementation](../../implementation_reports/SOFTWARE_ENGINEERING/STAGE_02/13_FINAL_STAGE_02_REPORT.md), [independent findings](../../implementation_reports/SOFTWARE_ENGINEERING/STAGE_03/17_FINAL_STAGE_03_REPORT.md) and [Stage 3.1 verification](../../implementation_reports/SOFTWARE_ENGINEERING/STAGE_03_1/15_FINAL_STAGE_03_1_REPORT.md) in order.

## Assessor walkthrough

1. Use a test installation with migration 019. Ask the operator for an invitation through a private channel on academic hosting. In an initialized isolated local demonstration choose **Register for Free**, provide a fictional identity and a unique password of 15–128 characters, then sign out and back in. Complete any mandatory password change.
2. Open **Help & Getting Started**. Inspect the example quote matrix and ranking. In **Purchasing Projects** create an example with at least two suppliers, set comparable units, review eligibility and approve manual weights totaling 100%. Save the matrix, calculate TOPSIS and explain how the criteria affect the result. Optionally compare AHP or a sensitivity scenario with a suitably entitled account.
3. In **Feedback & Support** send a synthetic question. Keep the reference. Verify there is no management link. Sign out. In a separate authorized system administrator session, open **Feedback Management**, search for the reference, review the message, update its status and refresh.
4. Use **Plans & Billing** separately to demonstrate the payment simulator and Enterprise request. No real money is exchanged. Creating test records belongs on isolated storage.

## Evidence by assignment phase

1. [Planning and technical tasks](01-planning.md)
2. [System design](02-design.md)
3. [Implementation and interface](03-implementation.md)
4. [Testing and reproduction](04-testing.md)
5. [Deployment and recovery](05-deployment.md)
6. [Time, historical compatibility and concurrency](06-compatibility.md)
