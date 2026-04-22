# Medicine Price Comparison Engine — India

## Core Idea

Build India's GoodRx — a neutral, source-agnostic medicine price comparison engine that aggregates prices from multiple pharmacies and government sources, shows generic alternatives, and helps consumers find the cheapest legitimate option for any medicine.

## Problem Being Solved

- Same medicine can vary 40-60% in price across pharmacies
- Branded drugs cost 3-10x more than generics with identical salt composition
- No neutral comparison tool exists — all current players (1mg, PharmEasy, Netmeds) are e-pharmacies with a conflict of interest
- Consumers don't know about cheaper generic alternatives
- No easy way to verify if a pharmacy is charging above the NPPA legal ceiling price

## Proposed Solution

A price comparison platform (web + mobile PWA) that:
1. Aggregates medicine prices from 1mg, PharmEasy, Netmeds, Jan Aushadhi, and NPPA
2. Normalizes drug names (brand → generic mapping using salt composition)
3. Shows prices ranked lowest-first across all sources
4. Flags drugs priced above NPPA ceiling price
5. Shows generic alternatives with same salt composition
6. Provides price history charts (30/90/365 day)
7. Allows users to set price drop alerts
8. Links to pharmacies via affiliate URLs (monetization)

## Key Differentiators

- Source-agnostic: no conflict of interest
- Generic alternatives: shows cheaper options with same salt
- NPPA compliance check: consumer protection angle
- Price history: time-series data for trend analysis
- Zero inventory/fulfillment: pure software margin

## Target Users

1. Chronic patients (diabetes, BP, thyroid) — monthly medicine buyers
2. Caregivers — managing medicines for elderly family members
3. Cost-conscious buyers — occasional medicine purchasers

## Monetization

- Affiliate commissions: ₹120-180/sale from 1mg, PharmEasy, Netmeds
- B2B API: insurance companies, hospital chains, corporate wellness
- Subscriptions: ₹99-299/mo (price alerts, family profiles, prescription management)
- Data: anonymized price trend reports

## Tech Stack (Proposed)

- Backend: FastAPI (Python)
- Database: PostgreSQL + TimescaleDB (price time-series)
- Search: Typesense (typo-tolerant drug name search)
- Cache: Redis
- Scraping: Scrapy + Playwright
- Frontend: Next.js
- Infrastructure: Oracle Cloud Free Tier (P0) → AWS ECS Fargate (post-revenue)

## Data Sources

- NPPA ceiling prices (government, free, HTML scrape)
- Indian Medicine Dataset (GitHub, 253K records, bootstrap)
- Jan Aushadhi (government generic prices, reverse-engineer SPA API)
- 1mg (scrape with proxies, Phase 1+)
- Netmeds (scrape with proxies, Phase 1+)
- RxNorm API (drug name normalization, free)
- OpenFDA API (drug labeling, free)
- Google Maps Places API (pharmacy locations)

## Research & Design Reference

Full research and design document: https://quip-amazon.com/8b4MAgyS1h6v
