# Medicine Price Comparison Engine — Detailed Design

*Version 1.0 | April 2026*

---

## Table of Contents

1. [Overview](#1-overview)
2. [Detailed Requirements](#2-detailed-requirements)
3. [Architecture Overview](#3-architecture-overview)
4. [Components and Interfaces](#4-components-and-interfaces)
   - 4.1 [Backend (FastAPI)](#41-backend-fastapi)
   - 4.2 [Frontend (Next.js)](#42-frontend-nextjs)
   - 4.3 [Scraping Pipeline](#43-scraping-pipeline)
   - 4.4 [Drug Name Normalization Engine](#44-drug-name-normalization-engine)
   - 4.5 [Search (Typesense)](#45-search-typesense)
   - 4.6 [Subscription & Billing (Razorpay)](#46-subscription--billing-razorpay)
   - 4.7 [Notifications](#47-notifications)
   - 4.8 [PWA & Service Worker](#48-pwa--service-worker)
5. [Data Models](#5-data-models)
6. [Data Flow Diagrams](#6-data-flow-diagrams)
   - 6.1 [User Search Flow](#61-user-search-flow)
   - 6.2 [Price Ingestion Pipeline](#62-price-ingestion-pipeline)
   - 6.3 [Drug Name Normalization](#63-drug-name-normalization)
   - 6.4 [Subscription Flow](#64-subscription-flow)
   - 6.5 [Price Alert Flow](#65-price-alert-flow)
7. [Error Handling](#7-error-handling)
8. [Security](#8-security)
9. [Testing Strategy](#9-testing-strategy)
10. [Deployment (P0 Free-Tier)](#10-deployment-p0-free-tier)
- [Appendix A: Technology Choices](#appendix-a-technology-choices)
- [Appendix B: Key Research Findings](#appendix-b-key-research-findings)
- [Appendix C: Alternative Approaches Considered](#appendix-c-alternative-approaches-considered)

---

## 1. Overview

### 1.1 Problem Statement

India's pharmaceutical market is one of the largest in the world, with over 60,000 generic drug manufacturers and 253,000+ drug formulations. Despite this abundance, Indian consumers face critical challenges:

- **Price opacity**: The same drug (identical salt composition, dosage, and manufacturer) can vary by 300–1,000% across pharmacies. Consumers have no easy way to compare prices before purchasing.
- **Generic unawareness**: Most patients purchase expensive branded drugs without knowing that therapeutically equivalent generics exist at 50–90% lower cost. Doctors frequently prescribe by brand name rather than salt composition.
- **NPPA ceiling price ignorance**: The National Pharmaceutical Pricing Authority (NPPA) sets ceiling prices for 743+ essential drugs under the Drug Price Control Order (DPCO). Pharmacies routinely charge above these ceilings, and consumers have no practical way to verify compliance.
- **No price tracking**: Unlike electronics or consumer goods, there is no price history tracking for medicines. Consumers cannot identify price trends, seasonal discounts, or sudden price hikes.
- **Fragmented information**: Drug information is scattered across 1mg, Netmeds, PharmEasy, Jan Aushadhi portal, and NPPA databases with no unified view.

### 1.2 Solution

The Medicine Price Comparison Engine (codename: **MedCompare**) is a web application that aggregates drug pricing data from multiple Indian pharmacies (online and government), normalizes drug names across sources, and presents consumers with a unified price comparison interface. It is India's equivalent of GoodRx.

Core capabilities:
- **Unified drug search** across 253,000+ formulations with typo-tolerant, instant search
- **Real-time price comparison** across 1mg, Netmeds, Jan Aushadhi, and more
- **Generic alternative discovery** — find cheaper equivalents by salt composition
- **NPPA ceiling price flagging** — instantly see if a drug is priced above the government-mandated ceiling
- **Price history charts** — track price trends over 90 days
- **Price drop alerts** — get notified via email or push notification when a tracked drug's price falls below a target
- **Pharmacy locator** — find nearby pharmacies (online and offline) with stock availability
- **Affiliate monetization** — earn commission on pharmacy referrals via affiliate links

### 1.3 Key Differentiators

| Differentiator | Description |
|---|---|
| **NPPA ceiling price integration** | No existing Indian platform flags DPCO-scheduled drugs or shows ceiling prices inline with market prices |
| **Jan Aushadhi inclusion** | Government generic pharmacy prices are included alongside commercial pharmacies |
| **Drug name normalization** | A 6-step pipeline handles the chaos of Indian drug naming (brand names, salt names, Hindi transliterations, abbreviations) |
| **Free-tier viable** | P0 infrastructure runs entirely on free tiers (Oracle Cloud, Vercel, Cloudflare) — zero cost until revenue |
| **PWA-first mobile** | No app store dependency; installable PWA with push notifications works on any Android/iOS device |

### 1.4 Success Metrics

| Metric | Target (6 months post-launch) |
|---|---|
| Monthly Active Users (MAU) | 50,000 |
| Drug database coverage | 253,000+ formulations |
| Pharmacy sources | 5+ (1mg, Netmeds, Jan Aushadhi, PharmEasy, Apollo Pharmacy) |
| Search latency (p95) | < 200ms |
| Price data freshness | < 24 hours for online pharmacies |
| Affiliate click-through rate | > 5% of search sessions |
| Plus/Family conversion rate | > 2% of registered users |
| Price alert delivery rate | > 99% within 1 hour of price change detection |

---

## 2. Detailed Requirements

### 2.1 Key Architectural Decisions

The following 10 decisions were finalized during requirements clarification:

| # | Decision | Choice | Rationale |
|---|---|---|---|
| 1 | Infrastructure (P0) | Oracle Cloud ARM VM + Vercel + Cloudflare | Zero cost. 4 OCPU, 24 GB RAM is generous for MVP. Migrate to AWS post-revenue. |
| 2 | MVP scope | All features in v1 | Ship complete product; partial feature sets don't demonstrate value for a price comparison tool. |
| 3 | Tech stack | FastAPI (Python) + Next.js (TypeScript) | Python excels at scraping/data processing; Next.js provides SSR for SEO and React ecosystem. |
| 4 | Notifications | Email (Resend, 3K/mo free) + PWA push (Web Push API, free) | WhatsApp deferred post-revenue due to cost (Meta Business API pricing). |
| 5 | Auth | Email + password + Google OAuth | Phone OTP deferred post-revenue (SMS gateway costs). Google OAuth covers 80%+ of Indian internet users. |
| 6 | Subscription tiers | Free / Plus (₹99/mo) / Family (₹299/mo) | Three tiers balance accessibility with monetization. Free tier drives adoption; Plus/Family fund operations. |
| 7 | Payment | Razorpay Subscriptions API | Dominant Indian payment gateway. Native subscription management. UPI + cards + netbanking. |
| 8 | Scraping strategy | Direct HTTP first, paid proxies only if blocked | Minimizes cost. Most Indian pharmacy sites don't aggressively block scrapers. |
| 9 | Infra setup | Oracle Cloud account + VM provisioning in implementation plan | First-time setup documented step-by-step to reduce onboarding friction. |
| 10 | Testing | Unit + Integration + E2E (Playwright) | Comprehensive coverage for a data-critical application where incorrect prices have real consequences. |

### 2.2 Functional Requirements by Module

#### FR-1: Drug Search
| ID | Requirement | Priority |
|---|---|---|
| FR-1.1 | Full-text search across drug canonical names, brand names, salt compositions, and aliases | P0 |
| FR-1.2 | Typo-tolerant search (Levenshtein distance ≤ 2) | P0 |
| FR-1.3 | Autocomplete suggestions with debounced input (300ms) | P0 |
| FR-1.4 | Search results show: drug name, salt composition, dosage form, strength, lowest price, NPPA flag | P0 |
| FR-1.5 | Search results paginated (20 per page) | P0 |
| FR-1.6 | Recent searches stored locally (localStorage) for quick re-access | P1 |

#### FR-2: Price Comparison
| ID | Requirement | Priority |
|---|---|---|
| FR-2.1 | Display prices from all scraped pharmacies for a given drug, sorted by price ascending | P0 |
| FR-2.2 | Free tier: show top 3 cheapest results; Plus/Family: show all | P0 |
| FR-2.3 | Each price entry shows: pharmacy name, price, MRP, discount %, stock status, "Buy" affiliate link | P0 |
| FR-2.4 | NPPA ceiling price displayed as a reference line when the drug is DPCO-scheduled | P0 |
| FR-2.5 | Price last-updated timestamp shown per pharmacy | P0 |

#### FR-3: Generic Alternatives
| ID | Requirement | Priority |
|---|---|---|
| FR-3.1 | Given a branded drug, show all drugs with the same salt composition | P0 |
| FR-3.2 | Alternatives sorted by price ascending | P0 |
| FR-3.3 | Show savings percentage compared to the queried drug | P0 |
| FR-3.4 | Highlight Jan Aushadhi generics with a distinct badge | P0 |

#### FR-4: Price History
| ID | Requirement | Priority |
|---|---|---|
| FR-4.1 | Line chart showing price over time (default 30 days, max 90 days) | P0 |
| FR-4.2 | One line per pharmacy, color-coded | P0 |
| FR-4.3 | NPPA ceiling price shown as a horizontal reference line | P0 |
| FR-4.4 | Available to Plus and Family tier users only | P0 |

#### FR-5: Price Drop Alerts
| ID | Requirement | Priority |
|---|---|---|
| FR-5.1 | User sets a target price for a drug; notified when any pharmacy price drops below target | P0 |
| FR-5.2 | Alert channels: email and/or PWA push (user selects) | P0 |
| FR-5.3 | Plus tier: up to 5 active alerts; Family tier: unlimited | P0 |
| FR-5.4 | Alert evaluation runs after each price ingestion cycle | P0 |
| FR-5.5 | Cooldown: same alert not re-triggered within 24 hours | P0 |

#### FR-6: User Accounts
| ID | Requirement | Priority |
|---|---|---|
| FR-6.1 | Registration via email + password | P0 |
| FR-6.2 | Registration/login via Google OAuth | P0 |
| FR-6.3 | JWT-based session management (access token + refresh token) | P0 |
| FR-6.4 | User profile: name, email, subscription tier, saved medicines | P0 |
| FR-6.5 | Password reset via email link | P0 |

#### FR-7: Family Profiles (Family Tier)
| ID | Requirement | Priority |
|---|---|---|
| FR-7.1 | Create up to 5 family member profiles (name, relationship) | P0 |
| FR-7.2 | Assign saved medicines to specific family members | P0 |
| FR-7.3 | View medicines grouped by family member | P0 |

#### FR-8: Pharmacy Locator
| ID | Requirement | Priority |
|---|---|---|
| FR-8.1 | Show nearby pharmacies on a map given user's geolocation | P0 |
| FR-8.2 | Filter by pharmacy type: online, offline (brick-and-mortar), government (Jan Aushadhi) | P0 |
| FR-8.3 | Default radius: 5 km, adjustable up to 25 km | P0 |
| FR-8.4 | Use Google Maps Places API for offline pharmacy discovery | P0 |

#### FR-9: Subscription Management
| ID | Requirement | Priority |
|---|---|---|
| FR-9.1 | Subscribe to Plus or Family plan via Razorpay checkout | P0 |
| FR-9.2 | Manage subscription: view status, pause, resume, cancel | P0 |
| FR-9.3 | Automatic tier downgrade on subscription expiry/cancellation | P0 |
| FR-9.4 | Razorpay webhook processing for subscription lifecycle events | P0 |

#### FR-10: Affiliate Links
| ID | Requirement | Priority |
|---|---|---|
| FR-10.1 | "Buy" button on each price entry redirects via affiliate tracking URL | P0 |
| FR-10.2 | Click tracked in `affiliate_clicks` table with user (if logged in), drug, pharmacy, timestamp | P0 |
| FR-10.3 | Affiliate URL constructed from pharmacy's `affiliate_url_tmpl` with drug-specific parameters | P0 |

### 2.3 Non-Functional Requirements

| Category | Requirement | Target |
|---|---|---|
| **Performance** | Search API response time (p95) | < 200ms |
| **Performance** | Drug detail page load (p95) | < 500ms |
| **Performance** | Price ingestion pipeline (full cycle) | < 2 hours |
| **Availability** | Uptime | 99.5% (allows ~3.6 hrs/month downtime for free-tier infra) |
| **Scalability** | Concurrent users (P0) | 500 |
| **Scalability** | Drug database size | 253,000+ formulations |
| **Data freshness** | Online pharmacy prices | Updated daily |
| **Data freshness** | NPPA ceiling prices | Updated monthly |
| **Data freshness** | Jan Aushadhi prices | Updated weekly |
| **Security** | Authentication | JWT with RS256 signing |
| **Security** | Data at rest | PostgreSQL encryption via OS-level disk encryption |
| **Security** | Data in transit | TLS 1.3 everywhere (Cloudflare handles edge TLS) |
| **Security** | PII compliance | DPDP Act 2023 (India's data protection law) |
| **Accessibility** | WCAG compliance | Level AA |
| **SEO** | Server-side rendering | All drug pages SSR via Next.js for search engine indexing |
| **Mobile** | PWA installability | Lighthouse PWA score > 90 |

---

## 3. Architecture Overview

### 3.1 System Architecture Diagram (P0 Free-Tier)

```mermaid
graph TB
    subgraph "Client Layer"
        Browser["Browser / PWA"]
        SW["Service Worker"]
    end

    subgraph "Edge Layer (Cloudflare)"
        CF_DNS["Cloudflare DNS"]
        CF_CDN["Cloudflare CDN"]
        CF_R2["Cloudflare R2<br/>(Scraper Output Storage)"]
    end

    subgraph "Frontend (Vercel)"
        NextJS["Next.js 14<br/>App Router + SSR"]
    end

    subgraph "Oracle Cloud ARM VM (Always Free)"
        subgraph "Docker Compose"
            FastAPI["FastAPI<br/>(Python 3.12)"]
            PG["PostgreSQL 16<br/>+ TimescaleDB"]
            TS["Typesense<br/>(Search Engine)"]
            Redis["Redis 7<br/>(Cache + Queue)"]
        end
    end

    subgraph "CI/CD & Scraping (GitHub)"
        GHA["GitHub Actions<br/>(Cron Scrapers)"]
        Repo["GitHub Repository"]
    end

    subgraph "External Services"
        Resend["Resend<br/>(Email)"]
        Razorpay["Razorpay<br/>(Payments)"]
        GMAPS["Google Maps<br/>Places API"]
        RxNorm["RxNorm API"]
    end

    subgraph "Data Sources"
        NPPA["NPPA<br/>(nppaindia.nic.in)"]
        JA["Jan Aushadhi<br/>(janaushadhi.gov.in)"]
        OneM["1mg.com"]
        NM["Netmeds.com"]
        CSV["Indian Medicine<br/>Dataset (CSV)"]
    end

    Browser -->|HTTPS| CF_DNS
    SW -->|Push Events| Browser
    CF_DNS -->|Proxy| CF_CDN
    CF_CDN -->|Static Assets| NextJS
    CF_CDN -->|API Requests| FastAPI
    NextJS -->|SSR API Calls| FastAPI
    FastAPI -->|Queries| PG
    FastAPI -->|Search| TS
    FastAPI -->|Cache| Redis
    FastAPI -->|Send Email| Resend
    FastAPI -->|Payment API| Razorpay
    FastAPI -->|Pharmacy Lookup| GMAPS
    FastAPI -->|Drug Normalization| RxNorm
    Razorpay -->|Webhooks| FastAPI

    GHA -->|Scrape| NPPA
    GHA -->|Scrape| JA
    GHA -->|Scrape| OneM
    GHA -->|Scrape| NM
    GHA -->|Bootstrap| CSV
    GHA -->|Store Raw Data| CF_R2
    GHA -->|Trigger Ingestion| FastAPI

    style Browser fill:#e1f5fe
    style NextJS fill:#c8e6c9
    style FastAPI fill:#fff9c4
    style PG fill:#f3e5f5
    style TS fill:#f3e5f5
    style Redis fill:#f3e5f5
    style CF_CDN fill:#ffe0b2
    style GHA fill:#e8eaf6
```

### 3.2 Component Responsibilities

| Component | Technology | Role | Free-Tier Limits |
|---|---|---|---|
| **Frontend** | Next.js 14 on Vercel | SSR pages, static assets, client-side interactivity, PWA shell | Vercel Hobby: 100 GB bandwidth/mo, serverless functions |
| **API Server** | FastAPI on Docker (ARM VM) | REST API, business logic, auth, webhook processing | Runs on Oracle ARM VM (4 OCPU, 24 GB RAM) |
| **Primary Database** | PostgreSQL 16 + TimescaleDB on Docker | Drug data, user data, prices, subscriptions, alerts | 200 GB block storage on Oracle VM |
| **Time-Series Store** | TimescaleDB (extension) | Price history hypertable with 90-day retention, continuous aggregates | Shares PostgreSQL instance |
| **Search Engine** | Typesense on Docker | Typo-tolerant full-text search, autocomplete, faceted filtering | ~2 GB RAM allocation on Oracle VM |
| **Cache / Queue** | Redis 7 on Docker | API response caching, rate limiting counters, background job queue | ~512 MB RAM allocation on Oracle VM |
| **CDN / DNS** | Cloudflare Free | DNS management, DDoS protection, edge caching, TLS termination | Unlimited requests on free plan |
| **Object Storage** | Cloudflare R2 | Raw scraper output (JSON/CSV), scraper logs | 10 GB storage, 10M Class B ops/mo free |
| **Email** | Resend | Transactional emails: alerts, password reset, welcome | 3,000 emails/mo free |
| **Payments** | Razorpay | Subscription billing, UPI/card/netbanking | 2% transaction fee, no monthly cost |
| **Scraping** | Scrapy + GitHub Actions | Scheduled data collection from pharmacy websites | GitHub Actions: 2,000 min/mo free |
| **Pharmacy Locations** | Google Maps Places API | Nearby pharmacy discovery | $200/mo free credit ($32/1K requests ≈ 6,250 lookups/mo) |
| **Drug Normalization** | RxNorm REST API | Standardize drug names to canonical forms | Free, no auth, no rate limit |

### 3.3 Network Topology

```
Internet
  │
  ├── Cloudflare (DNS + CDN + WAF)
  │     ├── *.medcompare.in → Vercel (CNAME)
  │     └── api.medcompare.in → Oracle VM Public IP (A record, proxied)
  │
  ├── Vercel
  │     └── Next.js app (SSR + static)
  │           └── Calls api.medcompare.in for data
  │
  └── Oracle Cloud ARM VM (public IP, firewall: 80, 443 only)
        └── Docker Compose
              ├── nginx (reverse proxy, TLS via Cloudflare origin cert)
              │     └── Proxies to FastAPI on :8000
              ├── fastapi (app server, :8000, internal only)
              ├── postgres (TimescaleDB, :5432, internal only)
              ├── typesense (:8108, internal only)
              └── redis (:6379, internal only)
```

All inter-container communication happens on a Docker bridge network. Only nginx is exposed to the host network on ports 80 and 443. PostgreSQL, Typesense, and Redis are never exposed to the internet.

---

## 4. Components and Interfaces

### 4.1 Backend (FastAPI)

#### 4.1.1 Module Structure

```
backend/
├── alembic/                    # Database migrations
│   ├── versions/
│   └── env.py
├── app/
│   ├── main.py                 # FastAPI app factory, middleware, lifespan
│   ├── config.py               # Pydantic Settings (env vars)
│   ├── dependencies.py         # Dependency injection (db session, current user, tier check)
│   ├── routers/
│   │   ├── search.py           # GET /search, /search/autocomplete
│   │   ├── drugs.py            # GET /drugs/{id}, /drugs/{id}/prices, /alternatives, /history
│   │   ├── auth.py             # POST /auth/register, /login, /logout, GET /auth/google/*
│   │   ├── users.py            # GET /users/me, alerts, saved, family
│   │   ├── subscription.py     # POST /users/me/subscription, DELETE
│   │   ├── push.py             # POST /push/subscribe, DELETE /push/unsubscribe
│   │   ├── webhooks.py         # POST /webhooks/razorpay
│   │   ├── affiliate.py        # GET /affiliate/click/{drug_id}/{pharmacy_id}
│   │   ├── pharmacies.py       # GET /pharmacies/nearby
│   │   └── admin.py            # GET /admin/scrapers/status, POST /admin/scrapers/{source}/trigger
│   ├── services/
│   │   ├── search_service.py   # Typesense query builder, cache logic
│   │   ├── drug_service.py     # Drug lookup, alternatives, price history
│   │   ├── auth_service.py     # JWT creation/validation, password hashing, Google OAuth
│   │   ├── alert_service.py    # Alert CRUD, evaluation engine
│   │   ├── subscription_service.py  # Razorpay plan/subscription management
│   │   ├── notification_service.py  # Email (Resend) + push (pywebpush) dispatch
│   │   ├── normalizer_service.py    # 6-step drug name normalization pipeline
│   │   ├── ingestion_service.py     # R2 → normalize → PostgreSQL → Typesense sync
│   │   └── pharmacy_service.py      # Google Maps Places API integration
│   ├── repositories/
│   │   ├── drug_repo.py        # Drug CRUD, price queries, alternative queries
│   │   ├── user_repo.py        # User CRUD, saved medicines, family members
│   │   ├── alert_repo.py       # Alert CRUD
│   │   ├── subscription_repo.py # Razorpay subscription record management
│   │   ├── affiliate_repo.py   # Click tracking
│   │   └── push_repo.py        # Push subscription CRUD
│   ├── models/
│   │   ├── database.py         # SQLAlchemy async engine, session factory
│   │   ├── drug.py             # Drug, DrugAlias, DrugPrice, PriceHistory ORM models
│   │   ├── user.py             # User, Alert, SavedMedicine, FamilyMember ORM models
│   │   ├── pharmacy.py         # Pharmacy ORM model
│   │   ├── subscription.py     # RazorpaySubscription ORM model
│   │   ├── push.py             # PushSubscription ORM model
│   │   └── affiliate.py        # AffiliateClick ORM model
│   ├── schemas/
│   │   ├── drug.py             # Pydantic request/response schemas for drugs
│   │   ├── user.py             # Pydantic schemas for auth, user profile
│   │   ├── alert.py            # Pydantic schemas for alerts
│   │   ├── subscription.py     # Pydantic schemas for subscription management
│   │   └── common.py           # Shared schemas (pagination, error response)
│   └── utils/
│       ├── security.py         # Password hashing (bcrypt), JWT encode/decode
│       ├── rate_limiter.py     # Redis-based sliding window rate limiter
│       ├── cache.py            # Redis cache decorator with TTL
│       └── typesense_sync.py   # PostgreSQL → Typesense document sync
├── scrapers/
│   ├── scrapy.cfg
│   ├── medcompare_scrapers/
│   │   ├── spiders/
│   │   │   ├── onemg_spider.py
│   │   │   ├── netmeds_spider.py
│   │   │   ├── janaushadhi_spider.py
│   │   │   └── nppa_spider.py
│   │   ├── pipelines.py        # JSON export pipeline → R2 upload
│   │   ├── middlewares.py      # Playwright middleware for JS-rendered pages
│   │   └── settings.py
│   └── bootstrap/
│       └── load_csv.py         # One-time Indian Medicine Dataset CSV loader
├── tests/
│   ├── conftest.py             # Fixtures: async db session, test client, auth headers
│   ├── unit/
│   ├── integration/
│   └── e2e/
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── alembic.ini
```

#### 4.1.2 Key Design Patterns

**Repository Pattern**: All database access goes through repository classes. Services never import SQLAlchemy models directly. This enables:
- Easy mocking in unit tests
- Single place to optimize queries
- Clean separation of business logic from data access

```python
# Example: drug_repo.py
class DrugRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(self, drug_id: UUID) -> Drug | None:
        result = await self.session.execute(
            select(Drug).where(Drug.id == drug_id)
        )
        return result.scalar_one_or_none()

    async def get_alternatives(self, salt_composition: str) -> list[Drug]:
        result = await self.session.execute(
            select(Drug)
            .where(Drug.salt_composition == salt_composition)
            .order_by(Drug.canonical_name)
        )
        return list(result.scalars().all())
```

**Dependency Injection**: FastAPI's `Depends()` system wires everything together:

```python
# dependencies.py
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_session_factory() as session:
        yield session

async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    payload = decode_jwt(token)
    user = await UserRepository(db).get_by_id(payload["sub"])
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user

def require_tier(minimum_tier: str):
    """Middleware factory that enforces subscription tier."""
    tier_order = {"free": 0, "plus": 1, "family": 2}
    async def checker(user: User = Depends(get_current_user)):
        if tier_order.get(user.subscription_tier, 0) < tier_order[minimum_tier]:
            raise HTTPException(status_code=403, detail=f"Requires {minimum_tier} tier")
        return user
    return checker
```

**Cache Decorator**: Redis-backed caching with configurable TTL:

```python
# utils/cache.py
def cached(prefix: str, ttl: int = 300):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            cache_key = f"{prefix}:{hash_args(args, kwargs)}"
            cached_value = await redis.get(cache_key)
            if cached_value:
                return json.loads(cached_value)
            result = await func(*args, **kwargs)
            await redis.setex(cache_key, ttl, json.dumps(result, default=str))
            return result
        return wrapper
    return decorator
```

#### 4.1.3 API Endpoint Specification

| Method | Path | Auth | Tier | Description | Request | Response |
|---|---|---|---|---|---|---|
| `GET` | `/api/v1/search` | No | All | Full-text drug search | `?q=paracetamol&limit=20&page=1` | `{results: Drug[], total: int, page: int}` |
| `GET` | `/api/v1/search/autocomplete` | No | All | Typeahead suggestions | `?q=para` | `{suggestions: string[]}` |
| `GET` | `/api/v1/drugs/{id}` | No | All | Drug detail | — | `Drug` with salt, manufacturer, NPPA info |
| `GET` | `/api/v1/drugs/{id}/prices` | No | Tiered | Price comparison | — | `{prices: PriceEntry[]}` (3 for free, all for Plus+) |
| `GET` | `/api/v1/drugs/{id}/alternatives` | No | All | Generic alternatives | — | `{alternatives: Drug[], savings_pct: float}` |
| `GET` | `/api/v1/drugs/{id}/history` | Yes | Plus+ | Price history | `?days=30` | `{history: {pharmacy: str, points: [{date, price}]}[]}` |
| `GET` | `/api/v1/pharmacies/nearby` | No | All | Nearby pharmacies | `?lat=19.07&lng=72.87&radius=5` | `{pharmacies: Pharmacy[]}` |
| `POST` | `/api/v1/auth/register` | No | — | Email registration | `{email, password, name}` | `{access_token, refresh_token, user}` |
| `POST` | `/api/v1/auth/login` | No | — | Email login | `{email, password}` | `{access_token, refresh_token, user}` |
| `GET` | `/api/v1/auth/google` | No | — | Google OAuth redirect | — | 302 redirect to Google |
| `GET` | `/api/v1/auth/google/callback` | No | — | Google OAuth callback | `?code=...&state=...` | 302 redirect to frontend with tokens |
| `POST` | `/api/v1/auth/logout` | Yes | — | Invalidate refresh token | — | `{message: "Logged out"}` |
| `GET` | `/api/v1/users/me` | Yes | All | User profile | — | `User` |
| `GET` | `/api/v1/users/me/alerts` | Yes | Plus+ | List alerts | — | `{alerts: Alert[]}` |
| `POST` | `/api/v1/users/me/alerts` | Yes | Plus+ | Create alert | `{drug_id, target_price, channel}` | `Alert` |
| `DELETE` | `/api/v1/users/me/alerts/{id}` | Yes | Plus+ | Delete alert | — | 204 |
| `GET` | `/api/v1/users/me/saved` | Yes | All | Saved medicines | — | `{medicines: SavedMedicine[]}` |
| `POST` | `/api/v1/users/me/saved` | Yes | All | Save a medicine | `{drug_id, label?}` | `SavedMedicine` |
| `DELETE` | `/api/v1/users/me/saved/{id}` | Yes | All | Remove saved medicine | — | 204 |
| `GET` | `/api/v1/users/me/family` | Yes | Family | List family members | — | `{members: FamilyMember[]}` |
| `POST` | `/api/v1/users/me/family` | Yes | Family | Add family member | `{name, relationship}` | `FamilyMember` |
| `POST` | `/api/v1/users/me/subscription` | Yes | All | Create subscription | `{plan: "plus"\|"family"}` | `{razorpay_subscription_id, short_url}` |
| `DELETE` | `/api/v1/users/me/subscription` | Yes | Plus+ | Cancel subscription | — | `{message: "Cancelled"}` |
| `POST` | `/api/v1/push/subscribe` | Yes | All | Register push subscription | `{endpoint, p256dh, auth}` | 201 |
| `DELETE` | `/api/v1/push/unsubscribe` | Yes | All | Remove push subscription | `{endpoint}` | 204 |
| `POST` | `/api/v1/webhooks/razorpay` | No* | — | Razorpay webhook | Raw body + signature header | 200 |
| `GET` | `/api/v1/affiliate/click/{drug_id}/{pharmacy_id}` | No | All | Track + redirect | — | 302 redirect to pharmacy |
| `GET` | `/api/v1/admin/scrapers/status` | Yes | Admin | Scraper run status | — | `{scrapers: ScraperStatus[]}` |
| `POST` | `/api/v1/admin/scrapers/{source}/trigger` | Yes | Admin | Trigger scraper | — | `{job_id: str}` |

*Razorpay webhook uses HMAC-SHA256 signature verification instead of JWT auth.

### 4.2 Frontend (Next.js)

#### 4.2.1 App Router Structure

```
frontend/
├── public/
│   ├── sw.js                   # Service worker (push notifications + offline cache)
│   ├── manifest.json           # PWA manifest
│   ├── icons/                  # PWA icons (192x192, 512x512)
│   └── favicon.ico
├── src/
│   ├── app/
│   │   ├── layout.tsx          # Root layout: providers, navbar, footer
│   │   ├── page.tsx            # Home: hero + search bar + popular drugs
│   │   ├── search/
│   │   │   └── page.tsx        # Search results page (SSR)
│   │   ├── drug/
│   │   │   └── [id]/
│   │   │       ├── page.tsx    # Drug detail: prices, alternatives, NPPA flag
│   │   │       └── history/
│   │   │           └── page.tsx # Price history chart (Plus+ only)
│   │   ├── pharmacies/
│   │   │   └── page.tsx        # Pharmacy locator with map
│   │   ├── auth/
│   │   │   ├── login/
│   │   │   │   └── page.tsx
│   │   │   ├── register/
│   │   │   │   └── page.tsx
│   │   │   └── callback/
│   │   │       └── page.tsx    # Google OAuth callback handler
│   │   ├── dashboard/
│   │   │   ├── page.tsx        # User dashboard: saved medicines, alerts overview
│   │   │   ├── alerts/
│   │   │   │   └── page.tsx    # Manage price alerts
│   │   │   ├── family/
│   │   │   │   └── page.tsx    # Family profiles (Family tier)
│   │   │   └── subscription/
│   │   │       └── page.tsx    # Subscription management
│   │   ├── pricing/
│   │   │   └── page.tsx        # Pricing page (Free vs Plus vs Family)
│   │   └── admin/
│   │       └── page.tsx        # Admin: scraper status dashboard
│   ├── components/
│   │   ├── ui/                 # Reusable primitives (Button, Input, Card, Modal, Badge)
│   │   ├── SearchBar.tsx       # Autocomplete search with debounce
│   │   ├── DrugCard.tsx        # Drug summary card (name, salt, lowest price, NPPA badge)
│   │   ├── PriceTable.tsx      # Price comparison table with affiliate links
│   │   ├── AlternativesList.tsx # Generic alternatives with savings %
│   │   ├── PriceChart.tsx      # Recharts line chart for price history
│   │   ├── NPPABadge.tsx       # DPCO scheduled / ceiling price indicator
│   │   ├── PharmacyMap.tsx     # Google Maps embed with pharmacy markers
│   │   ├── AlertForm.tsx       # Create/edit price alert form
│   │   ├── SubscriptionCard.tsx # Plan card with Razorpay checkout trigger
│   │   ├── FamilyMemberCard.tsx # Family member with their medicines
│   │   ├── Navbar.tsx          # Navigation with auth state
│   │   ├── Footer.tsx
│   │   └── PushPrompt.tsx      # Push notification permission prompt
│   ├── hooks/
│   │   ├── useAuth.ts          # Auth context: login, logout, token refresh
│   │   ├── useSearch.ts        # Debounced search with autocomplete
│   │   ├── usePush.ts          # Push subscription management
│   │   └── useSubscription.ts  # Razorpay checkout integration
│   ├── lib/
│   │   ├── api.ts              # Axios instance with interceptors (auth, base URL)
│   │   ├── auth.ts             # Token storage, refresh logic
│   │   └── razorpay.ts         # Razorpay checkout script loader
│   ├── providers/
│   │   ├── AuthProvider.tsx    # React context for auth state
│   │   └── QueryProvider.tsx   # TanStack Query provider
│   └── types/
│       ├── drug.ts             # Drug, PriceEntry, Alternative TypeScript types
│       ├── user.ts             # User, Alert, SavedMedicine types
│       └── api.ts              # API response wrapper types
├── next.config.js
├── tailwind.config.ts
├── tsconfig.json
└── package.json
```

#### 4.2.2 Key Pages and Their Data Flow

| Page | Route | Rendering | Data Source | Key Components |
|---|---|---|---|---|
| Home | `/` | SSG + CSR | Static hero; client-side popular drugs API call | `SearchBar`, `DrugCard` grid |
| Search Results | `/search?q=...` | SSR | Server-side Typesense query via FastAPI | `SearchBar`, `DrugCard` list, pagination |
| Drug Detail | `/drug/[id]` | SSR | Server-side drug + prices + alternatives fetch | `PriceTable`, `AlternativesList`, `NPPABadge` |
| Price History | `/drug/[id]/history` | CSR | Client-side (requires auth + Plus tier) | `PriceChart` (Recharts) |
| Pharmacy Locator | `/pharmacies` | CSR | Client-side geolocation + Google Maps API | `PharmacyMap`, pharmacy list |
| Login / Register | `/auth/*` | CSR | Client-side form submission | Form components |
| Dashboard | `/dashboard` | CSR | Client-side (requires auth) | Saved medicines, alerts summary |
| Pricing | `/pricing` | SSG | Static content | `SubscriptionCard` × 3 |

#### 4.2.3 State Management

- **Server state**: TanStack Query (React Query) for all API data. Provides caching, background refetching, optimistic updates, and request deduplication.
- **Auth state**: React Context (`AuthProvider`) holding `user`, `accessToken`, `isAuthenticated`. Persisted to `localStorage` for refresh token; access token kept in memory only.
- **UI state**: Local component state via `useState` / `useReducer`. No global UI state store needed at MVP scale.
- **Search state**: URL search params (`?q=...&page=...`) as source of truth for search, enabling shareable URLs and SSR.

#### 4.2.4 Styling

- **Tailwind CSS** for utility-first styling
- **shadcn/ui** component primitives (built on Radix UI) for accessible, unstyled components
- **Responsive breakpoints**: Mobile-first design. Breakpoints at `sm` (640px), `md` (768px), `lg` (1024px)
- **Dark mode**: System preference detection via `prefers-color-scheme`, toggleable

### 4.3 Scraping Pipeline

#### 4.3.1 Spider Architecture

Each data source has a dedicated Scrapy spider. Spiders output normalized JSON to Cloudflare R2, which is then ingested by the backend's normalization and ingestion pipeline.

| Spider | Source | Schedule | Method | Output Fields |
|---|---|---|---|---|
| `nppa_spider` | nppaindia.nic.in | Monthly (1st) | HTML table scrape via `requests` + `BeautifulSoup` | `drug_name, ceiling_price, dosage_form, strength, pack_size` |
| `janaushadhi_spider` | janaushadhi.gov.in | Weekly (Sunday) | Reverse-engineer SPA API (XHR endpoints) | `product_name, mrp, composition, category` |
| `onemg_spider` | 1mg.com | Daily (2 AM IST) | Scrapy + `scrapy-playwright` for JS rendering | `name, salt, price, mrp, manufacturer, in_stock, url` |
| `netmeds_spider` | netmeds.com | Daily (3 AM IST) | Scrapy + `scrapy-playwright` for JS rendering | `name, salt, price, mrp, manufacturer, in_stock, url` |
| `csv_loader` | Indian Medicine Dataset | One-time bootstrap | Direct CSV parse via `pandas` | `name, salt, price, manufacturer, type, dosage_form` |

#### 4.3.2 Scrapy Configuration

```python
# medcompare_scrapers/settings.py
BOT_NAME = "medcompare"
ROBOTSTXT_OBEY = True
CONCURRENT_REQUESTS = 8
DOWNLOAD_DELAY = 2  # Respectful crawling: 2 seconds between requests
AUTOTHROTTLE_ENABLED = True
AUTOTHROTTLE_TARGET_CONCURRENCY = 4.0

# Playwright integration for JS-rendered sites
DOWNLOAD_HANDLERS = {
    "http": "scrapy_playwright.handler.ScrapyPlaywrightDownloadHandler",
    "https": "scrapy_playwright.handler.ScrapyPlaywrightDownloadHandler",
}
TWISTED_REACTOR = "twisted.internet.asyncioreactor.AsyncioSelectorReactor"
PLAYWRIGHT_BROWSER_TYPE = "chromium"
PLAYWRIGHT_LAUNCH_OPTIONS = {"headless": True}

# Pipeline: validate → deduplicate → export JSON → upload R2
ITEM_PIPELINES = {
    "medcompare_scrapers.pipelines.ValidationPipeline": 100,
    "medcompare_scrapers.pipelines.DeduplicationPipeline": 200,
    "medcompare_scrapers.pipelines.JsonExportPipeline": 300,
    "medcompare_scrapers.pipelines.R2UploadPipeline": 400,
}
```

#### 4.3.3 GitHub Actions Scheduling

```yaml
# .github/workflows/scrape.yml
name: Price Scraping Pipeline
on:
  schedule:
    - cron: '30 20 * * *'    # Daily at 2:00 AM IST (20:30 UTC)
    - cron: '30 21 * * 0'    # Weekly Sunday at 3:00 AM IST (janaushadhi)
    - cron: '0 18 1 * *'     # Monthly 1st at 11:30 PM IST (NPPA)
  workflow_dispatch:           # Manual trigger

jobs:
  scrape:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        spider: [onemg, netmeds]  # Daily spiders
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - run: pip install -r scrapers/requirements.txt
      - run: npx playwright install chromium
      - run: |
          cd scrapers
          scrapy crawl ${{ matrix.spider }}_spider \
            -s R2_BUCKET=${{ secrets.R2_BUCKET }} \
            -s R2_ACCESS_KEY=${{ secrets.R2_ACCESS_KEY }} \
            -s R2_SECRET_KEY=${{ secrets.R2_SECRET_KEY }}
      - name: Trigger ingestion
        run: |
          curl -X POST "https://api.medcompare.in/api/v1/admin/scrapers/${{ matrix.spider }}/trigger" \
            -H "Authorization: Bearer ${{ secrets.ADMIN_API_TOKEN }}" \
            -H "Content-Type: application/json"
```

#### 4.3.4 Data Flow: Scraper → Database

```
1. GitHub Actions triggers spider on schedule
2. Spider crawls source, yields items
3. ValidationPipeline: drops items missing required fields (name, price)
4. DeduplicationPipeline: deduplicates by (name, pharmacy) within a run
5. JsonExportPipeline: writes items to local JSON file
6. R2UploadPipeline: uploads JSON to Cloudflare R2 at path:
     s3://medcompare-scraper-output/{source}/{YYYY-MM-DD}/{source}_prices.json
7. GitHub Actions calls POST /admin/scrapers/{source}/trigger
8. Backend ingestion_service:
   a. Downloads JSON from R2
   b. Runs each item through normalizer_service (6-step pipeline)
   c. Upserts into drug_prices (UNIQUE on drug_id + pharmacy_id)
   d. Inserts into price_history (append-only hypertable)
   e. Triggers Typesense sync for updated drugs
   f. Triggers alert evaluation for drugs with price changes
```

#### 4.3.5 Anti-Blocking Strategy

| Level | Strategy | When to Use |
|---|---|---|
| 1 | Respectful crawling: `DOWNLOAD_DELAY=2`, `ROBOTSTXT_OBEY=True`, rotate User-Agent | Always (default) |
| 2 | Request headers mimicking real browser (Accept, Accept-Language, Referer) | If getting 403s |
| 3 | Scrapy-Playwright for full browser rendering | For JS-heavy SPAs (1mg, Netmeds) |
| 4 | Paid rotating proxies (e.g., ScraperAPI, Bright Data) | Only if direct requests are consistently blocked |

The strategy is progressive: start with Level 1 and escalate only when a source starts blocking. Level 4 (paid proxies) is a post-revenue expense.

### 4.4 Drug Name Normalization Engine

Drug name normalization is the most critical data quality component. Indian pharmacy data is notoriously inconsistent — the same drug appears as "Paracetamol 500mg", "CROCIN 500 MG TAB", "Crocin Advance 500mg Tablet", "PARACETAMOL IP 500MG", etc. The normalization engine maps all variants to a single canonical drug record.

#### 4.4.1 The 6-Step Pipeline

```mermaid
flowchart TD
    A["Raw Drug Name<br/>from Scraper"] --> B["Step 1: Clean & Standardize"]
    B --> C{"Step 2: Exact Match<br/>in drugs table?"}
    C -->|Yes, confidence=1.0| Z["Return Matched Drug ID"]
    C -->|No| D{"Step 3: Fuzzy Match<br/>RapidFuzz score ≥ 85?"}
    D -->|Yes, confidence=score/100| Z
    D -->|No| E{"Step 4: RxNorm API<br/>Lookup?"}
    E -->|Found RxNorm CUI| F["Map CUI → drugs table"]
    F -->|Match found, confidence=0.8| Z
    F -->|No match| G{"Step 5: Salt Composition<br/>Match?"}
    E -->|Not found| G
    G -->|Match found, confidence=0.7| Z
    G -->|No match| H["Step 6: Manual Review Queue"]
    H -->|"confidence=0.0<br/>Flagged for review"| I["Insert as New Drug<br/>(needs_review=true)"]

    style A fill:#e3f2fd
    style Z fill:#c8e6c9
    style H fill:#ffcdd2
    style I fill:#ffcdd2
```

#### 4.4.2 Step Details

**Step 1: Clean & Standardize**

```python
def clean_drug_name(raw_name: str) -> str:
    """Normalize raw drug name for matching."""
    name = raw_name.upper().strip()
    # Remove common suffixes
    for suffix in ["TABLET", "TAB", "CAPSULE", "CAP", "SYRUP", "SYR",
                   "INJECTION", "INJ", "CREAM", "OINTMENT", "DROP", "DROPS"]:
        name = re.sub(rf'\b{suffix}S?\b', '', name)
    # Standardize strength notation
    name = re.sub(r'(\d+)\s*(MG|ML|MCG|GM|G|IU)', r'\1\2', name)
    # Remove special characters except alphanumeric and spaces
    name = re.sub(r'[^A-Z0-9\s\.]', '', name)
    # Collapse whitespace
    name = re.sub(r'\s+', ' ', name).strip()
    return name
```

**Step 2: Exact Match**
- Query `drugs` table and `drug_aliases` table for exact match on cleaned name
- Also check `brand_name` and `canonical_name` columns
- Confidence: **1.0** (perfect match)

**Step 3: Fuzzy Match (RapidFuzz)**
- Use `rapidfuzz.process.extractOne()` against a pre-loaded list of all drug canonical names and brand names
- Scorer: `fuzz.token_sort_ratio` (handles word reordering)
- Threshold: score ≥ 85 is accepted
- Confidence: `score / 100` (e.g., score 92 → confidence 0.92)

```python
from rapidfuzz import process, fuzz

def fuzzy_match(cleaned_name: str, drug_names: list[str]) -> tuple[str, float] | None:
    result = process.extractOne(
        cleaned_name, drug_names,
        scorer=fuzz.token_sort_ratio,
        score_cutoff=85
    )
    if result:
        matched_name, score, _ = result
        return matched_name, score / 100
    return None
```

**Step 4: RxNorm API Lookup**
- Call `https://rxnav.nlm.nih.gov/REST/rxcui.json?name={cleaned_name}`
- If RxNorm returns a CUI (Concept Unique Identifier), look up that CUI in our `drugs.rxnorm_cui` column
- Confidence: **0.8** (API-mediated match, slightly less certain)

```python
async def rxnorm_lookup(drug_name: str) -> str | None:
    """Look up RxNorm CUI for a drug name."""
    url = f"https://rxnav.nlm.nih.gov/REST/rxcui.json?name={quote(drug_name)}"
    async with httpx.AsyncClient() as client:
        resp = await client.get(url, timeout=10)
        data = resp.json()
        cuis = data.get("idGroup", {}).get("rxnormId", [])
        return cuis[0] if cuis else None
```

**Step 5: Salt Composition Match**
- Extract salt composition from the scraped data (if available)
- Match against `drugs.salt_composition` column
- If multiple drugs share the same salt, pick the one with the closest strength match
- Confidence: **0.7** (salt match but brand/formulation may differ)

**Step 6: Manual Review Queue**
- If all automated steps fail, insert the drug as a new record with `needs_review = true`
- Admin dashboard shows unmatched drugs for manual mapping
- Confidence: **0.0** (unmatched)

#### 4.4.3 Confidence Scoring

Every normalization result carries a confidence score:

| Score Range | Meaning | Action |
|---|---|---|
| 1.0 | Exact match | Use directly |
| 0.85–0.99 | High-confidence fuzzy match | Use directly |
| 0.70–0.84 | API or salt-based match | Use but flag for periodic review |
| 0.0 | No match | Insert as new drug, flag for manual review |

The confidence score is stored in the `drug_prices` table (as `normalization_confidence`) so that data quality can be monitored and low-confidence matches can be bulk-reviewed.

#### 4.4.4 Performance Optimization

- **Pre-load drug names**: On startup, load all `canonical_name` and `brand_name` values into memory (~253K strings ≈ 50 MB). Refresh every hour.
- **Batch processing**: Normalization runs in batches of 1,000 items during ingestion.
- **RxNorm caching**: Cache RxNorm API responses in Redis with 7-day TTL (drug names don't change frequently).
- **Skip re-normalization**: If a (raw_name, source) pair was previously normalized with confidence ≥ 0.85, reuse the cached mapping.

### 4.5 Search (Typesense)

#### 4.5.1 Why Typesense

Typesense is chosen over Elasticsearch/OpenSearch for the P0 free-tier deployment:
- **Low resource footprint**: ~200 MB RAM for 253K documents vs 2+ GB for Elasticsearch
- **Built-in typo tolerance**: Levenshtein distance-based, no custom analyzer configuration needed
- **Simple operational model**: Single binary, no JVM, no cluster management
- **Fast**: Sub-10ms search latency for datasets under 1M documents

#### 4.5.2 Index Schema

```json
{
  "name": "drugs",
  "fields": [
    {"name": "id", "type": "string"},
    {"name": "canonical_name", "type": "string", "sort": true},
    {"name": "brand_name", "type": "string", "optional": true},
    {"name": "salt_composition", "type": "string"},
    {"name": "dosage_form", "type": "string", "facet": true},
    {"name": "strength", "type": "string", "facet": true},
    {"name": "manufacturer", "type": "string", "facet": true},
    {"name": "is_generic", "type": "bool", "facet": true},
    {"name": "dpco_scheduled", "type": "bool", "facet": true},
    {"name": "lowest_price", "type": "float", "sort": true, "optional": true},
    {"name": "pharmacy_count", "type": "int32", "sort": true, "optional": true},
    {"name": "aliases", "type": "string[]", "optional": true},
    {"name": "updated_at", "type": "int64"}
  ],
  "default_sorting_field": "canonical_name",
  "token_separators": ["-", "+", "/"],
  "symbols_to_index": ["+"]
}
```

#### 4.5.3 Search Configuration

```python
# Search query parameters
search_params = {
    "q": query,
    "query_by": "canonical_name,brand_name,salt_composition,aliases",
    "query_by_weights": "4,3,2,1",  # Canonical name weighted highest
    "prefix": "true,true,false,true",  # Prefix search on names, not salt
    "typo_tokens_threshold": 3,  # Enable typo tolerance for tokens with 3+ chars
    "num_typos": 2,  # Allow up to 2 typos
    "drop_tokens_threshold": 1,  # Drop tokens if no results with all tokens
    "highlight_full_fields": "canonical_name,brand_name",
    "per_page": limit,
    "page": page,
    "facet_by": "dosage_form,manufacturer,is_generic,dpco_scheduled",
    "sort_by": "_text_match:desc,lowest_price:asc",
}
```

#### 4.5.4 Autocomplete Configuration

```python
# Autocomplete uses a lighter query
autocomplete_params = {
    "q": prefix,
    "query_by": "canonical_name,brand_name,aliases",
    "prefix": "true,true,true",
    "num_typos": 1,
    "per_page": 8,
    "include_fields": "canonical_name,brand_name,dosage_form,strength",
    "highlight_full_fields": "canonical_name,brand_name",
}
```

#### 4.5.5 PostgreSQL → Typesense Sync Strategy

Sync is event-driven, not periodic:

1. **On ingestion**: After `ingestion_service` upserts drug prices, it collects the set of affected `drug_id`s.
2. **Batch sync**: For each affected drug, fetch the full document (drug + lowest price + pharmacy count) from PostgreSQL and upsert into Typesense.
3. **Sync function**:

```python
async def sync_drugs_to_typesense(drug_ids: list[UUID], db: AsyncSession):
    """Sync specific drugs from PostgreSQL to Typesense."""
    drugs = await drug_repo.get_drugs_with_price_summary(drug_ids)
    documents = [
        {
            "id": str(drug.id),
            "canonical_name": drug.canonical_name,
            "brand_name": drug.brand_name,
            "salt_composition": drug.salt_composition,
            "dosage_form": drug.dosage_form,
            "strength": drug.strength,
            "manufacturer": drug.manufacturer,
            "is_generic": drug.is_generic,
            "dpco_scheduled": drug.dpco_scheduled,
            "lowest_price": drug.lowest_price,
            "pharmacy_count": drug.pharmacy_count,
            "aliases": [a.alias_name for a in drug.aliases],
            "updated_at": int(drug.updated_at.timestamp()),
        }
        for drug in drugs
    ]
    # Typesense upsert (import with action=upsert)
    typesense_client.collections["drugs"].documents.import_(
        documents, {"action": "upsert"}
    )
```

4. **Full re-sync**: A nightly job (2 AM IST) does a full re-sync to catch any drift. This is a safety net, not the primary sync mechanism.

---

### 4.6 Subscription & Billing (Razorpay)

#### 4.6.1 Plan Configuration

Two Razorpay plans are created once via API (or dashboard) and referenced by ID:

| Plan | Razorpay Plan ID | Amount | Period | Interval | Description |
|---|---|---|---|---|---|
| Plus | `plan_plus_monthly` | ₹9900 (paise) | monthly | 1 | Unlimited results, 5 alerts, price history |
| Family | `plan_family_monthly` | ₹29900 (paise) | monthly | 1 | All Plus + family profiles, unlimited alerts |

```python
# One-time plan creation (run once during setup)
import razorpay
client = razorpay.Client(auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET))

plus_plan = client.plan.create({
    "period": "monthly",
    "interval": 1,
    "item": {
        "name": "MedCompare Plus",
        "amount": 9900,
        "currency": "INR",
        "description": "Unlimited results, price alerts, price history"
    }
})

family_plan = client.plan.create({
    "period": "monthly",
    "interval": 1,
    "item": {
        "name": "MedCompare Family",
        "amount": 29900,
        "currency": "INR",
        "description": "All Plus features + family profiles, unlimited alerts"
    }
})
```

#### 4.6.2 Subscription Lifecycle

```mermaid
sequenceDiagram
    participant User
    participant Frontend
    participant Backend
    participant Razorpay

    User->>Frontend: Click "Subscribe to Plus"
    Frontend->>Backend: POST /api/v1/users/me/subscription {plan: "plus"}
    Backend->>Razorpay: POST /v1/subscriptions {plan_id, total_count: 0, customer_notify: 1}
    Razorpay-->>Backend: {id, short_url, status: "created"}
    Backend->>Backend: Save to razorpay_subscriptions (status=created)
    Backend-->>Frontend: {razorpay_subscription_id, short_url}
    Frontend->>Frontend: Open Razorpay Checkout with subscription_id

    Note over User,Razorpay: User completes payment via UPI/Card/Netbanking

    Razorpay->>Backend: Webhook: subscription.authenticated
    Backend->>Backend: Update status → authenticated

    Razorpay->>Backend: Webhook: subscription.activated
    Backend->>Backend: Update status → active
    Backend->>Backend: Update user.subscription_tier → plus
    Backend->>Backend: Set user.subscription_expiry

    Note over Razorpay,Backend: Monthly recurring charge

    Razorpay->>Backend: Webhook: subscription.charged
    Backend->>Backend: Extend subscription_expiry by 1 month

    Note over User,Razorpay: User cancels

    User->>Frontend: Click "Cancel Subscription"
    Frontend->>Backend: DELETE /api/v1/users/me/subscription
    Backend->>Razorpay: POST /v1/subscriptions/{id}/cancel
    Razorpay-->>Backend: {status: "cancelled"}
    Backend->>Backend: Update status → cancelled
    Backend->>Backend: User keeps tier until subscription_expiry

    Note over Backend: After expiry date passes
    Backend->>Backend: Cron job downgrades user.subscription_tier → free
```

#### 4.6.3 Webhook Handler

```python
# routers/webhooks.py
@router.post("/webhooks/razorpay")
async def razorpay_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    body = await request.body()
    signature = request.headers.get("X-Razorpay-Signature", "")

    # Verify signature
    try:
        razorpay_client.utility.verify_webhook_signature(
            body.decode(), signature, RAZORPAY_WEBHOOK_SECRET
        )
    except razorpay.errors.SignatureVerificationError:
        raise HTTPException(status_code=400, detail="Invalid signature")

    payload = json.loads(body)
    event = payload["event"]
    subscription_data = payload["payload"]["subscription"]["entity"]
    razorpay_sub_id = subscription_data["id"]

    sub_repo = SubscriptionRepository(db)
    sub = await sub_repo.get_by_razorpay_id(razorpay_sub_id)
    if not sub:
        logger.warning(f"Unknown subscription: {razorpay_sub_id}")
        return {"status": "ignored"}

    event_handlers = {
        "subscription.authenticated": handle_authenticated,
        "subscription.activated": handle_activated,
        "subscription.charged": handle_charged,
        "subscription.pending": handle_pending,
        "subscription.halted": handle_halted,
        "subscription.cancelled": handle_cancelled,
        "subscription.paused": handle_paused,
        "subscription.resumed": handle_resumed,
    }

    handler = event_handlers.get(event)
    if handler:
        await handler(sub, subscription_data, db)
        await db.commit()

    return {"status": "ok"}
```

#### 4.6.4 Tier Enforcement Middleware

Tier checks are implemented as FastAPI dependencies (see Section 4.1.2). The `require_tier()` dependency factory is applied to route handlers:

```python
# routers/drugs.py
@router.get("/drugs/{drug_id}/history")
async def get_price_history(
    drug_id: UUID,
    days: int = Query(default=30, le=90),
    user: User = Depends(require_tier("plus")),
    db: AsyncSession = Depends(get_db),
):
    return await drug_service.get_price_history(drug_id, days, db)

# routers/users.py — alert limit enforcement
@router.post("/users/me/alerts")
async def create_alert(
    alert_data: AlertCreate,
    user: User = Depends(require_tier("plus")),
    db: AsyncSession = Depends(get_db),
):
    # Check alert count limit
    existing_count = await alert_repo.count_active_alerts(user.id, db)
    max_alerts = 5 if user.subscription_tier == "plus" else float("inf")
    if existing_count >= max_alerts:
        raise HTTPException(400, f"Alert limit reached ({max_alerts})")
    return await alert_service.create_alert(user.id, alert_data, db)
```

For the price comparison endpoint, the tier determines how many results are returned:

```python
# services/drug_service.py
async def get_drug_prices(drug_id: UUID, user: User | None, db: AsyncSession):
    prices = await drug_repo.get_prices_for_drug(drug_id, db)
    if not user or user.subscription_tier == "free":
        prices = prices[:3]  # Free tier: top 3 only
    return prices
```

### 4.7 Notifications

#### 4.7.1 Notification Channels

| Channel | Provider | Free Tier Limit | Use Cases |
|---|---|---|---|
| Email | Resend | 3,000/month | Price alerts, welcome email, password reset, subscription confirmations |
| PWA Push | Web Push API (pywebpush) | Unlimited (self-hosted) | Price alerts, price drop notifications |
| WhatsApp | Meta Business API | Post-revenue | Price alerts (future) |

#### 4.7.2 Email via Resend

```python
# services/notification_service.py
import resend

resend.api_key = settings.RESEND_API_KEY

async def send_email(to: str, subject: str, html: str):
    """Send transactional email via Resend."""
    resend.Emails.send({
        "from": "MedCompare <alerts@medcompare.in>",
        "to": [to],
        "subject": subject,
        "html": html,
    })
```

Email templates (HTML):
- **Price Alert**: "💊 {drug_name} is now ₹{price} at {pharmacy} — below your target of ₹{target_price}!"
- **Welcome**: Account creation confirmation with getting-started guide
- **Password Reset**: Reset link with 1-hour expiry
- **Subscription Activated**: Tier benefits summary
- **Subscription Expiring**: 3-day warning before expiry

#### 4.7.3 PWA Push via pywebpush

```python
from pywebpush import webpush, WebPushException

async def send_push_notification(
    subscription_info: dict,  # {endpoint, keys: {p256dh, auth}}
    title: str,
    body: str,
    url: str,
):
    """Send push notification to a single subscription."""
    payload = json.dumps({
        "title": title,
        "body": body,
        "icon": "/icons/icon-192x192.png",
        "badge": "/icons/badge-72x72.png",
        "url": url,
        "tag": f"alert-{hash(body)}",  # Deduplicate notifications
    })
    try:
        webpush(
            subscription_info=subscription_info,
            data=payload,
            vapid_private_key=settings.VAPID_PRIVATE_KEY,
            vapid_claims={"sub": f"mailto:{settings.VAPID_EMAIL}"},
        )
    except WebPushException as e:
        if e.response and e.response.status_code == 410:
            # Subscription expired — remove from database
            await push_repo.delete_by_endpoint(subscription_info["endpoint"])
        else:
            logger.error(f"Push failed: {e}")
```

#### 4.7.4 Alert Evaluation Job

The alert evaluation job runs after each price ingestion cycle. It is triggered by the ingestion service, not by a separate cron.

```python
async def evaluate_alerts(changed_drug_ids: list[UUID], db: AsyncSession):
    """Check if any active alerts are triggered by new prices."""
    alerts = await alert_repo.get_active_alerts_for_drugs(changed_drug_ids, db)

    for alert in alerts:
        # Skip if triggered within cooldown period (24 hours)
        if alert.last_triggered_at and (
            datetime.utcnow() - alert.last_triggered_at < timedelta(hours=24)
        ):
            continue

        # Get current lowest price for this drug
        lowest_price = await drug_repo.get_lowest_price(alert.drug_id, db)
        if lowest_price and lowest_price.price <= alert.target_price:
            # Trigger alert
            user = await user_repo.get_by_id(alert.user_id, db)
            drug = await drug_repo.get_by_id(alert.drug_id, db)
            pharmacy = await pharmacy_repo.get_by_id(lowest_price.pharmacy_id, db)

            if alert.channel in ("email", "both"):
                await send_price_alert_email(user.email, drug, pharmacy, lowest_price)

            if alert.channel in ("push", "both"):
                subscriptions = await push_repo.get_user_subscriptions(user.id, db)
                for sub in subscriptions:
                    await send_push_notification(
                        subscription_info={"endpoint": sub.endpoint, "keys": {"p256dh": sub.p256dh, "auth": sub.auth}},
                        title=f"💊 Price Drop: {drug.canonical_name}",
                        body=f"Now ₹{lowest_price.price} at {pharmacy.name} (your target: ₹{alert.target_price})",
                        url=f"/drug/{drug.id}",
                    )

            # Update last_triggered_at
            alert.last_triggered_at = datetime.utcnow()
            await db.commit()
```

#### 4.7.5 Notification Budget Management

With Resend's 3,000 emails/month free limit, budget management is critical:

| Email Type | Estimated Volume/Month | Priority |
|---|---|---|
| Price alerts | ~1,500 (300 Plus users × 5 alerts avg) | High |
| Welcome emails | ~500 (new registrations) | High |
| Password resets | ~100 | High |
| Subscription events | ~200 | Medium |
| **Total** | **~2,300** | Within 3K limit |

If approaching the limit, price alerts are prioritized over marketing/informational emails. Push notifications have no limit and serve as the primary alert channel.

---

### 4.8 PWA & Service Worker

#### 4.8.1 Web App Manifest

```json
{
  "name": "MedCompare — Medicine Price Comparison",
  "short_name": "MedCompare",
  "description": "Compare medicine prices across Indian pharmacies",
  "start_url": "/",
  "display": "standalone",
  "background_color": "#ffffff",
  "theme_color": "#0d9488",
  "orientation": "portrait-primary",
  "icons": [
    {"src": "/icons/icon-192x192.png", "sizes": "192x192", "type": "image/png"},
    {"src": "/icons/icon-512x512.png", "sizes": "512x512", "type": "image/png"},
    {"src": "/icons/icon-512x512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}
  ],
  "screenshots": [
    {"src": "/screenshots/search.png", "sizes": "1080x1920", "type": "image/png", "form_factor": "narrow"},
    {"src": "/screenshots/compare.png", "sizes": "1080x1920", "type": "image/png", "form_factor": "narrow"}
  ]
}
```

#### 4.8.2 Service Worker (`public/sw.js`)

```javascript
const CACHE_NAME = 'medcompare-v1';
const STATIC_ASSETS = [
  '/',
  '/manifest.json',
  '/icons/icon-192x192.png',
  '/icons/icon-512x512.png',
];

// Install: cache static assets
self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(STATIC_ASSETS))
  );
  self.skipWaiting();
});

// Activate: clean old caches
self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    )
  );
  self.clients.claim();
});

// Fetch: network-first for API, cache-first for static assets
self.addEventListener('fetch', (event) => {
  const url = new URL(event.request.url);

  if (url.pathname.startsWith('/api/')) {
    // Network-first for API calls
    event.respondWith(
      fetch(event.request).catch(() => caches.match(event.request))
    );
  } else {
    // Cache-first for static assets
    event.respondWith(
      caches.match(event.request).then((cached) => cached || fetch(event.request))
    );
  }
});

// Push notification handler
self.addEventListener('push', (event) => {
  const data = event.data?.json() ?? {};
  event.waitUntil(
    self.registration.showNotification(data.title || 'MedCompare', {
      body: data.body || '',
      icon: data.icon || '/icons/icon-192x192.png',
      badge: data.badge || '/icons/badge-72x72.png',
      tag: data.tag,
      data: { url: data.url || '/' },
    })
  );
});

// Notification click: open the relevant page
self.addEventListener('notificationclick', (event) => {
  event.notification.close();
  const url = event.notification.data?.url || '/';
  event.waitUntil(
    self.clients.matchAll({ type: 'window' }).then((clients) => {
      for (const client of clients) {
        if (client.url.includes(url) && 'focus' in client) return client.focus();
      }
      return self.clients.openWindow(url);
    })
  );
});
```

#### 4.8.3 Push Subscription Flow (Frontend)

```typescript
// hooks/usePush.ts
export function usePush() {
  const { user } = useAuth();

  async function subscribeToPush() {
    if (!('serviceWorker' in navigator) || !('PushManager' in window)) return;

    const registration = await navigator.serviceWorker.ready;
    const subscription = await registration.pushManager.subscribe({
      userVisibleOnly: true,
      applicationServerKey: urlBase64ToUint8Array(process.env.NEXT_PUBLIC_VAPID_PUBLIC_KEY!),
    });

    const { endpoint, keys } = subscription.toJSON();
    await api.post('/push/subscribe', {
      endpoint,
      p256dh: keys!.p256dh,
      auth: keys!.auth,
    });
  }

  async function unsubscribeFromPush() {
    const registration = await navigator.serviceWorker.ready;
    const subscription = await registration.pushManager.getSubscription();
    if (subscription) {
      const { endpoint } = subscription.toJSON();
      await subscription.unsubscribe();
      await api.delete('/push/unsubscribe', { data: { endpoint } });
    }
  }

  return { subscribeToPush, unsubscribeFromPush };
}
```

#### 4.8.4 Offline Caching Strategy

| Resource Type | Strategy | TTL |
|---|---|---|
| Static assets (JS, CSS, images) | Cache-first | Until new SW version |
| HTML pages | Network-first, cache fallback | Stale OK for offline |
| API responses (`/api/v1/search`) | Network-first, no cache | Always fresh |
| API responses (`/api/v1/drugs/{id}`) | Network-first, cache fallback | Stale OK for offline viewing |
| Push notification payloads | Not cached | Real-time only |

The offline experience is intentionally minimal for P0: users can view previously loaded drug pages but cannot perform new searches offline. Full offline support (with IndexedDB) is a post-MVP enhancement.

---

## 5. Data Models

### 5.1 Entity Relationship Diagram

```mermaid
erDiagram
    DRUGS ||--o{ DRUG_ALIASES : has
    DRUGS ||--o{ DRUG_PRICES : "priced at"
    DRUGS ||--o{ PRICE_HISTORY : "tracked in"
    DRUGS ||--o{ ALERTS : "monitored by"
    DRUGS ||--o{ SAVED_MEDICINES : "saved by"
    DRUGS ||--o{ FAMILY_MEDICINES : "assigned to"
    DRUGS ||--o{ AFFILIATE_CLICKS : "clicked for"

    PHARMACIES ||--o{ DRUG_PRICES : "sells"
    PHARMACIES ||--o{ PRICE_HISTORY : "tracked in"
    PHARMACIES ||--o{ AFFILIATE_CLICKS : "clicked at"

    USERS ||--o{ ALERTS : creates
    USERS ||--o{ SAVED_MEDICINES : saves
    USERS ||--o{ FAMILY_MEMBERS : has
    USERS ||--o{ RAZORPAY_SUBSCRIPTIONS : subscribes
    USERS ||--o{ PUSH_SUBSCRIPTIONS : registers
    USERS ||--o{ AFFILIATE_CLICKS : clicks

    FAMILY_MEMBERS ||--o{ FAMILY_MEDICINES : "takes"

    DRUGS {
        uuid id PK
        string canonical_name
        string brand_name
        string salt_composition
        string dosage_form
        string strength
        string manufacturer
        boolean is_generic
        boolean dpco_scheduled
        decimal nppa_ceiling_price
        string rxnorm_cui
        boolean needs_review
        timestamp created_at
        timestamp updated_at
    }

    USERS {
        uuid id PK
        string email UK
        string name
        string auth_provider
        string password_hash
        string subscription_tier
        timestamp subscription_expiry
        timestamp created_at
    }

    DRUG_PRICES {
        uuid id PK
        uuid drug_id FK
        uuid pharmacy_id FK
        decimal price
        decimal mrp
        decimal discount_pct
        boolean in_stock
        string source_url
        float normalization_confidence
        timestamp scraped_at
    }

    PRICE_HISTORY {
        uuid drug_id FK
        uuid pharmacy_id FK
        decimal price
        decimal mrp
        timestamp recorded_at
    }
```

### 5.2 Full Table Definitions

#### 5.2.1 `drugs`

The central table storing all known drug formulations.

```sql
CREATE TABLE drugs (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    canonical_name  VARCHAR(500) NOT NULL,
    brand_name      VARCHAR(500),
    salt_composition VARCHAR(1000) NOT NULL,
    dosage_form     VARCHAR(100) NOT NULL,  -- tablet, capsule, syrup, injection, cream, etc.
    strength        VARCHAR(100),            -- "500mg", "250mg/5ml", etc.
    manufacturer    VARCHAR(500),
    is_generic      BOOLEAN NOT NULL DEFAULT false,
    dpco_scheduled  BOOLEAN NOT NULL DEFAULT false,
    nppa_ceiling_price DECIMAL(10, 2),       -- NULL if not DPCO-scheduled
    rxnorm_cui      VARCHAR(20),             -- RxNorm Concept Unique Identifier
    needs_review    BOOLEAN NOT NULL DEFAULT false,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Indexes
CREATE INDEX idx_drugs_canonical_name ON drugs (canonical_name);
CREATE INDEX idx_drugs_salt_composition ON drugs (salt_composition);
CREATE INDEX idx_drugs_manufacturer ON drugs (manufacturer);
CREATE INDEX idx_drugs_rxnorm_cui ON drugs (rxnorm_cui) WHERE rxnorm_cui IS NOT NULL;
CREATE INDEX idx_drugs_dpco ON drugs (dpco_scheduled) WHERE dpco_scheduled = true;
CREATE INDEX idx_drugs_needs_review ON drugs (needs_review) WHERE needs_review = true;
CREATE INDEX idx_drugs_brand_name ON drugs (brand_name) WHERE brand_name IS NOT NULL;
```

#### 5.2.2 `drug_aliases`

Maps alternative names (brand names, abbreviations, regional names) to canonical drugs.

```sql
CREATE TABLE drug_aliases (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    drug_id     UUID NOT NULL REFERENCES drugs(id) ON DELETE CASCADE,
    alias_name  VARCHAR(500) NOT NULL,
    source      VARCHAR(100) NOT NULL,  -- '1mg', 'netmeds', 'janaushadhi', 'nppa', 'manual'
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_drug_aliases_drug_id ON drug_aliases (drug_id);
CREATE INDEX idx_drug_aliases_name ON drug_aliases (alias_name);
CREATE UNIQUE INDEX idx_drug_aliases_unique ON drug_aliases (drug_id, alias_name, source);
```

#### 5.2.3 `pharmacies`

Registry of all pharmacy sources (online platforms, government stores, brick-and-mortar chains).

```sql
CREATE TABLE pharmacies (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name                VARCHAR(200) NOT NULL,
    type                VARCHAR(20) NOT NULL CHECK (type IN ('online', 'offline', 'government')),
    website_url         VARCHAR(500),
    affiliate_url_tmpl  VARCHAR(1000),  -- Template: "https://1mg.com/buy/{slug}?ref=medcompare"
    commission_type     VARCHAR(20),     -- 'percentage', 'flat', NULL
    commission_value    DECIMAL(10, 2),  -- e.g., 5.00 for 5% or ₹50 flat
    logo_url            VARCHAR(500),
    is_active           BOOLEAN NOT NULL DEFAULT true,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_pharmacies_type ON pharmacies (type);
CREATE INDEX idx_pharmacies_active ON pharmacies (is_active) WHERE is_active = true;
```

#### 5.2.4 `drug_prices`

Current prices — one row per (drug, pharmacy) pair. Upserted on each scrape cycle.

```sql
CREATE TABLE drug_prices (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    drug_id                 UUID NOT NULL REFERENCES drugs(id) ON DELETE CASCADE,
    pharmacy_id             UUID NOT NULL REFERENCES pharmacies(id) ON DELETE CASCADE,
    price                   DECIMAL(10, 2) NOT NULL,
    mrp                     DECIMAL(10, 2),
    discount_pct            DECIMAL(5, 2),
    in_stock                BOOLEAN NOT NULL DEFAULT true,
    source_url              VARCHAR(1000),
    normalization_confidence FLOAT DEFAULT 1.0,
    scraped_at              TIMESTAMPTZ NOT NULL DEFAULT now(),

    CONSTRAINT uq_drug_pharmacy UNIQUE (drug_id, pharmacy_id)
);

CREATE INDEX idx_drug_prices_drug_id ON drug_prices (drug_id);
CREATE INDEX idx_drug_prices_pharmacy_id ON drug_prices (pharmacy_id);
CREATE INDEX idx_drug_prices_price ON drug_prices (drug_id, price ASC);
CREATE INDEX idx_drug_prices_scraped ON drug_prices (scraped_at);
```

#### 5.2.5 `price_history` (TimescaleDB Hypertable)

Append-only time-series table for historical price tracking. Converted to a TimescaleDB hypertable for efficient time-range queries and automatic chunk management.

```sql
CREATE TABLE price_history (
    drug_id     UUID NOT NULL REFERENCES drugs(id) ON DELETE CASCADE,
    pharmacy_id UUID NOT NULL REFERENCES pharmacies(id) ON DELETE CASCADE,
    price       DECIMAL(10, 2) NOT NULL,
    mrp         DECIMAL(10, 2),
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Convert to TimescaleDB hypertable (chunk interval: 7 days)
SELECT create_hypertable('price_history', 'recorded_at', chunk_time_interval => INTERVAL '7 days');

-- Indexes (TimescaleDB automatically creates time-based index)
CREATE INDEX idx_price_history_drug ON price_history (drug_id, recorded_at DESC);
CREATE INDEX idx_price_history_drug_pharmacy ON price_history (drug_id, pharmacy_id, recorded_at DESC);

-- Retention policy: automatically drop data older than 90 days
SELECT add_retention_policy('price_history', INTERVAL '90 days');

-- Continuous aggregate: daily average prices per drug per pharmacy
CREATE MATERIALIZED VIEW price_history_daily
WITH (timescaledb.continuous) AS
SELECT
    drug_id,
    pharmacy_id,
    time_bucket('1 day', recorded_at) AS day,
    AVG(price) AS avg_price,
    MIN(price) AS min_price,
    MAX(price) AS max_price
FROM price_history
GROUP BY drug_id, pharmacy_id, time_bucket('1 day', recorded_at);

-- Refresh policy: refresh daily aggregates every hour
SELECT add_continuous_aggregate_policy('price_history_daily',
    start_offset => INTERVAL '3 days',
    end_offset => INTERVAL '1 hour',
    schedule_interval => INTERVAL '1 hour'
);
```

#### 5.2.6 `users`

```sql
CREATE TABLE users (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email               VARCHAR(320) NOT NULL UNIQUE,
    name                VARCHAR(200) NOT NULL,
    auth_provider       VARCHAR(20) NOT NULL DEFAULT 'email' CHECK (auth_provider IN ('email', 'google')),
    password_hash       VARCHAR(200),  -- NULL for Google OAuth users
    subscription_tier   VARCHAR(20) NOT NULL DEFAULT 'free' CHECK (subscription_tier IN ('free', 'plus', 'family')),
    subscription_expiry TIMESTAMPTZ,   -- NULL for free tier
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_users_email ON users (email);
CREATE INDEX idx_users_subscription ON users (subscription_tier) WHERE subscription_tier != 'free';
```

#### 5.2.7 `alerts`

```sql
CREATE TABLE alerts (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id           UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    drug_id           UUID NOT NULL REFERENCES drugs(id) ON DELETE CASCADE,
    target_price      DECIMAL(10, 2) NOT NULL,
    channel           VARCHAR(20) NOT NULL DEFAULT 'both' CHECK (channel IN ('email', 'push', 'both')),
    is_active         BOOLEAN NOT NULL DEFAULT true,
    last_triggered_at TIMESTAMPTZ,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_alerts_user ON alerts (user_id);
CREATE INDEX idx_alerts_drug ON alerts (drug_id);
CREATE INDEX idx_alerts_active ON alerts (drug_id, is_active) WHERE is_active = true;
```

#### 5.2.8 `saved_medicines`

```sql
CREATE TABLE saved_medicines (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    drug_id     UUID NOT NULL REFERENCES drugs(id) ON DELETE CASCADE,
    label       VARCHAR(200),  -- Optional user-defined label ("Mom's BP medicine")
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),

    CONSTRAINT uq_user_drug UNIQUE (user_id, drug_id)
);

CREATE INDEX idx_saved_medicines_user ON saved_medicines (user_id);
```

#### 5.2.9 `family_members`

```sql
CREATE TABLE family_members (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id      UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name         VARCHAR(200) NOT NULL,
    relationship VARCHAR(50) NOT NULL,  -- 'spouse', 'parent', 'child', 'sibling', 'other'
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_family_members_user ON family_members (user_id);
```

#### 5.2.10 `family_medicines`

```sql
CREATE TABLE family_medicines (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    family_member_id UUID NOT NULL REFERENCES family_members(id) ON DELETE CASCADE,
    drug_id          UUID NOT NULL REFERENCES drugs(id) ON DELETE CASCADE,
    label            VARCHAR(200),
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),

    CONSTRAINT uq_family_drug UNIQUE (family_member_id, drug_id)
);

CREATE INDEX idx_family_medicines_member ON family_medicines (family_member_id);
```

#### 5.2.11 `razorpay_subscriptions`

```sql
CREATE TABLE razorpay_subscriptions (
    id                       UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id                  UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    razorpay_subscription_id VARCHAR(100) NOT NULL UNIQUE,
    razorpay_plan_id         VARCHAR(100) NOT NULL,
    tier                     VARCHAR(20) NOT NULL CHECK (tier IN ('plus', 'family')),
    status                   VARCHAR(30) NOT NULL DEFAULT 'created',
        -- created, authenticated, active, pending, halted, cancelled, paused, completed
    current_start            TIMESTAMPTZ,
    current_end              TIMESTAMPTZ,
    created_at               TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_razorpay_subs_user ON razorpay_subscriptions (user_id);
CREATE INDEX idx_razorpay_subs_status ON razorpay_subscriptions (status) WHERE status = 'active';
```

#### 5.2.12 `push_subscriptions`

```sql
CREATE TABLE push_subscriptions (
    id       UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id  UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    endpoint VARCHAR(1000) NOT NULL UNIQUE,
    p256dh   VARCHAR(200) NOT NULL,
    auth     VARCHAR(200) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_push_subs_user ON push_subscriptions (user_id);
```

#### 5.2.13 `affiliate_clicks`

```sql
CREATE TABLE affiliate_clicks (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id     UUID REFERENCES users(id) ON DELETE SET NULL,  -- NULL for anonymous clicks
    drug_id     UUID NOT NULL REFERENCES drugs(id) ON DELETE CASCADE,
    pharmacy_id UUID NOT NULL REFERENCES pharmacies(id) ON DELETE CASCADE,
    clicked_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_affiliate_clicks_drug ON affiliate_clicks (drug_id);
CREATE INDEX idx_affiliate_clicks_pharmacy ON affiliate_clicks (pharmacy_id);
CREATE INDEX idx_affiliate_clicks_time ON affiliate_clicks (clicked_at);
```

### 5.3 Alembic Migration for TimescaleDB

```python
# alembic/versions/001_initial_schema.py
"""Initial schema with TimescaleDB hypertable."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

def upgrade():
    # Enable TimescaleDB extension
    op.execute("CREATE EXTENSION IF NOT EXISTS timescaledb CASCADE;")

    # Create all tables (standard CREATE TABLE statements as above)
    # ...

    # Convert price_history to hypertable
    op.execute("""
        SELECT create_hypertable('price_history', 'recorded_at',
            chunk_time_interval => INTERVAL '7 days');
    """)

    # Add retention policy
    op.execute("""
        SELECT add_retention_policy('price_history', INTERVAL '90 days');
    """)

    # Create continuous aggregate
    op.execute("""
        CREATE MATERIALIZED VIEW price_history_daily
        WITH (timescaledb.continuous) AS
        SELECT
            drug_id,
            pharmacy_id,
            time_bucket('1 day', recorded_at) AS day,
            AVG(price) AS avg_price,
            MIN(price) AS min_price,
            MAX(price) AS max_price
        FROM price_history
        GROUP BY drug_id, pharmacy_id, time_bucket('1 day', recorded_at);
    """)

    op.execute("""
        SELECT add_continuous_aggregate_policy('price_history_daily',
            start_offset => INTERVAL '3 days',
            end_offset => INTERVAL '1 hour',
            schedule_interval => INTERVAL '1 hour');
    """)

def downgrade():
    op.execute("DROP MATERIALIZED VIEW IF EXISTS price_history_daily CASCADE;")
    op.execute("DROP TABLE IF EXISTS affiliate_clicks CASCADE;")
    op.execute("DROP TABLE IF EXISTS push_subscriptions CASCADE;")
    op.execute("DROP TABLE IF EXISTS razorpay_subscriptions CASCADE;")
    op.execute("DROP TABLE IF EXISTS family_medicines CASCADE;")
    op.execute("DROP TABLE IF EXISTS family_members CASCADE;")
    op.execute("DROP TABLE IF EXISTS saved_medicines CASCADE;")
    op.execute("DROP TABLE IF EXISTS alerts CASCADE;")
    op.execute("DROP TABLE IF EXISTS price_history CASCADE;")
    op.execute("DROP TABLE IF EXISTS drug_prices CASCADE;")
    op.execute("DROP TABLE IF EXISTS pharmacies CASCADE;")
    op.execute("DROP TABLE IF EXISTS drug_aliases CASCADE;")
    op.execute("DROP TABLE IF EXISTS drugs CASCADE;")
    op.execute("DROP TABLE IF EXISTS users CASCADE;")
```

---

## 6. Data Flow Diagrams

### 6.1 User Search Flow

```mermaid
sequenceDiagram
    participant User
    participant Browser
    participant Cloudflare as Cloudflare CDN
    participant NextJS as Next.js (Vercel)
    participant FastAPI as FastAPI (Oracle VM)
    participant Redis
    participant Typesense
    participant PostgreSQL as PostgreSQL

    User->>Browser: Types "paracetamol" in search bar
    Browser->>Browser: Debounce 300ms

    Note over Browser,FastAPI: Autocomplete (client-side)
    Browser->>Cloudflare: GET /api/v1/search/autocomplete?q=para
    Cloudflare->>FastAPI: Forward request
    FastAPI->>Redis: Check cache key "autocomplete:para"
    alt Cache hit
        Redis-->>FastAPI: Cached suggestions
    else Cache miss
        FastAPI->>Typesense: Autocomplete query (prefix search)
        Typesense-->>FastAPI: Top 8 suggestions
        FastAPI->>Redis: Cache with TTL=300s
    end
    FastAPI-->>Cloudflare: {suggestions: ["Paracetamol 500mg", "Paracetamol 650mg", ...]}
    Cloudflare-->>Browser: Response
    Browser->>User: Show dropdown suggestions

    Note over Browser,PostgreSQL: Full Search (SSR on submit)
    User->>Browser: Presses Enter or clicks suggestion
    Browser->>Cloudflare: GET /search?q=paracetamol
    Cloudflare->>NextJS: SSR request
    NextJS->>FastAPI: GET /api/v1/search?q=paracetamol&limit=20
    FastAPI->>Redis: Check cache key "search:paracetamol:20:1"
    alt Cache hit
        Redis-->>FastAPI: Cached results
    else Cache miss
        FastAPI->>Typesense: Full-text search with typo tolerance
        Typesense-->>FastAPI: Matched drug documents with highlights
        FastAPI->>PostgreSQL: Fetch lowest prices for matched drug IDs
        PostgreSQL-->>FastAPI: Price data
        FastAPI->>FastAPI: Merge search results with price data
        FastAPI->>Redis: Cache with TTL=120s
    end
    FastAPI-->>NextJS: {results: [...], total: 47, page: 1}
    NextJS->>NextJS: Render search results page (SSR)
    NextJS-->>Cloudflare: HTML response
    Cloudflare-->>Browser: Rendered page
    Browser->>User: Display search results with prices
```

### 6.2 Price Ingestion Pipeline

```mermaid
sequenceDiagram
    participant Cron as GitHub Actions (Cron)
    participant Spider as Scrapy Spider
    participant Source as Pharmacy Website
    participant R2 as Cloudflare R2
    participant API as FastAPI
    participant Normalizer as Normalization Engine
    participant PG as PostgreSQL
    participant TS as Typesense
    participant AlertEngine as Alert Evaluator

    Cron->>Spider: Trigger spider (e.g., onemg_spider)
    Spider->>Source: Crawl product pages (rate-limited)
    Source-->>Spider: HTML/JSON responses
    Spider->>Spider: Extract: name, salt, price, mrp, stock, url
    Spider->>Spider: Validate & deduplicate items
    Spider->>R2: Upload JSON: /onemg/2026-04-16/onemg_prices.json

    Spider->>API: POST /admin/scrapers/onemg/trigger
    API->>R2: Download onemg_prices.json
    R2-->>API: Raw price data (JSON array)

    loop For each item in batch (1000 at a time)
        API->>Normalizer: Normalize drug name
        Normalizer->>Normalizer: Step 1: Clean & standardize
        Normalizer->>PG: Step 2: Exact match lookup
        alt Exact match found
            PG-->>Normalizer: drug_id (confidence=1.0)
        else No exact match
            Normalizer->>Normalizer: Step 3: Fuzzy match (RapidFuzz)
            alt Fuzzy match ≥ 85
                Normalizer-->>API: drug_id (confidence=score/100)
            else No fuzzy match
                Normalizer->>Normalizer: Steps 4-6: RxNorm → Salt → Manual queue
                Normalizer-->>API: drug_id or new drug (confidence varies)
            end
        end

        API->>PG: UPSERT drug_prices (drug_id, pharmacy_id)
        API->>PG: INSERT price_history (append-only)
    end

    API->>API: Collect changed drug_ids
    API->>TS: Batch upsert updated drug documents
    API->>AlertEngine: Evaluate alerts for changed drugs
    AlertEngine->>PG: Fetch active alerts for changed drugs
    AlertEngine->>AlertEngine: Check price vs target_price
    AlertEngine->>AlertEngine: Send notifications (email/push)
```

### 6.3 Drug Name Normalization

```mermaid
flowchart TD
    A["Input: Raw Drug Name<br/>'CROCIN ADVANCE 500MG TAB'"] --> B["Step 1: Clean & Standardize<br/>'CROCIN ADVANCE 500MG'"]
    B --> C["Step 2: Exact Match<br/>Query drugs + drug_aliases tables"]
    C -->|"Found: drug_id=abc123<br/>confidence=1.0"| DONE["✅ Return drug_id + confidence"]
    C -->|"Not found"| D["Step 3: Fuzzy Match (RapidFuzz)<br/>token_sort_ratio against all drug names"]
    D -->|"Best match: 'Crocin 500mg' score=92<br/>confidence=0.92"| DONE
    D -->|"Best score < 85"| E["Step 4: RxNorm API Lookup<br/>GET /REST/rxcui.json?name=CROCIN+ADVANCE+500MG"]
    E -->|"Found CUI: 161234<br/>Map CUI → drugs table"| F{"CUI exists<br/>in drugs?"}
    F -->|"Yes: drug_id=def456<br/>confidence=0.8"| DONE
    F -->|"No"| G["Step 5: Salt Composition Match<br/>Extract salt from scraper data: 'Paracetamol'"]
    E -->|"No CUI found"| G
    G -->|"Found drugs with same salt<br/>Pick closest strength match<br/>confidence=0.7"| DONE
    G -->|"No salt match"| H["Step 6: Manual Review Queue<br/>Insert new drug record<br/>needs_review=true<br/>confidence=0.0"]
    H --> DONE2["⚠️ Return new drug_id<br/>confidence=0.0"]

    style A fill:#e3f2fd
    style DONE fill:#c8e6c9
    style DONE2 fill:#ffcdd2
    style H fill:#fff3e0
```

### 6.4 Subscription Flow

```mermaid
sequenceDiagram
    participant User
    participant Frontend as Next.js Frontend
    participant Backend as FastAPI Backend
    participant Razorpay
    participant PG as PostgreSQL

    User->>Frontend: Click "Subscribe to Plus (₹99/mo)"
    Frontend->>Backend: POST /api/v1/users/me/subscription {plan: "plus"}
    Backend->>Backend: Validate user is on free tier
    Backend->>Razorpay: POST /v1/subscriptions<br/>{plan_id: "plan_plus_monthly", total_count: 0, customer_notify: 1}
    Razorpay-->>Backend: {id: "sub_xxx", short_url: "https://rzp.io/...", status: "created"}
    Backend->>PG: INSERT razorpay_subscriptions (status=created, tier=plus)
    Backend-->>Frontend: {razorpay_subscription_id: "sub_xxx", short_url: "..."}

    Frontend->>Frontend: Load Razorpay Checkout script
    Frontend->>Razorpay: Open checkout modal with subscription_id
    User->>Razorpay: Complete payment (UPI / Card / Netbanking)

    Note over Razorpay,Backend: Asynchronous webhook delivery

    Razorpay->>Backend: POST /webhooks/razorpay<br/>Event: subscription.authenticated
    Backend->>Backend: Verify HMAC-SHA256 signature
    Backend->>PG: UPDATE razorpay_subscriptions SET status='authenticated'
    Backend-->>Razorpay: 200 OK

    Razorpay->>Backend: POST /webhooks/razorpay<br/>Event: subscription.activated
    Backend->>Backend: Verify signature
    Backend->>PG: UPDATE razorpay_subscriptions SET status='active'
    Backend->>PG: UPDATE users SET subscription_tier='plus', subscription_expiry=now()+30d
    Backend-->>Razorpay: 200 OK

    Note over User,PG: User now has Plus tier access

    Note over Razorpay,Backend: 30 days later — recurring charge

    Razorpay->>Backend: POST /webhooks/razorpay<br/>Event: subscription.charged
    Backend->>Backend: Verify signature
    Backend->>PG: UPDATE users SET subscription_expiry = subscription_expiry + 30d
    Backend-->>Razorpay: 200 OK

    Note over User,Razorpay: User decides to cancel

    User->>Frontend: Click "Cancel Subscription"
    Frontend->>Backend: DELETE /api/v1/users/me/subscription
    Backend->>Razorpay: POST /v1/subscriptions/sub_xxx/cancel {cancel_at_cycle_end: true}
    Razorpay-->>Backend: {status: "cancelled"}
    Backend->>PG: UPDATE razorpay_subscriptions SET status='cancelled'
    Backend-->>Frontend: {message: "Subscription cancelled. Access until {expiry_date}"}

    Note over Backend,PG: After subscription_expiry passes

    Backend->>Backend: Daily cron: check expired subscriptions
    Backend->>PG: UPDATE users SET subscription_tier='free' WHERE subscription_expiry < now()
```

### 6.5 Price Alert Flow

```mermaid
sequenceDiagram
    participant Ingestion as Price Ingestion Pipeline
    participant AlertEval as Alert Evaluator
    participant PG as PostgreSQL
    participant Redis
    participant Email as Resend (Email)
    participant Push as pywebpush (Push)
    participant User

    Ingestion->>Ingestion: Price ingestion complete for source "1mg"
    Ingestion->>AlertEval: evaluate_alerts(changed_drug_ids=[drug_A, drug_B, drug_C])

    AlertEval->>PG: SELECT * FROM alerts WHERE drug_id IN (A, B, C) AND is_active=true
    PG-->>AlertEval: [Alert1(drug_A, target=₹50, user=U1, channel=both),<br/>Alert2(drug_B, target=₹200, user=U2, channel=email)]

    loop For each alert
        AlertEval->>AlertEval: Check cooldown (last_triggered_at + 24h > now?)

        alt Alert1: drug_A
            AlertEval->>PG: SELECT MIN(price) FROM drug_prices WHERE drug_id=drug_A
            PG-->>AlertEval: ₹45 at PharmacyX
            AlertEval->>AlertEval: ₹45 ≤ ₹50 → TRIGGERED!

            AlertEval->>Email: Send price alert email to U1
            Email->>User: 📧 "Paracetamol 500mg is now ₹45 at PharmacyX"

            AlertEval->>PG: SELECT * FROM push_subscriptions WHERE user_id=U1
            PG-->>AlertEval: [PushSub1, PushSub2]
            AlertEval->>Push: Send push to PushSub1
            AlertEval->>Push: Send push to PushSub2
            Push->>User: 🔔 Push notification on device

            AlertEval->>PG: UPDATE alerts SET last_triggered_at=now() WHERE id=Alert1
        end

        alt Alert2: drug_B
            AlertEval->>PG: SELECT MIN(price) FROM drug_prices WHERE drug_id=drug_B
            PG-->>AlertEval: ₹220 at PharmacyY
            AlertEval->>AlertEval: ₹220 > ₹200 → NOT triggered
        end
    end
```

---

## 7. Error Handling

### 7.1 API Error Response Format

All API errors follow a consistent JSON structure:

```json
{
  "error": {
    "code": "DRUG_NOT_FOUND",
    "message": "Drug with ID 'abc-123' not found",
    "status": 404,
    "details": {}
  }
}
```

Standard error codes:

| HTTP Status | Error Code | Description |
|---|---|---|
| 400 | `VALIDATION_ERROR` | Request body/params failed Pydantic validation |
| 400 | `ALERT_LIMIT_REACHED` | User has reached their tier's alert limit |
| 400 | `FAMILY_MEMBER_LIMIT` | User has reached 5 family member limit |
| 400 | `INVALID_SIGNATURE` | Razorpay webhook signature verification failed |
| 401 | `UNAUTHORIZED` | Missing or invalid JWT token |
| 401 | `TOKEN_EXPIRED` | JWT access token has expired |
| 403 | `TIER_REQUIRED` | Feature requires a higher subscription tier |
| 403 | `ADMIN_REQUIRED` | Endpoint requires admin role |
| 404 | `DRUG_NOT_FOUND` | Drug ID does not exist |
| 404 | `ALERT_NOT_FOUND` | Alert ID does not exist or doesn't belong to user |
| 409 | `ALREADY_SAVED` | Drug already in user's saved medicines |
| 409 | `SUBSCRIPTION_EXISTS` | User already has an active subscription |
| 429 | `RATE_LIMITED` | Too many requests (sliding window exceeded) |
| 500 | `INTERNAL_ERROR` | Unexpected server error |
| 503 | `SERVICE_UNAVAILABLE` | Dependency unavailable (Typesense, Redis down) |

Implementation via FastAPI exception handlers:

```python
# main.py
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

app = FastAPI()

class AppError(Exception):
    def __init__(self, code: str, message: str, status: int = 400, details: dict = None):
        self.code = code
        self.message = message
        self.status = status
        self.details = details or {}

@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError):
    return JSONResponse(
        status_code=exc.status,
        content={"error": {"code": exc.code, "message": exc.message, "status": exc.status, "details": exc.details}},
    )

@app.exception_handler(Exception)
async def generic_error_handler(request: Request, exc: Exception):
    logger.exception("Unhandled exception")
    return JSONResponse(
        status_code=500,
        content={"error": {"code": "INTERNAL_ERROR", "message": "An unexpected error occurred", "status": 500}},
    )
```

### 7.2 Scraper Failure Handling

| Failure Type | Detection | Response | Recovery |
|---|---|---|---|
| **Source returns 403/429** | HTTP status code in Scrapy response | Log warning, retry with exponential backoff (3 attempts) | Escalate to Level 2/3 anti-blocking strategy |
| **Source HTML structure changed** | Item validation fails (missing required fields) | Drop item, log error with URL | Alert admin; spider needs selector update |
| **Source is completely down** | Connection timeout / DNS failure | Scrapy retry middleware (3 attempts, 30s delay) | Skip source for this cycle; prices remain stale |
| **R2 upload fails** | `boto3` exception | Retry 3 times with backoff | Save JSON locally in GitHub Actions artifact as fallback |
| **Ingestion API unreachable** | `curl` returns non-200 | GitHub Actions step fails | Manual re-trigger via workflow_dispatch |
| **Normalization failure** | Exception in normalizer pipeline | Log error, skip item, continue batch | Item added to manual review queue |

Scraper health is tracked in a `scraper_runs` metadata table:

```sql
CREATE TABLE scraper_runs (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source      VARCHAR(50) NOT NULL,  -- 'onemg', 'netmeds', 'janaushadhi', 'nppa'
    status      VARCHAR(20) NOT NULL,  -- 'running', 'completed', 'failed'
    items_scraped   INT DEFAULT 0,
    items_ingested  INT DEFAULT 0,
    items_failed    INT DEFAULT 0,
    error_message   TEXT,
    started_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    completed_at TIMESTAMPTZ
);
```

### 7.3 Payment Failure Handling

| Scenario | Razorpay Event | Action |
|---|---|---|
| Payment declined | `subscription.pending` | Update status to pending; user retains current tier for grace period (3 days) |
| Repeated payment failure | `subscription.halted` | Update status to halted; send email warning; downgrade tier after 7-day grace |
| Bank mandate revoked | `subscription.cancelled` | Update status to cancelled; user keeps tier until `current_end` |
| Webhook delivery failure | — | Razorpay retries webhooks for up to 24 hours; idempotent handler prevents duplicate processing |

### 7.4 Push Notification Failure Handling

| Failure | HTTP Status | Action |
|---|---|---|
| Subscription expired | 410 Gone | Delete push subscription from database |
| Payload too large | 413 | Truncate notification body to 4 KB |
| Rate limited by push service | 429 | Retry with exponential backoff (max 3 attempts) |
| Invalid subscription | 404 | Delete push subscription from database |
| Network error | — | Log error, skip this subscription, continue with others |

---

## 8. Security

### 8.1 Authentication Architecture

```mermaid
flowchart TD
    A["User Login Request"] --> B{"Auth Method?"}
    B -->|"Email + Password"| C["Verify bcrypt hash"]
    B -->|"Google OAuth"| D["Redirect to Google"]
    D --> E["Google callback with auth code"]
    E --> F["Exchange code for Google tokens"]
    F --> G["Fetch user info from Google"]
    G --> H["Find or create user in DB"]
    C --> H
    H --> I["Generate JWT Access Token<br/>(RS256, 15 min expiry)"]
    H --> J["Generate Refresh Token<br/>(opaque, 30 day expiry, stored in DB)"]
    I --> K["Return tokens to client"]
    J --> K
    K --> L["Client stores:<br/>Access token: memory only<br/>Refresh token: httpOnly cookie"]
```

#### JWT Token Structure

```python
# Access token payload
{
    "sub": "user-uuid-here",           # User ID
    "email": "<email>",
    "tier": "plus",                     # Subscription tier
    "iat": 1713300000,                  # Issued at
    "exp": 1713300900,                  # Expires in 15 minutes
    "type": "access"
}

# Refresh token: opaque UUID stored in database
# Stored in httpOnly, Secure, SameSite=Lax cookie
```

#### Token Refresh Flow

```python
@router.post("/auth/refresh")
async def refresh_token(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    refresh_token = request.cookies.get("refresh_token")
    if not refresh_token:
        raise HTTPException(401, "No refresh token")

    # Validate refresh token exists and is not expired
    token_record = await auth_service.validate_refresh_token(refresh_token, db)
    if not token_record:
        raise HTTPException(401, "Invalid refresh token")

    # Rotate: invalidate old, issue new
    user = await user_repo.get_by_id(token_record.user_id, db)
    new_access = create_access_token(user)
    new_refresh = await auth_service.rotate_refresh_token(token_record, db)

    response = JSONResponse({"access_token": new_access, "user": user_to_dict(user)})
    response.set_cookie("refresh_token", new_refresh, httponly=True, secure=True, samesite="lax", max_age=30*86400)
    return response
```

### 8.2 Google OAuth Flow

```
1. Frontend: User clicks "Sign in with Google"
2. Frontend: Redirect to GET /api/v1/auth/google
3. Backend: Generate state parameter, store in Redis (5 min TTL)
4. Backend: Redirect to Google OAuth consent screen:
   https://accounts.google.com/o/oauth2/v2/auth?
     client_id={GOOGLE_CLIENT_ID}&
     redirect_uri=https://api.medcompare.in/api/v1/auth/google/callback&
     response_type=code&
     scope=openid email profile&
     state={random_state}
5. User: Grants consent on Google
6. Google: Redirects to callback with ?code=...&state=...
7. Backend: Verify state matches Redis
8. Backend: Exchange code for tokens: POST https://oauth2.googleapis.com/token
9. Backend: Fetch user info: GET https://www.googleapis.com/oauth2/v2/userinfo
10. Backend: Find or create user (match by email)
11. Backend: Generate JWT access + refresh tokens
12. Backend: Redirect to frontend: https://medcompare.in/auth/callback?token={access_token}
    (Refresh token set as httpOnly cookie)
```

### 8.3 Razorpay Webhook Signature Verification

Every incoming webhook request is verified before processing:

```python
import hmac
import hashlib

def verify_razorpay_signature(request_body: bytes, signature: str, secret: str) -> bool:
    expected = hmac.new(
        secret.encode('utf-8'),
        request_body,
        hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature)
```

The webhook endpoint:
1. Reads the raw request body (before JSON parsing)
2. Extracts `X-Razorpay-Signature` header
3. Computes HMAC-SHA256 of body using the webhook secret
4. Compares using constant-time comparison (`hmac.compare_digest`)
5. Rejects with 400 if signature doesn't match

### 8.4 Rate Limiting

Redis-based sliding window rate limiter applied globally and per-endpoint:

| Scope | Limit | Window | Applies To |
|---|---|---|---|
| Global (per IP) | 100 requests | 1 minute | All endpoints |
| Search | 30 requests | 1 minute | `/api/v1/search`, `/api/v1/search/autocomplete` |
| Auth | 5 requests | 5 minutes | `/api/v1/auth/login`, `/api/v1/auth/register` |
| Webhook | 50 requests | 1 minute | `/api/v1/webhooks/razorpay` |
| Admin | 10 requests | 1 minute | `/api/v1/admin/*` |

```python
# utils/rate_limiter.py
async def check_rate_limit(key: str, limit: int, window: int) -> bool:
    """Sliding window rate limiter using Redis sorted sets."""
    now = time.time()
    pipe = redis.pipeline()
    pipe.zremrangebyscore(key, 0, now - window)  # Remove expired entries
    pipe.zadd(key, {str(now): now})               # Add current request
    pipe.zcard(key)                                # Count requests in window
    pipe.expire(key, window)                       # Set TTL on key
    results = await pipe.execute()
    count = results[2]
    return count <= limit
```

### 8.5 CORS Configuration

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://medcompare.in",
        "https://www.medcompare.in",
        "http://localhost:3000",  # Development only
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)
```

### 8.6 Data Encryption

| Layer | Mechanism |
|---|---|
| **In transit** | TLS 1.3 via Cloudflare (edge) + Cloudflare Origin Certificate (origin) |
| **At rest (disk)** | Oracle Cloud block volume encryption (AES-256, managed by OCI) |
| **Passwords** | bcrypt with cost factor 12 |
| **JWT signing** | RS256 (RSA 2048-bit key pair) |
| **Refresh tokens** | Opaque UUID, stored hashed (SHA-256) in database |
| **VAPID keys** | ECDSA P-256 key pair for Web Push |

### 8.7 DPDP Act 2023 Compliance

India's Digital Personal Data Protection Act 2023 applies to this application. Key compliance measures:

| Requirement | Implementation |
|---|---|
| **Consent** | Explicit consent checkbox during registration; separate consent for push notifications |
| **Purpose limitation** | Data collected only for price comparison, alerts, and subscription management |
| **Data minimization** | Only email, name, and optional family member names collected. No Aadhaar, phone (P0), or health records |
| **Right to erasure** | `DELETE /api/v1/users/me` endpoint deletes all user data (cascading deletes on all related tables) |
| **Right to access** | `GET /api/v1/users/me/data-export` returns all user data as JSON |
| **Data breach notification** | Logging and monitoring in place; manual notification process for P0 |
| **Cross-border transfer** | All data stored on Oracle Cloud Mumbai region (ap-mumbai-1). No cross-border transfer. |
| **Privacy policy** | Publicly accessible at `/privacy` — details data collection, usage, retention, and user rights |

### 8.8 Additional Security Measures

- **Input validation**: All request bodies validated via Pydantic models with strict type checking
- **SQL injection prevention**: SQLAlchemy ORM with parameterized queries (no raw SQL with user input)
- **XSS prevention**: Next.js auto-escapes JSX output; Content-Security-Policy header via Cloudflare
- **CSRF protection**: SameSite=Lax cookies for refresh tokens; no cookie-based auth for API calls
- **Dependency scanning**: `pip-audit` and `npm audit` in CI pipeline
- **Secret management**: All secrets in environment variables, never in code. `.env` files in `.gitignore`

---

## 9. Testing Strategy

### 9.1 Testing Pyramid

```mermaid
graph TB
    subgraph "Testing Pyramid"
        E2E["E2E Tests (Playwright)<br/>~20 tests<br/>Critical user flows"]
        INT["Integration Tests (pytest + TestClient)<br/>~80 tests<br/>API endpoints, DB interactions"]
        UNIT["Unit Tests (pytest)<br/>~150 tests<br/>Services, normalizer, utilities"]
    end

    E2E --> INT --> UNIT

    style E2E fill:#ffcdd2
    style INT fill:#fff9c4
    style UNIT fill:#c8e6c9
```

### 9.2 Unit Tests

Unit tests cover individual functions and classes in isolation. External dependencies (database, Redis, Typesense, external APIs) are mocked.

| Module | What to Test | Example Tests |
|---|---|---|
| `normalizer_service.py` | 6-step normalization pipeline | `test_clean_removes_dosage_form_suffixes`, `test_fuzzy_match_above_threshold`, `test_fuzzy_match_below_threshold_falls_through`, `test_rxnorm_lookup_returns_cui`, `test_salt_match_picks_closest_strength` |
| `auth_service.py` | JWT creation/validation, password hashing | `test_create_access_token_contains_claims`, `test_expired_token_raises`, `test_bcrypt_hash_verifies`, `test_invalid_token_raises` |
| `alert_service.py` | Alert evaluation logic | `test_alert_triggers_when_price_below_target`, `test_alert_skipped_during_cooldown`, `test_alert_not_triggered_when_price_above_target` |
| `drug_service.py` | Price limiting by tier, alternatives | `test_free_tier_returns_3_prices`, `test_plus_tier_returns_all_prices`, `test_alternatives_sorted_by_price` |
| `subscription_service.py` | Webhook event handling | `test_activated_event_upgrades_tier`, `test_cancelled_event_preserves_until_expiry`, `test_charged_event_extends_expiry` |
| `utils/rate_limiter.py` | Sliding window logic | `test_under_limit_allows`, `test_over_limit_blocks`, `test_window_expiry_resets` |
| `utils/cache.py` | Cache decorator | `test_cache_hit_returns_cached`, `test_cache_miss_calls_function`, `test_cache_ttl_expires` |

```python
# tests/unit/test_normalizer.py
import pytest
from app.services.normalizer_service import clean_drug_name, NormalizerService

def test_clean_removes_tablet_suffix():
    assert clean_drug_name("Paracetamol 500mg Tablet") == "PARACETAMOL 500MG"

def test_clean_standardizes_strength():
    assert clean_drug_name("Amoxicillin 250 mg Cap") == "AMOXICILLIN 250MG"

def test_clean_removes_special_characters():
    assert clean_drug_name("Crocin® Advance 500mg") == "CROCIN ADVANCE 500MG"

@pytest.mark.asyncio
async def test_exact_match_returns_confidence_1(mock_db):
    normalizer = NormalizerService(mock_db)
    mock_db.execute.return_value.scalar_one_or_none.return_value = mock_drug(id="abc")
    result = await normalizer.normalize("Paracetamol 500mg")
    assert result.drug_id == "abc"
    assert result.confidence == 1.0

@pytest.mark.asyncio
async def test_fuzzy_match_above_threshold(mock_db, mock_drug_names):
    normalizer = NormalizerService(mock_db)
    normalizer._drug_names = mock_drug_names  # ["PARACETAMOL 500MG", "AMOXICILLIN 250MG"]
    result = await normalizer.normalize("PARACETAMOL 500 MG TAB")
    assert result.confidence >= 0.85
```

### 9.3 Integration Tests

Integration tests verify API endpoints with a real (test) database. Uses FastAPI's `TestClient` with an async test database.

```python
# tests/conftest.py
import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from app.main import app
from app.models.database import Base
from app.dependencies import get_db

TEST_DATABASE_URL = "postgresql+asyncpg://test:test@localhost:5433/medcompare_test"

@pytest.fixture(scope="session")
async def test_engine():
    engine = create_async_engine(TEST_DATABASE_URL)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()

@pytest.fixture
async def db_session(test_engine):
    session_factory = async_sessionmaker(test_engine, expire_on_commit=False)
    async with session_factory() as session:
        yield session
        await session.rollback()

@pytest.fixture
async def client(db_session):
    app.dependency_overrides[get_db] = lambda: db_session
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()

@pytest.fixture
async def auth_headers(client):
    """Register a test user and return auth headers."""
    resp = await client.post("/api/v1/auth/register", json={
        "email": "<email>", "password": "TestPass123!", "name": "Test User"
    })
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
```

| Endpoint Group | Test Cases |
|---|---|
| **Search** | `test_search_returns_results`, `test_search_empty_query_returns_400`, `test_autocomplete_returns_suggestions`, `test_search_pagination` |
| **Drugs** | `test_get_drug_by_id`, `test_drug_not_found_returns_404`, `test_get_prices_free_tier_limited_to_3`, `test_get_prices_plus_tier_returns_all`, `test_get_alternatives_by_salt`, `test_price_history_requires_plus` |
| **Auth** | `test_register_creates_user`, `test_register_duplicate_email_returns_409`, `test_login_valid_credentials`, `test_login_invalid_password_returns_401`, `test_logout_invalidates_token` |
| **Alerts** | `test_create_alert_plus_tier`, `test_create_alert_free_tier_returns_403`, `test_alert_limit_enforced_at_5`, `test_delete_alert` |
| **Saved Medicines** | `test_save_medicine`, `test_save_duplicate_returns_409`, `test_delete_saved_medicine` |
| **Family** | `test_create_family_member_family_tier`, `test_family_member_limit_at_5`, `test_family_requires_family_tier` |
| **Subscription** | `test_create_subscription_returns_razorpay_id`, `test_cancel_subscription` |
| **Webhooks** | `test_valid_signature_processes_event`, `test_invalid_signature_returns_400`, `test_unknown_subscription_ignored` |
| **Affiliate** | `test_click_redirects_to_pharmacy`, `test_click_tracked_in_db` |

```python
# tests/integration/test_search.py
@pytest.mark.asyncio
async def test_search_returns_results(client, seed_drugs):
    resp = await client.get("/api/v1/search?q=paracetamol&limit=5")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["results"]) > 0
    assert data["results"][0]["canonical_name"].lower().startswith("paracetamol")

@pytest.mark.asyncio
async def test_get_prices_free_tier_limited(client, seed_drug_with_prices):
    drug_id = seed_drug_with_prices["drug_id"]
    resp = await client.get(f"/api/v1/drugs/{drug_id}/prices")
    assert resp.status_code == 200
    assert len(resp.json()["prices"]) <= 3

@pytest.mark.asyncio
async def test_price_history_requires_plus(client, auth_headers_free, seed_drug_with_prices):
    drug_id = seed_drug_with_prices["drug_id"]
    resp = await client.get(
        f"/api/v1/drugs/{drug_id}/history",
        headers=auth_headers_free,
    )
    assert resp.status_code == 403
    assert resp.json()["error"]["code"] == "TIER_REQUIRED"
```

### 9.4 E2E Tests (Playwright)

End-to-end tests verify critical user flows through the full stack (browser → Next.js → FastAPI → database).

#### 9.4.1 Playwright Configuration

```typescript
// playwright.config.ts
import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: './tests/e2e',
  timeout: 30_000,
  retries: 1,
  use: {
    baseURL: 'http://localhost:3000',
    screenshot: 'only-on-failure',
    trace: 'on-first-retry',
  },
  projects: [
    { name: 'chromium', use: { browserName: 'chromium' } },
    // Chromium-only for service worker testing
  ],
  webServer: {
    command: 'npm run dev',
    port: 3000,
    reuseExistingServer: !process.env.CI,
  },
});
```

#### 9.4.2 Auth Session Reuse

```typescript
// tests/e2e/auth.setup.ts
import { test as setup, expect } from '@playwright/test';

setup('authenticate', async ({ page }) => {
  await page.goto('/auth/login');
  await page.fill('[name="email"]', '<email>');
  await page.fill('[name="password"]', 'TestPass123!');
  await page.click('button[type="submit"]');
  await page.waitForURL('/dashboard');
  await page.context().storageState({ path: 'tests/e2e/.auth/user.json' });
});
```

#### 9.4.3 E2E Test Scenarios

| Test | Flow | Key Assertions |
|---|---|---|
| `test_search_and_view_drug` | Home → type query → see results → click drug → see prices | Search results appear; drug detail page loads; prices table visible |
| `test_generic_alternatives` | Drug detail → click "Generic Alternatives" tab | Alternatives listed; savings percentage shown; Jan Aushadhi badge visible |
| `test_nppa_ceiling_flag` | Search DPCO drug → view detail | NPPA badge visible; ceiling price shown; prices above ceiling flagged |
| `test_register_and_login` | Register → logout → login | Registration succeeds; login succeeds; dashboard accessible |
| `test_google_oauth` | Click "Sign in with Google" → mock OAuth | Redirect to Google; callback processes; user logged in |
| `test_save_medicine` | Login → search → save drug → check dashboard | Drug appears in saved medicines; remove works |
| `test_create_price_alert` | Login (Plus) → drug detail → set alert | Alert created; appears in alerts list; delete works |
| `test_subscription_flow` | Login (Free) → pricing page → subscribe | Razorpay checkout opens; (mock) payment completes; tier upgrades |
| `test_price_history_chart` | Login (Plus) → drug detail → history tab | Chart renders; multiple pharmacy lines visible; date range selector works |
| `test_pharmacy_locator` | Navigate to pharmacies → allow geolocation | Map renders; pharmacy markers visible; filter by type works |
| `test_pwa_install_prompt` | Visit on mobile viewport | Install prompt appears; manifest is valid |
| `test_push_notification_subscribe` | Login → enable notifications | Permission prompt appears; subscription registered |

```typescript
// tests/e2e/search.spec.ts
import { test, expect } from '@playwright/test';

test('search for drug and view prices', async ({ page }) => {
  await page.goto('/');
  const searchInput = page.getByPlaceholder('Search medicines...');
  await searchInput.fill('paracetamol');

  // Wait for autocomplete
  await expect(page.getByRole('listbox')).toBeVisible();
  await page.getByRole('option', { name: /Paracetamol 500mg/i }).click();

  // Verify drug detail page
  await expect(page).toHaveURL(/\/drug\//);
  await expect(page.getByRole('heading', { level: 1 })).toContainText(/Paracetamol/i);

  // Verify price table
  const priceRows = page.locator('[data-testid="price-row"]');
  await expect(priceRows).toHaveCount({ minimum: 1 });

  // Verify prices are sorted ascending
  const prices = await priceRows.locator('[data-testid="price-value"]').allTextContents();
  const numericPrices = prices.map(p => parseFloat(p.replace('₹', '')));
  for (let i = 1; i < numericPrices.length; i++) {
    expect(numericPrices[i]).toBeGreaterThanOrEqual(numericPrices[i - 1]);
  }
});

test('NPPA ceiling price flag displayed', async ({ page }) => {
  // Navigate to a DPCO-scheduled drug
  await page.goto('/search?q=metformin');
  await page.locator('[data-testid="drug-card"]').first().click();

  // Verify NPPA badge
  await expect(page.getByTestId('nppa-badge')).toBeVisible();
  await expect(page.getByTestId('nppa-badge')).toContainText('DPCO Scheduled');

  // Verify ceiling price reference line in price table
  await expect(page.getByTestId('ceiling-price')).toBeVisible();
});
```

### 9.5 Test Data Management

| Approach | Scope | Details |
|---|---|---|
| **Fixtures (conftest.py)** | Unit + Integration | Seed data created per-test via factory functions; rolled back after each test |
| **Test database** | Integration | Separate PostgreSQL database (`medcompare_test`) with TimescaleDB; schema created/dropped per session |
| **Seed script** | E2E | `scripts/seed_test_data.py` populates test DB with 100 drugs, 5 pharmacies, prices, and test users |
| **Mock external APIs** | Unit + Integration | `respx` library for mocking `httpx` calls (RxNorm, Google OAuth, Razorpay) |
| **Playwright fixtures** | E2E | `storageState` for authenticated sessions; `page.route()` for mocking API responses when needed |

```python
# tests/factories.py
from app.models.drug import Drug
from app.models.user import User

def make_drug(**overrides) -> Drug:
    defaults = {
        "canonical_name": "Paracetamol 500mg",
        "brand_name": "Crocin",
        "salt_composition": "Paracetamol",
        "dosage_form": "tablet",
        "strength": "500mg",
        "manufacturer": "GSK",
        "is_generic": False,
        "dpco_scheduled": True,
        "nppa_ceiling_price": 10.50,
    }
    defaults.update(overrides)
    return Drug(**defaults)

def make_user(**overrides) -> User:
    defaults = {
        "email": "<email>",
        "name": "Test User",
        "auth_provider": "email",
        "password_hash": "$2b$12$...",  # Pre-hashed "TestPass123!"
        "subscription_tier": "free",
    }
    defaults.update(overrides)
    return User(**defaults)
```

---

## 10. Deployment (P0 Free-Tier)

### 10.1 Deployment Architecture

```mermaid
graph LR
    subgraph "Developer Machine"
        Code["Source Code"]
    end

    subgraph "GitHub"
        Repo["GitHub Repository"]
        GHA["GitHub Actions"]
    end

    subgraph "Oracle Cloud (ap-mumbai-1)"
        VM["ARM VM<br/>VM.Standard.A1.Flex<br/>4 OCPU, 24 GB RAM"]
        OBJ["OCI Object Storage<br/>(Backups)"]
    end

    subgraph "Vercel"
        Next["Next.js App"]
    end

    subgraph "Cloudflare"
        DNS["DNS + CDN"]
        R2["R2 Storage"]
    end

    Code -->|git push| Repo
    Repo -->|Auto-deploy| Next
    Repo -->|CI/CD| GHA
    GHA -->|SSH deploy| VM
    GHA -->|Scraper output| R2
    VM -->|Daily backup| OBJ
    DNS -->|Proxy| VM
    DNS -->|Proxy| Next
```

### 10.2 Step-by-Step Setup

#### Step 1: Oracle Cloud Account + ARM VM

```bash
# 1. Create Oracle Cloud account at https://cloud.oracle.com
#    - Use a valid credit card (required for PAYG upgrade)
#    - Select home region: ap-mumbai-1 (India West - Mumbai)

# 2. Upgrade to Pay-As-You-Go (prevents idle VM reclamation)
#    - No charges within Always Free limits

# 3. Create ARM VM via OCI Console:
#    - Shape: VM.Standard.A1.Flex
#    - OCPUs: 4, Memory: 24 GB
#    - Image: Canonical Ubuntu 22.04 (aarch64)
#    - Boot volume: 200 GB
#    - VCN: Create new VCN with public subnet
#    - SSH key: Upload your public key

# 4. Configure Security List (firewall):
#    - Ingress: TCP 80 (HTTP), TCP 443 (HTTPS), TCP 22 (SSH)
#    - Egress: All traffic allowed

# 5. Note the public IP address
```

#### Step 2: VM Initial Setup

```bash
# SSH into the VM
ssh -i ~/.ssh/oracle_key ubuntu@<VM_PUBLIC_IP>

# Update system
sudo apt update && sudo apt upgrade -y

# Install Docker (ARM64)
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker ubuntu
newgrp docker

# Install Docker Compose
sudo apt install docker-compose-plugin -y

# Install OCI CLI (for backups)
bash -c "$(curl -L https://raw.githubusercontent.com/oracle/oci-cli/master/scripts/install/install.sh)"

# Create app directory
mkdir -p /home/ubuntu/medcompare
cd /home/ubuntu/medcompare
```

#### Step 3: Docker Compose Configuration

```yaml
# docker-compose.yml
version: '3.8'

services:
  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf:ro
      - ./nginx/certs:/etc/nginx/certs:ro
    depends_on:
      - fastapi
    restart: unless-stopped

  fastapi:
    build:
      context: ./backend
      dockerfile: Dockerfile
    environment:
      - DATABASE_URL=postgresql+asyncpg://medcompare:${DB_PASSWORD}@postgres:5432/medcompare
      - REDIS_URL=redis://redis:6379/0
      - TYPESENSE_HOST=typesense
      - TYPESENSE_PORT=8108
      - TYPESENSE_API_KEY=${TYPESENSE_API_KEY}
      - JWT_PRIVATE_KEY_PATH=/app/keys/private.pem
      - JWT_PUBLIC_KEY_PATH=/app/keys/public.pem
      - RAZORPAY_KEY_ID=${RAZORPAY_KEY_ID}
      - RAZORPAY_KEY_SECRET=${RAZORPAY_KEY_SECRET}
      - RAZORPAY_WEBHOOK_SECRET=${RAZORPAY_WEBHOOK_SECRET}
      - RESEND_API_KEY=${RESEND_API_KEY}
      - GOOGLE_CLIENT_ID=${GOOGLE_CLIENT_ID}
      - GOOGLE_CLIENT_SECRET=${GOOGLE_CLIENT_SECRET}
      - VAPID_PRIVATE_KEY=${VAPID_PRIVATE_KEY}
      - VAPID_PUBLIC_KEY=${VAPID_PUBLIC_KEY}
      - VAPID_EMAIL=${VAPID_EMAIL}
      - GOOGLE_MAPS_API_KEY=${GOOGLE_MAPS_API_KEY}
      - R2_ENDPOINT=${R2_ENDPOINT}
      - R2_ACCESS_KEY=${R2_ACCESS_KEY}
      - R2_SECRET_KEY=${R2_SECRET_KEY}
      - R2_BUCKET=${R2_BUCKET}
      - ADMIN_API_TOKEN=${ADMIN_API_TOKEN}
      - FRONTEND_URL=https://medcompare.in
    volumes:
      - ./keys:/app/keys:ro
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
      typesense:
        condition: service_healthy
    restart: unless-stopped

  postgres:
    image: timescale/timescaledb:latest-pg16
    # Note: timescale/timescaledb provides arm64 images
    environment:
      - POSTGRES_DB=medcompare
      - POSTGRES_USER=medcompare
      - POSTGRES_PASSWORD=${DB_PASSWORD}
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U medcompare"]
      interval: 10s
      timeout: 5s
      retries: 5
    restart: unless-stopped

  typesense:
    image: typesense/typesense:27.1
    # Note: typesense provides arm64 images
    environment:
      - TYPESENSE_API_KEY=${TYPESENSE_API_KEY}
      - TYPESENSE_DATA_DIR=/data
    volumes:
      - tsdata:/data
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8108/health"]
      interval: 10s
      timeout: 5s
      retries: 5
    restart: unless-stopped

  redis:
    image: redis:7-alpine
    volumes:
      - redisdata:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5
    restart: unless-stopped

volumes:
  pgdata:
  tsdata:
  redisdata:
```

#### Step 4: Backend Dockerfile

```dockerfile
# backend/Dockerfile
FROM python:3.12-slim-bookworm

# Install build dependencies for ARM64 pip packages
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libpq-dev curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Run with uvicorn
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
```

#### Step 5: Nginx Configuration

```nginx
# nginx/nginx.conf
events {
    worker_connections 1024;
}

http {
    upstream fastapi {
        server fastapi:8000;
    }

    # Redirect HTTP to HTTPS
    server {
        listen 80;
        server_name api.medcompare.in;
        return 301 https://$host$request_uri;
    }

    server {
        listen 443 ssl;
        server_name api.medcompare.in;

        # Cloudflare Origin Certificate
        ssl_certificate /etc/nginx/certs/origin.pem;
        ssl_certificate_key /etc/nginx/certs/origin-key.pem;

        # Security headers
        add_header X-Frame-Options DENY;
        add_header X-Content-Type-Options nosniff;
        add_header X-XSS-Protection "1; mode=block";

        location / {
            proxy_pass http://fastapi;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;

            # WebSocket support (for future use)
            proxy_http_version 1.1;
            proxy_set_header Upgrade $http_upgrade;
            proxy_set_header Connection "upgrade";
        }
    }
}
```

#### Step 6: Vercel Deployment (Next.js)

```bash
# 1. Install Vercel CLI
npm i -g vercel

# 2. From the frontend/ directory
cd frontend
vercel

# 3. Set environment variables in Vercel dashboard:
#    NEXT_PUBLIC_API_URL=https://api.medcompare.in
#    NEXT_PUBLIC_VAPID_PUBLIC_KEY=<your-vapid-public-key>
#    NEXT_PUBLIC_RAZORPAY_KEY_ID=<your-razorpay-key-id>
#    NEXT_PUBLIC_GOOGLE_MAPS_API_KEY=<your-google-maps-key>

# 4. Configure custom domain in Vercel:
#    medcompare.in → Vercel
#    www.medcompare.in → Vercel
```

#### Step 7: Cloudflare DNS Configuration

```
# DNS Records in Cloudflare Dashboard

Type    Name              Content                 Proxy
A       api               <Oracle VM Public IP>   Proxied (orange cloud)
CNAME   @                 cname.vercel-dns.com    Proxied
CNAME   www               cname.vercel-dns.com    Proxied

# SSL/TLS Settings:
# - Encryption mode: Full (strict)
# - Generate Origin Certificate for api.medcompare.in
# - Download and place in nginx/certs/ on the VM

# Cloudflare R2:
# - Create bucket: medcompare-scraper-output
# - Generate R2 API token with read/write access
```

#### Step 8: GitHub Actions Secrets

Configure these secrets in the GitHub repository settings:

| Secret | Description |
|---|---|
| `ORACLE_VM_HOST` | Oracle VM public IP address |
| `ORACLE_VM_SSH_KEY` | SSH private key for VM access |
| `R2_ENDPOINT` | Cloudflare R2 S3-compatible endpoint |
| `R2_ACCESS_KEY` | Cloudflare R2 access key ID |
| `R2_SECRET_KEY` | Cloudflare R2 secret access key |
| `R2_BUCKET` | `medcompare-scraper-output` |
| `ADMIN_API_TOKEN` | Token for triggering ingestion API |

#### Step 9: Database Backup (Daily)

```bash
# /home/ubuntu/medcompare/scripts/backup.sh
#!/bin/bash
set -euo pipefail

BACKUP_DIR="/tmp/medcompare-backups"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="medcompare_${TIMESTAMP}.sql.gz"

mkdir -p "$BACKUP_DIR"

# Dump database
docker exec medcompare-postgres-1 pg_dump -U medcompare medcompare | gzip > "${BACKUP_DIR}/${BACKUP_FILE}"

# Upload to OCI Object Storage
oci os object put \
  --bucket-name medcompare-backups \
  --file "${BACKUP_DIR}/${BACKUP_FILE}" \
  --name "daily/${BACKUP_FILE}"

# Clean up local backup
rm -f "${BACKUP_DIR}/${BACKUP_FILE}"

# Delete backups older than 30 days from OCI
oci os object bulk-delete \
  --bucket-name medcompare-backups \
  --prefix "daily/" \
  --older-than 30
```

```bash
# Add to crontab
crontab -e
# 0 3 * * * /home/ubuntu/medcompare/scripts/backup.sh >> /var/log/medcompare-backup.log 2>&1
```

### 10.3 CI/CD Pipeline

```yaml
# .github/workflows/deploy.yml
name: Deploy Backend
on:
  push:
    branches: [main]
    paths: ['backend/**']

jobs:
  test:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: timescale/timescaledb:latest-pg16
        env:
          POSTGRES_DB: medcompare_test
          POSTGRES_USER: test
          POSTGRES_PASSWORD: test
        ports: ['5433:5432']
        options: --health-cmd pg_isready --health-interval 10s --health-timeout 5s --health-retries 5
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - run: pip install -r backend/requirements.txt
      - run: cd backend && pytest tests/ -v --tb=short

  deploy:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Deploy to Oracle VM
        uses: appleboy/ssh-action@v1
        with:
          host: ${{ secrets.ORACLE_VM_HOST }}
          username: ubuntu
          key: ${{ secrets.ORACLE_VM_SSH_KEY }}
          script: |
            cd /home/ubuntu/medcompare
            git pull origin main
            docker compose build fastapi
            docker compose up -d fastapi
            docker compose exec fastapi alembic upgrade head
            echo "Deploy complete at $(date)"
```

### 10.4 Environment Variables Reference

| Variable | Service | Description | Example |
|---|---|---|---|
| `DATABASE_URL` | FastAPI | PostgreSQL connection string | `postgresql+asyncpg://medcompare:pass@postgres:5432/medcompare` |
| `REDIS_URL` | FastAPI | Redis connection string | `redis://redis:6379/0` |
| `TYPESENSE_HOST` | FastAPI | Typesense hostname | `typesense` |
| `TYPESENSE_PORT` | FastAPI | Typesense port | `8108` |
| `TYPESENSE_API_KEY` | FastAPI + Typesense | Shared API key | `<random-32-char-string>` |
| `JWT_PRIVATE_KEY_PATH` | FastAPI | Path to RS256 private key | `/app/keys/private.pem` |
| `JWT_PUBLIC_KEY_PATH` | FastAPI | Path to RS256 public key | `/app/keys/public.pem` |
| `RAZORPAY_KEY_ID` | FastAPI | Razorpay API key ID | `rzp_live_...` |
| `RAZORPAY_KEY_SECRET` | FastAPI | Razorpay API key secret | `<secret>` |
| `RAZORPAY_WEBHOOK_SECRET` | FastAPI | Razorpay webhook secret | `<secret>` |
| `RESEND_API_KEY` | FastAPI | Resend email API key | `re_...` |
| `GOOGLE_CLIENT_ID` | FastAPI | Google OAuth client ID | `...apps.googleusercontent.com` |
| `GOOGLE_CLIENT_SECRET` | FastAPI | Google OAuth client secret | `GOCSPX-...` |
| `VAPID_PRIVATE_KEY` | FastAPI | VAPID private key (base64) | `<base64-encoded>` |
| `VAPID_PUBLIC_KEY` | FastAPI + Frontend | VAPID public key (base64) | `<base64-encoded>` |
| `VAPID_EMAIL` | FastAPI | Contact email for VAPID | `admin@medcompare.in` |
| `GOOGLE_MAPS_API_KEY` | FastAPI + Frontend | Google Maps API key | `AIza...` |
| `R2_ENDPOINT` | FastAPI + Scrapers | Cloudflare R2 S3 endpoint | `https://<account>.r2.cloudflarestorage.com` |
| `R2_ACCESS_KEY` | FastAPI + Scrapers | R2 access key | `<key>` |
| `R2_SECRET_KEY` | FastAPI + Scrapers | R2 secret key | `<secret>` |
| `R2_BUCKET` | FastAPI + Scrapers | R2 bucket name | `medcompare-scraper-output` |
| `ADMIN_API_TOKEN` | FastAPI + GitHub Actions | Admin API bearer token | `<random-64-char-string>` |
| `DB_PASSWORD` | Docker Compose | PostgreSQL password | `<strong-password>` |
| `NEXT_PUBLIC_API_URL` | Frontend (Vercel) | Backend API base URL | `https://api.medcompare.in` |
| `NEXT_PUBLIC_VAPID_PUBLIC_KEY` | Frontend (Vercel) | VAPID public key | `<base64-encoded>` |
| `NEXT_PUBLIC_RAZORPAY_KEY_ID` | Frontend (Vercel) | Razorpay key (public) | `rzp_live_...` |
| `NEXT_PUBLIC_GOOGLE_MAPS_API_KEY` | Frontend (Vercel) | Google Maps key (public) | `AIza...` |

---

## Appendix A: Technology Choices

| Category | Chosen | Alternatives Considered | Rationale |
|---|---|---|---|
| **Backend Framework** | FastAPI (Python) | Django REST Framework, Flask, Express.js (Node) | FastAPI: async-native, auto-generated OpenAPI docs, Pydantic validation, excellent for data-heavy apps. Python ecosystem is superior for scraping (Scrapy) and data processing (pandas). |
| **Frontend Framework** | Next.js 14 (TypeScript) | Remix, Nuxt.js (Vue), SvelteKit | Next.js: largest ecosystem, SSR for SEO (critical for drug pages), App Router for modern patterns, Vercel deployment is zero-config. |
| **Database** | PostgreSQL 16 | MySQL, MongoDB, CockroachDB | PostgreSQL: best-in-class for relational data, UUID support, JSONB, excellent extension ecosystem (TimescaleDB). |
| **Time-Series Extension** | TimescaleDB | InfluxDB, QuestDB, plain PostgreSQL partitioning | TimescaleDB: runs as PostgreSQL extension (no separate service), hypertables, continuous aggregates, retention policies. Shares the same database instance. |
| **Search Engine** | Typesense | Elasticsearch, Meilisearch, PostgreSQL full-text search | Typesense: 10x lower memory than Elasticsearch, built-in typo tolerance, simple API, ARM64 support. Meilisearch was close but Typesense has better faceting. |
| **Cache** | Redis 7 | Memcached, KeyDB | Redis: versatile (cache + rate limiting + job queue), sorted sets for rate limiting, pub/sub for future real-time features. |
| **Scraping** | Scrapy + scrapy-playwright | Selenium, Puppeteer, Beautiful Soup only | Scrapy: production-grade framework with middleware, pipelines, auto-throttle, retry logic. scrapy-playwright handles JS-rendered pages. |
| **Email** | Resend | SendGrid, Mailgun, Amazon SES | Resend: 3K/mo free (sufficient for MVP), modern API, good deliverability, simple Python SDK. |
| **Payments** | Razorpay | Stripe, PayU, Cashfree | Razorpay: dominant in India, native subscription API, UPI support, lower fees than Stripe for INR transactions. |
| **CDN / DNS** | Cloudflare Free | AWS CloudFront, Fastly | Cloudflare: free tier is generous (unlimited requests), DDoS protection, R2 storage, Workers (future). |
| **Object Storage** | Cloudflare R2 | AWS S3, OCI Object Storage, MinIO | R2: no egress fees, S3-compatible API, 10 GB free. OCI Object Storage is also free but R2 is simpler for scraper output. |
| **Frontend Hosting** | Vercel Hobby | Netlify, Cloudflare Pages, self-hosted | Vercel: native Next.js support, automatic SSR, edge functions, generous free tier. |
| **Compute** | Oracle Cloud ARM (Always Free) | AWS EC2 t3.micro, GCP e2-micro, Hetzner | Oracle: 4 OCPU + 24 GB RAM is 10x more powerful than AWS/GCP free tiers. ARM is fine for Docker workloads. |
| **Auth** | Custom JWT (bcrypt + RS256) | Supabase Auth, Auth0, Firebase Auth, NextAuth.js | Custom: full control over token lifecycle, no vendor lock-in, no external dependency for auth. Supabase Auth was considered but adds a dependency. |
| **CSS** | Tailwind CSS + shadcn/ui | Material UI, Chakra UI, Ant Design | Tailwind: utility-first, small bundle, no runtime. shadcn/ui: copy-paste components, fully customizable, built on Radix (accessible). |
| **Charts** | Recharts | Chart.js, D3.js, Nivo | Recharts: React-native, declarative API, good for line charts (price history), responsive, lightweight. |
| **State Management** | TanStack Query + React Context | Redux, Zustand, Jotai | TanStack Query handles server state (caching, refetching). React Context for auth. No need for Redux at MVP scale. |
| **Testing (E2E)** | Playwright | Cypress, Selenium | Playwright: faster, multi-browser, service worker support, `webServer` config, better async handling. |
| **Testing (Backend)** | pytest + httpx | unittest, nose2 | pytest: fixtures, async support, parametrize, excellent plugin ecosystem. httpx for async TestClient. |
| **Fuzzy Matching** | RapidFuzz | FuzzyWuzzy, python-Levenshtein | RapidFuzz: 10x faster than FuzzyWuzzy (C++ implementation), MIT license, same API. |
| **Push Notifications** | pywebpush + Web Push API | Firebase Cloud Messaging, OneSignal | pywebpush: self-hosted, no vendor dependency, free. FCM adds Google dependency; OneSignal has usage limits. |

---

## Appendix B: Key Research Findings

### B.1 Razorpay Subscriptions API

**Plan + Subscription Model**: Razorpay uses a two-step model. First, create a Plan (defines amount, period, interval). Then, create Subscriptions against that plan for individual users.

- **Plan creation**: `POST /v1/plans` — defines the billing template. Created once, referenced by ID.
- **Subscription creation**: `POST /v1/subscriptions` — creates a subscription for a customer against a plan. Returns a `short_url` for hosted checkout or a `subscription_id` for embedded checkout.
- **Free trial**: Set `start_at` to a future Unix timestamp. The first charge occurs at `start_at`.
- **Total count**: Set `total_count: 0` for infinite recurring billing (until cancelled).
- **Customer notify**: Set `customer_notify: 1` to let Razorpay send payment reminders.

**Webhook Events** (in lifecycle order):
1. `subscription.authenticated` — Payment method authorized
2. `subscription.activated` — First payment successful, subscription is active
3. `subscription.charged` — Recurring payment successful
4. `subscription.pending` — Payment attempt failed, retrying
5. `subscription.halted` — All retry attempts exhausted
6. `subscription.cancelled` — Subscription cancelled (by user or system)
7. `subscription.completed` — Reached `total_count` (not applicable for infinite subscriptions)
8. `subscription.paused` — Subscription paused by API call
9. `subscription.resumed` — Subscription resumed from paused state

**Signature Verification**: All webhooks include an `X-Razorpay-Signature` header. Verify using HMAC-SHA256:
```python
client.utility.verify_webhook_signature(raw_body, signature, webhook_secret)
```

**Python SDK**: `pip install razorpay` — provides `razorpay.Client` with methods for plans, subscriptions, and utility functions.

### B.2 Oracle Cloud ARM (Always Free Tier)

**VM Specification**: `VM.Standard.A1.Flex` — Ampere Altra ARM processor.
- 4 OCPUs (ARM cores)
- 24 GB RAM
- 200 GB block storage (boot volume)
- 10 TB outbound data transfer per month
- Public IP address (1 included free)

**Key Considerations**:
- **PAYG upgrade**: Upgrading from Free Tier to Pay-As-You-Go prevents Oracle from reclaiming idle VMs. No charges are incurred as long as usage stays within Always Free limits.
- **Ubuntu recommended**: Canonical Ubuntu 22.04 has the best ARM64 support for Docker and Python packages.
- **ARM64 Docker images**: Most official Docker images (PostgreSQL, Redis, Nginx) provide ARM64 variants. TimescaleDB and Typesense both publish ARM64 images.
- **pip package gotchas**: Some Python packages with C extensions need `build-essential` and `libpq-dev` installed for ARM64 compilation. Pre-built wheels may not be available for all packages.
- **Region**: `ap-mumbai-1` (India West - Mumbai) for lowest latency to Indian users.

**Backup Strategy**: Daily `pg_dump` compressed with gzip, uploaded to OCI Object Storage (10 GB free) via the `oci` CLI. 30-day retention.

### B.3 FastAPI + TimescaleDB Integration

**Async SQLAlchemy Setup**:
```python
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

engine = create_async_engine(
    "postgresql+asyncpg://user:pass@host:5432/db",
    pool_size=20,
    max_overflow=10,
    pool_pre_ping=True,
    echo=False,
)
async_session_factory = async_sessionmaker(engine, expire_on_commit=False)
```

**TimescaleDB Hypertable**: Created via Alembic migration using `op.execute()`. The `price_history` table is converted to a hypertable with 7-day chunk intervals. This enables:
- Efficient time-range queries (only relevant chunks are scanned)
- Automatic chunk management (old chunks dropped by retention policy)
- Continuous aggregates for pre-computed daily averages

**Continuous Aggregate**: `price_history_daily` materialized view computes daily `AVG`, `MIN`, `MAX` prices per drug per pharmacy. Refreshed hourly with a 3-day lookback window.

**Retention Policy**: Data older than 90 days is automatically dropped by TimescaleDB's `add_retention_policy()`. This keeps the hypertable size manageable on the 200 GB boot volume.

**Connection Pool**: `pool_size=20` with `max_overflow=10` allows up to 30 concurrent database connections. `pool_pre_ping=True` detects stale connections before use.

### B.4 Next.js PWA + Web Push

**Zero-Dependency PWA**: No `next-pwa` or similar packages needed. The approach uses:
1. `public/manifest.json` — PWA manifest with icons, theme color, display mode
2. `public/sw.js` — Hand-written service worker for caching and push handling
3. Client component that registers the service worker on mount

**VAPID Key Generation**:
```bash
npx web-push generate-vapid-keys
# Output:
# Public Key: BNx...
# Private Key: abc...
```

**Push Subscription Flow**:
1. Frontend calls `registration.pushManager.subscribe()` with VAPID public key
2. Browser returns a `PushSubscription` object with `endpoint`, `p256dh`, and `auth` keys
3. Frontend sends these to `POST /api/v1/push/subscribe`
4. Backend stores in `push_subscriptions` table
5. When sending a notification, backend uses `pywebpush` with the subscription info and VAPID private key

**Service Worker Events**:
- `push` event: Parse payload JSON, call `self.registration.showNotification()`
- `notificationclick` event: Close notification, open the target URL via `clients.openWindow()`

### B.5 Playwright Testing

**webServer Configuration**: Playwright can auto-start the Next.js dev server before running tests. The `webServer` config in `playwright.config.ts` specifies the command and port.

**Auth Session Reuse**: Use `storageState` to save and restore authenticated browser sessions. A setup project runs first to authenticate, saves cookies/localStorage to a JSON file, and subsequent tests load this state.

**Service Worker Testing**: Only Chromium supports service worker interception in Playwright. Tests that verify push notification behavior or offline caching must use the Chromium project.

**API Response Assertions**: Use `page.waitForResponse()` to intercept and assert on API responses during E2E tests:
```typescript
const responsePromise = page.waitForResponse('**/api/v1/search**');
await page.fill('[data-testid="search-input"]', 'paracetamol');
const response = await responsePromise;
expect(response.status()).toBe(200);
const data = await response.json();
expect(data.results.length).toBeGreaterThan(0);
```

---

## Appendix C: Alternative Approaches Considered

### C.1 AWS from Day 1 vs P0 Free-Tier

**Option A: AWS from Day 1**
- EC2 t3.micro (1 vCPU, 1 GB RAM) — free for 12 months only
- RDS PostgreSQL (db.t3.micro) — free for 12 months only
- ElastiCache Redis — no free tier
- Estimated cost after free tier expires: $50–100/month

**Option B (Chosen): Oracle Cloud + Vercel + Cloudflare**
- Oracle ARM VM (4 OCPU, 24 GB RAM) — Always Free (no expiry)
- PostgreSQL + TimescaleDB + Typesense + Redis all on the same VM
- Vercel for frontend — free Hobby tier
- Cloudflare for CDN/DNS — free tier
- Estimated cost: $0/month indefinitely

**Decision**: Option B. The Oracle Cloud Always Free tier provides 24x more RAM than AWS free tier, with no 12-month expiry. This allows running all backend services on a single VM without cost pressure. AWS migration is planned post-revenue when the application needs horizontal scaling, managed services, and multi-AZ availability.

**Migration Path**: When monthly revenue exceeds $200, migrate to:
- AWS ECS Fargate (FastAPI containers)
- Amazon RDS PostgreSQL + TimescaleDB AMI
- Amazon ElastiCache Redis
- Amazon OpenSearch (replace Typesense if scale demands it)
- AWS CloudFront (replace Cloudflare)

### C.2 Microservices vs Monolith

**Option A: Microservices**
- Separate services: Search API, Drug API, User API, Scraper Service, Notification Service
- Inter-service communication via message queue (Redis Streams or RabbitMQ)
- Independent deployment and scaling

**Option B (Chosen): Modular Monolith**
- Single FastAPI application with well-separated modules (routers, services, repositories)
- All modules share the same database and process
- Scrapers run as separate processes (GitHub Actions) but share the same database

**Decision**: Option B. At MVP scale (500 concurrent users), a monolith is simpler to develop, deploy, debug, and operate. The modular structure (repository pattern, service layer) makes future extraction into microservices straightforward if needed. Running microservices on a single VM provides no scaling benefit and adds operational complexity (service discovery, inter-service auth, distributed tracing).

### C.3 Elasticsearch vs Typesense

**Option A: Elasticsearch / OpenSearch**
- Industry standard for full-text search
- Extremely powerful query DSL, aggregations, geo queries
- Requires 2+ GB RAM minimum, JVM-based
- Complex operational model (cluster management, shard allocation)

**Option B (Chosen): Typesense**
- Purpose-built for search-as-you-type experiences
- Built-in typo tolerance (no custom analyzer configuration)
- ~200 MB RAM for 253K documents
- Single binary, no JVM, no cluster management
- ARM64 Docker image available

**Decision**: Option B. For a dataset of 253K drugs with primarily text search needs, Typesense provides equivalent search quality at 10x lower resource cost. The built-in typo tolerance is critical for Indian drug names (users frequently misspell "Paracetamol" as "Paracetamol", "Parcetamol", "Paracitamol"). Elasticsearch's advanced features (geo queries, complex aggregations) are not needed for drug search.

### C.4 Firebase Auth vs Custom Auth

**Option A: Firebase Authentication**
- Managed auth service with Google, email/password, phone OTP
- Free tier: 10K verifications/month (phone), unlimited email/password
- Firebase SDK adds ~50 KB to frontend bundle
- Vendor lock-in to Google ecosystem

**Option B: Supabase Auth**
- Open-source, PostgreSQL-based auth
- Google OAuth, email/password, magic links
- Free tier: 50K MAU
- Adds external dependency (Supabase hosted service)

**Option C (Chosen): Custom JWT Auth**
- bcrypt password hashing, RS256 JWT tokens
- Google OAuth via direct API integration (no SDK)
- Refresh token rotation stored in PostgreSQL
- Full control over token lifecycle, claims, and expiry

**Decision**: Option C. Custom auth avoids external dependencies and vendor lock-in. The implementation is straightforward (~200 lines of code for the auth service). JWT with RS256 allows the frontend to verify tokens without calling the backend. Refresh token rotation prevents token theft. The trade-off is implementing password reset and email verification manually, but these are simple with Resend's email API.

### C.5 Cron-Based Scraping vs Event-Driven Scraping

**Option A (Chosen): Cron-Based (GitHub Actions)**
- Scrapers run on a fixed schedule (daily, weekly, monthly)
- Simple, predictable, easy to monitor
- GitHub Actions provides 2,000 free minutes/month
- No infrastructure to manage for scraper execution

**Option B: Event-Driven (Webhook/Queue)**
- Scrapers triggered by price change signals or user demand
- More responsive but requires always-on scraper infrastructure
- Complex to implement "price change signals" without already having the data

**Decision**: Option A. Pharmacy prices change at most once per day. Daily scraping is sufficient for data freshness. GitHub Actions provides free compute for scraper execution, eliminating the need to run scrapers on the Oracle VM (which should be reserved for serving API traffic). The cron schedule is easy to adjust per source.

---

*End of Document*
