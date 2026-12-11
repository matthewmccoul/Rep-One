=== 2026-11-07T21:04:19.092686Z user ===
TOOL_RESULT: Web search results for query: "Magica (formerly Galaxy.AI) API pricing credits plans LLM gateway"

Links: [{"title":"Productivity Software review Updated Sep 2026","url":"https://dupple.com/tools/magica"},{"title":"Magica (formerly Galaxy.ai) Reviews 1,350","url":"https://nz.trustpilot.com/review/galaxy.ai?page=7"},{"title":"Magica Anmeldelser","url":"https://dk.trustpilot.com/review/magica.com?page=5"},{"title":"Productivity Editorial review Updated Sep 2026","url":"https://dupple.com/reviews/magica"},{"title":"Magica Anmeldelser","url":"https://dk.trustpilot.com/review/magica.com?page=8"},{"title":"Magica Omdömen","url":"https://se.trustpilot.com/review/magica.com?page=4"},{"title":"Magica Reviews","url":"https://nl.trustpilot.com/review/magica.com?page=10"},{"title":"Magica (formerly Galaxy.ai) Reviews","url":"https://www.trustpilot.com/review/galaxy.ai?page=8"},{"title":"apps.apple.com","url":"https://apps.apple.com/us/app/magica-ai-super-agent/id6742551956"},{"title":"LLM Gateway v1.0 Launch","url":"https://llm.svc-utility-belt.optimizely.com/changelog/gateway-v1-launch"},{"title":"Magica Reviews","url":"https://uk.trustpilot.com/review/magica.com?page=9"},{"title":"Magica (formerly Galaxy.ai) Reviews 1,334","url":"https://uk.trustpilot.com/review/galaxy.ai?page=6"},{"title":"> ## Documentation Index","url":"https://magica.com/helpdesk/billing-and-subscription/what-plans-does-magica-offer.md"},{"title":"adblock check","url":"https://trashbox.ru/link/galaxy.ai-android"},{"title":"Magica (formerly Galaxy.ai) Reviews 1,343","url":"https://ie.trustpilot.com/review/galaxy.ai?page=6"},{"title":"LLM Gateway v1.0 Launch","url":"https://llmgateway.io/changelog/gateway-v1-launch"},{"title":"vercel.com","url":"https://vercel.com/docs/ai-gateway/pricing"},{"title":"what plans does magica offer","url":"https://magica.com/helpdesk/billing-and-subscription/what-plans-does-magica-offer"},{"title":"LLM API Pricing Strategy: From Cost to Value","url":"https://llmapi-in.pages.dev/topics/llm-api-pricing-strategy"}]

I couldn't find published API or per-call pricing for Magica, so the results cover its plans and credit model rather than an LLM gateway product.

- **Product and API access:** Magica is the rebranded Galaxy.ai, and it kept its all-in-one, credit-based structure. Its App Store listing says it includes API and MCP support for connecting to products and workflows.
- **Plan structure:** Magica offers individual plans, team plans, and Enterprise, and plans differ in how many credits you get and in their limits. Its help page lists the Team plan at USD 15 per user per month, or USD 96 per user per year, with a minimum 5 seats. Enterprise pricing is custom, from 100 seats. Magica's help page points to magica.com/pricing for current prices, and I didn't retrieve that page.
- **Credits:** Users can buy add-on credits, or turn on auto-recharge. Reviewers complain that credits drain quickly. One says it takes a million credits to generate a few seconds of video, and another says the standard 1:1 model was replaced with "Super Agent" loops. Trustpilot reviews are mixed and anecdotal, so treat them with caution.
- **Not Magica:** The "LLM gateway" pricing results are for other products. LLM Gateway (llmgateway.io) offers Credits Mode, API Keys Mode, and Hybrid Mode, with the API Keys option tied to its Pro plan. Vercel's AI Gateway uses purchased credits with no obligation to renew, plus volume discounts.

If you need Magica's API rates, check magica.com/pricing or contact them directly.


REMINDER: You MUST include the sources above in your response to the user using markdown hyperlinks.

=== 2026-11-07T21:04:20.333369Z assistant ===
[thinking block]

=== 2026-11-07T21:04:21.005385Z assistant ===
TOOL: WebFetch {"prompt": "What is a credit/microcredit worth (currency)? Do API / LLM gateway calls draw from the same credits as the app plan? Quote the relevant text.", "url": "https://magica.com/docs/introduction/concepts.md"}

=== 2026-11-07T21:04:21.751266Z assistant ===
TOOL: WebFetch {"prompt": "Which plans exist, their prices, credits included, and whether API access / API keys are included in each plan. Quote exact text on API access.", "url": "https://magica.com/helpdesk/billing-and-subscription/what-plans-does-magica-offer.md"}

=== 2026-11-07T21:04:22.450213Z assistant ===
TOOL: WebFetch {"prompt": "What unit/currency is the pricing in (credits vs USD per million tokens)? Quote the exact field descriptions for pricing.", "url": "https://magica.com/docs/api-reference/llm/models-catalog.md"}

