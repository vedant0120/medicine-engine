# Requirements Clarification — Medicine Price Comparison Engine

This document captures the Q&A process for refining the project requirements.

---

## Q1: Infrastructure Starting Point

**Question:** Do you want to start on the P0 free-tier architecture (Oracle Cloud ARM VM + Vercel + Cloudflare, $0/mo) and migrate to AWS later, or start directly on AWS from day one?

**Answer:** Start with P0 free-tier architecture (Oracle Cloud ARM VM + Vercel + Cloudflare). Migrate to AWS once revenue covers infrastructure costs.

---

## Q2: MVP Scope

**Question:** For the very first shippable version, which features are must-have vs. can wait?

**Answer:** All of the above are must-have for v1: drug search, price comparison (launch with free sources, add 1mg/Netmeds as soon as ready), generic alternatives, NPPA ceiling flag, price history charts, price drop alerts, user accounts, pharmacy locator, mobile PWA, and affiliate links.

---

## Q3: Primary Language / Tech Preferences

**Question:** The proposed stack is Python (FastAPI) for the backend and Next.js (TypeScript) for the frontend. Are you comfortable with this, or do you have a preferred language/framework you'd rather build in?

**Answer:** Yes, Python (FastAPI) + Next.js (TypeScript) is confirmed.

---

## Q4: Notification Channels for Price Alerts

**Question:** For price drop alerts, which notification channels should v1 support? Options: email only, email + WhatsApp, email + push notifications (PWA), or all three?

**Answer:** Email (Resend free tier, 3K/mo) + PWA push notifications (Web Push API, free). WhatsApp deferred to post-revenue phase due to per-message cost (~₹0.75/msg).

---

## Q5: Authentication Methods

**Question:** For user accounts, which login methods should v1 support? Phone OTP only (most common in India), email + password, Google OAuth, or a combination?

**Answer:** Combination — email + password and Google OAuth for v1 (both free). Phone OTP deferred to post-revenue phase.

---

## Q6: Subscription / Paywall

**Question:** Should v1 have a paid subscription tier at launch, or launch fully free first and add the paywall once you have users? If launching with a paywall, which features go behind it?

**Answer:** Launch with paywall from day one. Tiers:
- Free: search, price comparison (top 3 results), generic alternatives, NPPA ceiling flag
- Plus (₹99/mo): unlimited results, price alerts (up to 5 drugs), price history charts
- Family (₹299/mo): all Plus features + family profiles (up to 5), unlimited alerts, prescription management

---

## Q7: Payment Gateway

**Question:** For subscription billing, which payment gateway should we integrate? Razorpay is the most common choice for Indian SaaS (supports UPI, cards, net banking). Any preference, or go with Razorpay?

**Answer:** Razorpay for subscription billing (supports UPI, cards, net banking, subscriptions API).

---

## Q8: Scraping Strategy for Phase 1

**Question:** When you're ready to add live prices from 1mg and Netmeds (Phase 1, post-revenue), do you want to use a paid proxy service (Bright Data / SmartProxy ~$75-300/mo) for reliable scraping, or first attempt direct scraping and only add proxies if blocked?

**Answer:** Start with direct scraping (free). Add paid proxies only if/when blocked.

---

## Q9: Deployment Target for P0

**Question:** For the Oracle Cloud free tier VM, do you already have an Oracle Cloud account set up, or should the implementation plan include Oracle Cloud account setup and VM provisioning steps?

**Answer:** Include Oracle Cloud account setup and ARM VM provisioning in the implementation plan.

---

## Q10: Testing Strategy

**Question:** What level of test coverage do you want? Options:
- **Minimal**: unit tests for critical business logic only (normalization engine, price comparison)
- **Standard**: unit tests + integration tests for all API endpoints
- **Comprehensive**: unit + integration + E2E tests (Playwright for frontend flows)

**Answer:** Comprehensive — unit tests + integration tests for all API endpoints + E2E tests with Playwright for critical frontend flows.

---

## Requirements Summary

| # | Decision |
|---|---|
| Infrastructure | P0 free-tier (Oracle Cloud ARM + Vercel + Cloudflare) → AWS post-revenue |
| MVP scope | All features in v1 |
| Tech stack | FastAPI (Python) + Next.js (TypeScript) |
| Notifications | Email (Resend) + PWA push. WhatsApp post-revenue. |
| Auth | Email + password + Google OAuth. Phone OTP post-revenue. |
| Subscription | Launch with paywall: Free / Plus ₹99/mo / Family ₹299/mo |
| Payment | Razorpay |
| Scraping | Direct first, paid proxies only if blocked |
| Infra setup | Oracle Cloud account + VM provisioning included in plan |
| Testing | Comprehensive: unit + integration + E2E (Playwright) |
