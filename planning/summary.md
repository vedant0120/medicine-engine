# Medicine Price Comparison Engine — Project Summary

*Generated: April 2026*

## What Was Built Here

This planning directory contains everything needed to build India's GoodRx — a neutral medicine price comparison engine that aggregates prices from pharmacies and government sources, shows generic alternatives, and helps consumers find the cheapest legitimate option for any medicine.

## Artifacts Created

```
medicine-engine/planning/
├── rough-idea.md                    # Original project concept
├── idea-honing.md                   # Requirements Q&A (10 decisions)
├── summary.md                       # This file
├── research/
│   ├── razorpay-subscriptions.md    # Razorpay API reference
│   ├── oracle-cloud-arm.md          # Oracle Cloud ARM VM setup guide
│   ├── fastapi-timescaledb.md       # FastAPI + TimescaleDB patterns
│   ├── nextjs-pwa-webpush.md        # PWA + Web Push implementation
│   └── playwright-e2e.md            # Playwright E2E testing guide
├── design/
│   └── detailed-design.md           # Full design document (3,416 lines)
└── implementation/
    └── plan.md                      # Implementation plan (2,361 lines, 18 steps)
```

## Key Decisions

| Decision | Choice |
|---|---|
| Infrastructure | P0 free-tier (Oracle Cloud ARM + Vercel + Cloudflare) → AWS post-revenue |
| Tech stack | FastAPI (Python) + Next.js (TypeScript) |
| Database | PostgreSQL + TimescaleDB + Typesense + Redis |
| Auth | Email/password + Google OAuth |
| Payments | Razorpay subscriptions |
| Tiers | Free / Plus ₹99/mo / Family ₹299/mo |
| Notifications | Email (Resend) + PWA push |
| Scraping | Direct first, proxies only if blocked |
| Testing | Comprehensive: unit + integration + E2E (Playwright) |

## Implementation Plan Overview

| Phase | Steps | Focus |
|---|---|---|
| Foundation | 1–5 | Oracle VM, DB, drug catalog, search, frontend |
| Core Product | 6–9 | Normalization, scraping, price comparison, pharmacy locator |
| Monetization | 10–14 | Auth, Razorpay, alerts, PWA, family profiles |
| Polish | 15–18 | Affiliate tracking, admin, E2E tests, hardening |

**Estimated timeline:** 8–12 weeks (single developer)
**Infrastructure cost at launch:** $0/mo (P0 free tier)
**First paid cost:** Cloudflare Workers Paid ($5/mo) at ~20K DAU

## Next Steps

1. Add all planning files to context: `/context add medicine-engine/planning/**/*.md`
2. Start with Step 1: Oracle Cloud ARM VM provisioning
3. Follow the checklist in `implementation/plan.md`
4. Create checkpoint notes + git commits after each step

## Reference

Full research & market analysis: https://quip-amazon.com/8b4MAgyS1h6v