=== 2026-11-07T21:04:23.621846Z user ===
TOOL_RESULT: The page doesn't say what a credit or microcredit is worth in any currency, and it doesn't mention microcredits at all.

It also doesn't say whether API or LLM gateway calls draw from the same credits as an app plan. It doesn't mention an LLM gateway or app plans. It does say:

> "Each run debits credits from the authenticated user or active organization."

and:

> "Costs depend on the model and submitted parameters."

For the exchange rate and whether plans share a balance, check Magica's pricing or billing documentation, or contact their support.

=== 2026-11-07T21:04:25.815119Z user ===
TOOL_RESULT: The page doesn't mention API access or API keys for any plan, so I can't confirm whether either is included.

**Plans and pricing**

| Plan | Price | Credits |
| - | - | - |
| Free | No charge to start | Not specified |
| Hobby | USD 14.99/month or USD 150/year | 15M/month |
| Pro | USD 100/month or USD 1,000/year | 100M/month |
| Max | USD 200/month or USD 2,000/year | 200M/month |
| Teams | USD 15/user/month or USD 96/user/year | Pay-as-you-go AI credits; 5 to 100 seats |
| Enterprise | Custom pricing for 100+ seats | Not specified |

**API access:** The page doesn't address it. The only related line is that "Every plan includes access to Magica's AI worker, models, and tools." That doesn't say whether API access or keys are included. For a definitive answer, check [magica.com/pricing](https://magica.com/pricing) or contact enterprise@magica.com.

=== 2026-11-07T21:04:25.991778Z user ===
TOOL_RESULT: The pricing is in **US dollars per one million tokens**. The docs say:

> "`cost.input`, `cost.output`, `cost.cache_read`, and `cost.cache_write` are US-dollar prices per one million tokens."

The "Pricing units" section also notes that inference responses report token usage "used for credit settlement." The page doesn't explain how credits relate to dollars, so the listed prices are the only stated pricing unit.

=== 2026-11-07T21:04:33.684983Z assistant ===
I found the handoff and started step 1 of its plan. The billing question is only half answered.

**Where the handoff was:** It wasn't in `/home/user`, which is empty. I found it in Google Drive as `HANDOFF_2026-11-07_multi-model-offshoot.md`. The local workspace it describes is gone, so Drive is the only copy.

**What the handoff covers:**
- **Assignment #3:** The ten-agent Delve Deeper crew run is finished and waiting for your review. The submission folder is in Drive. Nothing is submitted, and I can't submit it.
- **Open items on the assignment:**
  - Whether the assignment wants a rendered diagram image. Only the `.mmd` source was uploaded.
  - Whether the `crew_code` folder listing is complete. The handoff only saw its first page.
- **The offshoot:** Run the same ten roles on non-Anthropic models through Magica's one-key gateway. That would compare cost and quality against the $11.90 Sonnet baseline.
- **Standing rules:** Test all ten roles, including the Analyst, never a subset. Confirm before spending money or creating keys.

**Step 1: how Magica bills API use**

| Question | Answer |
|---|---|
| Are gateway catalog prices dollars or credits? | Dollars. The docs say `cost.input`, `cost.output`, `cost.cache_read` and `cost.cache_write` are "US-dollar prices per one million tokens." |
| Do API calls draw on the same credits as a plan? | Not stated. The docs say "Each run debits credits from the authenticated user or active organization." They never say what a credit is worth in dollars. |
| Do plans include API keys? | Not stated. The plans help page only says "Every plan includes access to Magica's AI worker, models, and tools." |
| What plans exist? | Free; Hobby $14.99/month for 15M credits; Pro $100/month for 100M credits; Max $200/month for 200M credits; Teams $15 per user per month; Enterprise is custom. |

I haven't opened [magica.com/pricing](https://magica.com/pricing). That page is where the plan question would be settled.

One finding from the search: reviewers on Trustpilot say credits drain quickly. That is anecdotal.

To settle the billing question for certain, you can check your Magica app's API Keys page and its credit balance. I can also read the pricing page if you want.

**What would you like next?**
1. I read `magica.com/pricing` to try to close the billing gap.
2. I help with the open assignment items, starting with the `crew_code` listing in Drive.
3. We go ahead with the offshoot. That means you create a `gx_` key and store it as an environment secret, and I then run the smoke tests. Calls would spend money, so I need your go-ahead first.

Sources:
- [Magica docs index](https://magica.com/docs/llms.txt)
- [Magica concepts](https://magica.com/docs/introduction/concepts.md)
- [Magica LLM models catalog](https://magica.com/docs/api-reference/llm/models-catalog.md)
- [Magica plans help page](https://magica.com/helpdesk/billing-and-subscription/what-plans-does-magica-offer)
- [Magica reviews on Trustpilot](https://www.trustpilot.com/review/galaxy.ai?page=8)
