---
name: flight-fare-search
description: Search and compare live flight fares, durations, routing risks, nearby-date prices, and booking timing for travel plans.
---

# Flight Fare Search

Use this skill when the user asks for current flight prices, route options, travel time, connection risk, date-price comparisons, or when to book. It produces an evidence-based comparison; it does not purchase tickets.

## Required inputs

Identify or state assumptions for:

- travel date, one-way/round-trip or multi-city structure;
- origin and destination airport codes, not only city names;
- passenger count, cabin, baggage needs, and whether nearby dates are flexible;
- current date and currency used for comparison.

For Chengdu/Japan examples, distinguish CTU (Shuangliu) from TFU (Tianfu), HND (Haneda) from NRT (Narita), and CTS (New Chitose) from Tokyo city airports.

## Search workflow

1. Search a live aggregator or airline booking page. Dynamic pages may require a real browser session; use the locally available Edge/Playwright environment when a plain HTTP request returns only an app shell.
2. Capture the exact date, airport pair, local departure/arrival times, total duration, stops, layover airport and duration, airline, cabin, fare currency, passenger basis, and baggage/seat exclusions.
3. Compare at least one reasonable route with the cheapest and quickest alternatives. Do not treat a long itinerary with multiple self-transfers, airport changes, or separate tickets as an equivalent bargain.
4. For a holiday or seasonal trip, query several nearby dates when the site allows it. If date-calendar requests are rate-limited or incomplete, say so and do not invent neighboring prices. A single live quote is not proof of a price trend.
5. Convert currencies using a dated exchange rate and show both the per-person and group total. Round estimates clearly; label taxes, bags, seats, payment fees, and provider markups that are not included.
6. Evaluate the whole journey, not flight time alone. For separate international and domestic tickets, allow at least 4–5 hours at the same airport; allow roughly 8–10 hours for an airport change, and prefer an overnight buffer when practical. A same-airport wait can be technically feasible but still poor value if it consumes several hours.
7. Recommend a booking window based on the user's certainty. If the itinerary, visa, companions, or leave dates are unsettled, recommend alerts and refundable/changeable options rather than buying early just to speculate. Once the plan is fixed, give a concrete decision date and a price trigger.

## Evidence and caveats

- Treat aggregator fares as volatile snapshots, not guaranteed inventory. Recheck the final payment page.
- State whether the fare is per person or for all travelers. Many aggregators display one-adult prices and exclude checked baggage.
- Verify whether a connection is one ticket, whether baggage is through-checked, and whether the traveler must pass immigration or change terminals.
- Prefer a slightly more expensive single-ticket or one-connection option when the saving comes from self-transfer risk.
- Never claim a nearby date is cheaper, a fare is rising, or a route is available unless the page or a dated source supports it.

## Markdown persistence

When the user has a maintained travel Markdown file, append or update a dated flight-search record containing:

- query conditions and search date;
- selected route and at least one rejected alternative;
- per-person and group prices, currency conversion basis, and exclusions;
- duration, airport/terminal details, transfer risk, and booking recommendation;
- whether the route is merely a candidate or has actually been confirmed/purchased.

Keep competing route structures in a compact comparison table until the user chooses one. Once the user confirms a route, mark it as the current main line and avoid presenting it as two unrelated travel plans.

Do not book, cancel, or message a ticket provider unless the user separately and explicitly requests that external action.
