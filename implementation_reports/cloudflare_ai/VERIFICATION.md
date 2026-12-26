# Cloudflare Workers AI verification

The SaaS presentation uses real Cloudflare inference by default. Early presentation builds selected the equal-share fixture whenever demo billing was active. In the repaired version, the payment simulator and inference mode are independent. The operator must explicitly select offline simulation. An external provider outage produces an error the reviewer can act on.

## What the reviewer controls

1. Select the criteria, enter purchasing priorities and review the disclosure before sending data. The provider receives the selected criteria and relevant context for weighting. Review any free text so that it contains no confidential details.
2. Review one explanation per criterion. The backend validates the response, converts relative importance scores to percentages and distributes any remainder at 0.01 percentage-point precision.
3. Edit, regenerate or save a draft. Only explicit approval replaces the weights used in the evaluation. The distribution must total 100.00%.
4. Complete the matrix and calculate TOPSIS. A separately requested explanation can describe the ranking. The model cannot change the calculated ranking or authorize a final decision.

## Observed synthetic project results

The live browser journey against commit `cb503e2` used native Linux HTTPS with `@cf/meta/llama-3.3-70b-instruct-fp8-fast`. Three requests and a separate ranking explanation each returned HTTP 200. These are observed values for synthetic inputs. Subsequent requests may differ.

| Priority | Price | Quality | Delivery | Warranty | Reliability | Total |
|---|---:|---:|---:|---:|---:|---:|
| Cost | 38.46% | 23.08% | 7.69% | 7.69% | 23.08% | 100.00% |
| Quality | 20.00% | 33.33% | 6.67% | 6.67% | 33.33% | 100.00% |
| Urgent delivery | 8.70% | 4.35% | 43.48% | 8.69% | 34.78% | 100.00% |

The journey saved drafts, preserved the previous approval and exercised a restart. Moving one percentage point from delivery to warranty in the third scenario changed the approved values to 42.48% and 9.69%. The ranking used the approved distribution. A further draft edit preserved the approved ranking.

## Reproduction and limits

Use the [isolated verification guide](../../deploy/ACADEMIC.md) with a disposable test database and synthetic data. The [live browser runner](../../backend/run_ai_journey.py) requires separate opt-in and may consume provider quota. The [standard browser journeys](../../backend/run_browser_journey.py) use a synthetic AI provider to test failures, retry, approval and PDF provenance. Standard browser results alone cannot establish live connectivity.

Configure Cloudflare exclusively on the backend using the [project setup guide](../../README.md). Never publish private configuration, browser sessions or database contents. Local inference verification does not establish connectivity from Render. Payments in this demonstration are simulated.
