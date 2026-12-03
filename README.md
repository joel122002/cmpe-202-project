# Vacation Rental Platform — The Founders

An end-to-end vacation rental application, similar to Airbnb, for booking and managing short stays. Customers search and book rentals, hosts publish and manage listings, and admins moderate listings and review platform analytics. The system is a FastAPI REST/JSON API with a React web UI, deployed to Google Cloud Platform behind a load balancer on an autoscaled Compute Engine cluster with Cloud SQL for PostgreSQL.

CMPE 202, Fall 2026, Team Project.

## Team

**Team name:** The Founders

| Member | Area of contribution |
| --- | --- |
| Joel Varghese | Platform and integration: FastAPI application setup, configuration, database layer, shared models and schemas, JWT authentication and role enforcement, standard error handling, frontend API client and session handling, app routing, Docker, GCP Terraform infrastructure, UML diagrams, shared integration tests |
| Sagar Parker | Listings and customer discovery: listing lifecycle (create, update, remove), host listing management screens, search API, location and address search, search results and listing detail screens, Google Maps integration |
| Sonit Kumar Pradhan | Bookings and reviews: booking creation with overlap prevention, cancellation, customer bookings screen, review eligibility and submission, review summaries and ratings on listings |
| Mathew Olickal | Admin, analytics and seed data: admin moderation (approve, reject, remove listings), host and admin analytics dashboards, mock data seeding, demo test flows, review and analytics test coverage |

## Project links

| Artifact | Link |
| --- | --- |
| Project Journal | [Weekly scrum report (Google Docs)](https://docs.google.com/document/d/1RgunXSmUsCQooSt-q_so_LeqHdj7RdlKeLq5cMydBm4/edit?usp=sharing), [XP core values (Google Docs)](https://docs.google.com/document/d/1xkwuU1qjlUemumdapt4sdq_W--5eCSWREpoNeGdh2kk/edit?usp=sharing) |
| Sprint backlog | [Sprint Kanban board](https://kanbans.free/boards/k4sEbZeTnJN99CKJXjt9ecpb) |
| Burndown chart | [Sprint burndown charts (Google Sheets)](https://docs.google.com/spreadsheets/d/1w1bn2JpvVbXw8JWc1yjBUBTM15W35JSb/edit?usp=sharing&ouid=102315381844511515893&rtpof=true&sd=true) |
| UML diagrams | [`docs/architecture/diagrams`](docs/architecture/diagrams) |
| UI wireframes | [`docs/wireframes`](docs/wireframes) |

## Contents

- [Feature set](#feature-set)
- [Tech stack](#tech-stack)
- [Architecture](#architecture)
- [Diagrams](#diagrams)
- [UI wireframes](#ui-wireframes)
- [Design decisions](#design-decisions)
- [Business rules](#business-rules)
- [API reference](#api-reference)
- [Data model](#data-model)
- [Cloud deployment (GCP)](#cloud-deployment-gcp)
- [Running locally](#running-locally)
- [Demo accounts and test flows](#demo-accounts-and-test-flows)
- [Testing](#testing)
- [Scope](#scope)

## Feature set

The UI and API expose features based on the signed-in user's role. The frontend hides screens a role cannot use, and the backend enforces every permission.

Stay search is for guests and customers. Hosts and admins cannot book, so after login they land on **My listings** or **Moderation**, and the Search link is hidden for them.

### Customer

- Register and log in as a customer.
- Search rentals by check-in date, check-out date and number of guests. Stays are 1 to 14 nights.
- Optionally set an arrival time. Results then include only homes whose check-in time is at or before that time.
- Search near a place: pick an address or any US ZIP code from Google suggestions, and results show homes within 5, 10, 25, 50 or 100 miles, nearest first, with their distance. City and state filters still match listing addresses exactly.
- Browse results beside an interactive Google Map with a price pin for every home. Selecting a pin highlights the matching card and opens a preview linking to the listing; hovering a card highlights its pin. After moving the map, **Search this area** searches the visible area.
- Only approved listings with enough guest capacity and no overlapping confirmed booking are returned.
- Browse results with photo carousels, location, nightly price, average rating and review count. Carousels visit every saved photo in order; listing details also show all photos as thumbnails.
- See up to three amenities on each result card, with a count of the rest.
- Open a listing to see its description, check-in and checkout times, full amenity list, photos, address on an embedded Google Map, reviews and a booking action for the selected dates.
- Book a stay. The total cost is calculated by the server.
- View upcoming and past bookings with the property name and photo.
- Cancel a booking.
- View the host's saved contact details, timezone and weekly contact hours through a confirmed booking. Cancelling the booking revokes contact access.
- Submit a rating (1 to 5) and an optional comment for a past stay, once per booking.

The search dates and guest count are kept for the browser tab, so they carry over from search to the listing and booking screens.

### Host

- Register and log in as a host.
- Add a listing with name, description, address, city, state, ZIP code, map coordinates, nightly price, maximum guests, check-in time, checkout time, amenities and photos. New listings default to check-in at 3:00 PM and checkout at 11:00 AM. Upload multiple photos, preview, remove and reorder them; the first photo is the cover. Saving waits for uploads to finish and preserves the exact visible order.
- Use Google Places autocomplete in the listing form to fill the address and coordinates, or enter fields manually. Manual address edits discard stale coordinates.
- Save contact email, phone, timezone and weekly contact hours on **Contact & hours**. This host-wide schedule applies across properties and does not restrict bookings.
- View, edit and remove their own listings.
- New and edited listings go to admin approval before customers can see them.
- View an analytics dashboard for their own listings: total listings, total bookings and bookings by ZIP code over 30, 60 or 90 days.

### Admin

- Log in as admin. Admin accounts are seeded and cannot be created through public registration.
- Review the queue of listings waiting for approval.
- Approve new listings so they appear in customer search.
- Reject or remove incomplete or inaccurate listings.
- View a platform-wide analytics dashboard: total listings, total bookings and bookings by ZIP code over 30, 60 or 90 days.

### UI routes

| Route | Role | Screen |
| --- | --- | --- |
| `/login`, `/register` | Public | Sign in and sign up |
| `/search` | Public | Rental search and results |
| `/listings/:id` | Public | Listing details, map, reviews, booking |
| `/bookings` | Customer | My bookings |
| `/bookings/:id/review` | Customer | Review a past stay |
| `/host/listings` | Host | My listings |
| `/host/listings/new`, `/host/listings/:id/edit` | Host | Listing form |
| `/host/analytics` | Host | Host analytics dashboard |
| `/host/profile` | Host | Contact details and weekly contact hours |
| `/admin/listings` | Admin | Listing moderation |
| `/admin/analytics` | Admin | Admin analytics dashboard |

## Tech stack

| Layer | Technology |
| --- | --- |
| Frontend | React, React Router, Vite, react-select |
| Backend | Python 3.12, FastAPI, Uvicorn, Pydantic |
| Persistence | SQLAlchemy 2; SQLite for local development, PostgreSQL 15 (Cloud SQL) in the cloud |
| Authentication | JWT bearer tokens (python-jose), hashed passwords |
| Maps | Google Maps (listing map and address search) |
| Containers | Docker, Docker Compose |
| Infrastructure | Terraform on Google Cloud Platform |
| Testing | pytest, httpx |

## Architecture

The application is a **modular monolith**: one backend deployable, one relational database and one frontend. Features are separated into backend modules (auth, listings, search, bookings, reviews, admin, analytics) by code boundaries and API contracts, not by separate services.

### System architecture (GCP)

The browser loads the UI and calls the API through one global load balancer. The load balancer sends `/api/*` to the backend container and all other paths to the frontend container. Both containers run on every VM in an autoscaled regional managed instance group, and the backend stores data in Cloud SQL over a private IP. The browser loads Google Maps directly.

```mermaid
flowchart TB
    USER["User device<br/>Browser running the React UI<br/>Customer / Host / Admin"]
    MAPS["Google Maps<br/>Listing map / address search"]

    subgraph GCP["Google Cloud project, region us-west1"]
        subgraph OPS["Instance group management"]
            SCALER["Regional autoscaler<br/>CPU target 60%, 1 to 2 VMs"]
            HEALTH["Health checks<br/>GET /health :8000, GET / :5173<br/>auto-healing"]
        end
        LB["Global external Application Load Balancer<br/>Static IP, HTTP :80, optional HTTPS :443<br/>with Google-managed certificate"]
        subgraph VPC["VPC vacation-rental-vpc, subnet 10.10.0.0/24"]
            FW["Firewall rule<br/>TCP 5173 and 8000 from load balancer<br/>and health-check ranges only"]
            subgraph MIG["Regional managed instance group, zones us-west1-a / b / c"]
                subgraph VM["Compute Engine VM (e2-medium) x N"]
                    FE["Frontend container :5173<br/>React UI (Vite)"]
                    BE["Backend container :8000<br/>FastAPI + Uvicorn"]
                end
            end
        end
        subgraph PSA["Private service access"]
            SQL[("Cloud SQL for PostgreSQL 15<br/>private IP only")]
        end
    end

    USER -->|"HTTP(S)"| LB
    USER -->|HTTPS| MAPS
    LB -->|"all other paths"| FE
    LB -->|"/api/*"| BE
    BE -->|"PostgreSQL :5432"| SQL
    FW -.->|admits traffic| MIG
    SCALER -.->|resizes| MIG
    HEALTH -.->|probes| MIG

    classDef user fill:#EAF3FC,stroke:#52769E,color:#142D4E
    classDef ext fill:#F5F3FF,stroke:#7C6FB0,color:#142D4E
    classDef lb fill:#FFF0D9,stroke:#C08A3E,color:#142D4E
    classDef ctl fill:#F5F3FF,stroke:#7C6FB0,color:#142D4E
    classDef fw fill:#FDF2F2,stroke:#C07070,color:#142D4E
    classDef app fill:#E7F5EF,stroke:#3F8F75,color:#142D4E
    classDef data fill:#FFF4D9,stroke:#B7903A,color:#142D4E
    class USER user
    class MAPS ext
    class LB lb
    class SCALER,HEALTH ctl
    class FW fw
    class FE,BE app
    class SQL data
    style GCP fill:#FAFCFF,stroke:#94A3B8,color:#142D4E
    style VPC fill:#FFFFFF,stroke:#CBD5E1,color:#142D4E
    style MIG fill:#F0FDF9,stroke:#3F8F75,color:#142D4E
    style VM fill:#FFFFFF,stroke:#3F8F75,color:#142D4E
    style OPS fill:#FFFFFF,stroke:#CBD5E1,color:#142D4E
    style PSA fill:#FFFCF3,stroke:#D8B56C,color:#142D4E
```

The backend owns all business rules. The frontend handles presentation, form state and API calls, and does not decide whether a booking is valid.

### Backend components

The FastAPI backend is one deployable. Routers handle HTTP, the request protection layer authenticates and validates, the business modules apply the rules, and SQLAlchemy handles persistence.

```mermaid
flowchart TB
    subgraph CLIENT["Browser"]
        UI["Web application<br/>React + React Router<br/>Customer / Host / Admin screens<br/>API client: src/api.js"]
    end

    MAPS["Google Maps<br/>Listing map / address search"]
    REST(("REST / JSON<br/>/api/v1"))

    subgraph BACKEND["FastAPI backend (single deployable)"]
        ROUTES["HTTP routing<br/>Auth / Listings / Search / Bookings<br/>Reviews / Analytics / Admin<br/>app/routers/*"]
        GUARD["Request protection<br/>JWT authentication / role checks<br/>Pydantic validation / CORS<br/>deps.py / security.py / schemas.py"]
        subgraph LOGIC["Business logic"]
            ACCOUNTS["Accounts<br/>Registration / password hashing<br/>modules/auth.py"]
            RENTAL["Rental operations<br/>Listing management / search<br/>Moderation / approval / removal<br/>Booking rules / cancellation<br/>Review eligibility<br/>modules/listings.py, bookings.py, reviews.py"]
            REPORTING["Reporting<br/>Host and system summaries<br/>modules/analytics.py"]
        end
        ORM["Persistence<br/>SQLAlchemy ORM + sessions<br/>User / Listing / Booking / Review<br/>app/db.py + app/models.py"]
    end

    DB[("PostgreSQL (Cloud SQL)<br/>SQLite for local development")]

    UI -.->|uses| REST
    REST --- ROUTES
    UI -.->|HTTPS| MAPS
    ROUTES -.->|uses| GUARD
    ROUTES -.-> ACCOUNTS
    ROUTES -.-> RENTAL
    ROUTES -.-> REPORTING
    ROUTES -.->|direct route queries| ORM
    ACCOUNTS -.-> ORM
    RENTAL -.-> ORM
    REPORTING -.-> ORM
    ORM -.->|SQL| DB

    classDef ui fill:#EAF3FC,stroke:#52769E,color:#142D4E
    classDef ext fill:#F5F3FF,stroke:#7C6FB0,color:#142D4E
    classDef svc fill:#F0F6FD,stroke:#52769E,color:#142D4E
    classDef core fill:#F0FDF9,stroke:#3F8F75,color:#142D4E
    classDef data fill:#FFF8E8,stroke:#B7903A,color:#142D4E
    class UI ui
    class MAPS ext
    class ROUTES,ACCOUNTS,RENTAL,REPORTING svc
    class GUARD,ORM core
    class DB data
    style CLIENT fill:#FAFCFF,stroke:#CBD5E1,color:#142D4E
    style BACKEND fill:#FAFCFF,stroke:#94A3B8,color:#142D4E
    style LOGIC fill:#FFFFFF,stroke:#CBD5E1,color:#142D4E
```

### Request lifecycle

```mermaid
flowchart LR
    A["HTTP request"] --> B["Router<br/>app/routers"] --> C["Authentication<br/>JWT"] --> D["Role authorization"] --> E["Validation<br/>Pydantic"] --> F["Module service<br/>business rules"] --> G["Database<br/>SQLAlchemy"] --> H["JSON response<br/>data / error envelope"]
```

### Repository layout

```text
backend/
  app/
    main.py          FastAPI app, CORS, router registration, health checks
    config.py        Environment settings
    db.py            SQLAlchemy engine and sessions
    deps.py          Authentication and role dependencies
    errors.py        Standard error envelope and handlers
    models.py        Users, listings, bookings, reviews and status enums
    schemas.py       Request and response schemas
    security.py      Password hashing and JWT handling
    seed.py          Mock data for demo and testing
    modules/         Business logic per feature
    routers/         HTTP endpoints per feature
  tests/             API integration tests
frontend/
  src/               React screens, API client, styles
infra/gcp/           Terraform for the GCP deployment
docs/architecture/diagrams/   UML diagrams (PlantUML source, SVG, PNG)
docs/wireframes/              UI wireframes
docker-compose.yml   Local two-container setup
```

## Diagrams

Each diagram has a PlantUML source (`.puml`), a scalable SVG export and a PNG export in [`docs/architecture/diagrams`](docs/architecture/diagrams).

### Component diagram

The UI, the backend's routers and feature modules, the shared platform components (auth, validation, persistence), the database (Cloud SQL PostgreSQL in the cloud, SQLite locally) and the external Google Maps service used for the listing map and address search.

![Component diagram](docs/architecture/diagrams/component-diagram.png)

[SVG](docs/architecture/diagrams/component-diagram.svg) · [PlantUML](docs/architecture/diagrams/component-diagram.puml)

### Deployment diagram

The UML deployment view of the GCP environment. The React app runs in the user's browser and reaches the system through the global external Application Load Balancer. The load balancer's URL map sends `/api/*` to the backend container (port 8000) and all other paths to the frontend container (port 5173). Both containers run under Docker on each Compute Engine VM in the autoscaled regional managed instance group. The backend connects to PostgreSQL 15 on Cloud SQL over a private IP.

![Deployment diagram](docs/architecture/diagrams/deployment-diagram.png)

[SVG](docs/architecture/diagrams/deployment-diagram.svg) · [PlantUML](docs/architecture/diagrams/deployment-diagram.puml)

### GCP cloud architecture diagram

The infrastructure view of the Terraform deployment in `infra/gcp`. It shows the load balancer with optional managed HTTPS, the VPC and subnet, the managed instance group spread across zones `us-west1-a`, `b` and `c`, and the firewall rule that admits only load balancer and health check traffic. It also shows the CPU-based autoscaler, the health checks that drive auto-healing, and Cloud SQL reached through private service access.

![GCP cloud architecture diagram](docs/architecture/diagrams/gcp-architecture.png)

[SVG](docs/architecture/diagrams/gcp-architecture.svg) · [PlantUML](docs/architecture/diagrams/gcp-architecture.puml)

### Class diagram

The four persisted domain classes (`User`, `Listing`, `Booking`, `Review`) and three enums (`Role`, `ListingStatus`, `BookingStatus`) from `backend/app/models.py`, with attributes, nullable fields, foreign-key associations and multiplicities. User roles are enum values, not subclasses.

![Class diagram](docs/architecture/diagrams/class-diagram.png)

[SVG](docs/architecture/diagrams/class-diagram.svg) · [PlantUML](docs/architecture/diagrams/class-diagram.puml)

### Use case diagram

The main goals of each role within the system boundary. Customers search, search by address, view maps, book, cancel and review. Hosts manage their listings and view analytics. Admins approve, reject and remove listings and view analytics. Google Maps is an external supporting actor.

![Use case diagram](docs/architecture/diagrams/use-case-diagram.png)

[SVG](docs/architecture/diagrams/use-case-diagram.svg) · [PlantUML](docs/architecture/diagrams/use-case-diagram.puml)

The diagrams were rendered with PlantUML 1.2025.2. The GCP architecture diagram uses PlantUML's built-in Smetana layout; the others use Graphviz. To re-render them after an edit:

```bash
java -Djava.awt.headless=true -jar plantuml.jar -tsvg "docs/architecture/diagrams/*.puml"
java -Djava.awt.headless=true -jar plantuml.jar -tpng "docs/architecture/diagrams/*.puml"
```

## UI wireframes

Wireframes for each screen are in [`docs/wireframes`](docs/wireframes). They cover:

| Role | Screens |
| --- | --- |
| Public | Login, registration, rental search and results with address search, listing details with map, reviews and booking |
| Customer | My bookings, review a past stay |
| Host | My listings, add and edit listing form, host analytics dashboard |
| Admin | Listing moderation (approve, reject, remove), admin analytics dashboard |

## Design decisions

| Decision | Reason |
| --- | --- |
| Modular monolith instead of microservices | One deployable keeps development, testing and deployment simple for a four-person team. Module boundaries still give each member clear ownership. |
| REST/JSON API with one response envelope | Every response has the form `{ "data": ..., "error": ... }`, so the UI handles success and failure the same way on every screen. |
| Backend is the authority for business rules | Booking validity, availability, review eligibility and role checks run on the server. UI route guards only improve the experience. |
| Strict input validation | Pydantic schemas reject unknown fields and invalid values with `400 VALIDATION_ERROR` and per-field messages. |
| Money stored as integer cents (USD) | Avoids floating-point rounding errors. `$125.50` is stored and returned as `12550`. |
| Half-open date ranges `[checkIn, checkOut)` | A guest checking out on a date does not block a new guest checking in that day. |
| Overlap check inside the booking transaction | Search does not reserve inventory, so booking creation repeats every check to prevent double booking. |
| Soft delete for listings | Removing a listing sets status `REMOVED` and keeps the row, so past bookings, reviews and analytics stay intact. |
| Admin approval for new and edited listings | Customers see only reviewed content. Editing an approved listing sends it back for approval. |
| Ordered photo URLs with validated uploads | Hosts upload images through the API to a private GCS bucket in the cloud or a local directory in development. Stable API URLs and existing external URLs remain supported; the first saved photo is the cover. |
| SQLite locally, PostgreSQL in the cloud | Zero-setup local development. The same SQLAlchemy models run on Cloud SQL through `DATABASE_URL`. |
| Idempotent seed on startup | `SEED_DEMO_DATA=true` loads mock data on startup without overwriting existing rows, with stable demo identities and varied data on each fresh database. |
| Terraform for infrastructure | The GCP load balancer, autoscaled instance group and database are reproducible and can be destroyed after the demo. |

## Business rules

- Customers see only `APPROVED` listings in search.
- A stay is at least 1 night and at most 14 nights. Check-in must be before check-out.
- Guest count must be at least 1 and no more than the listing's `maxGuests`.
- A confirmed booking blocks overlapping dates on the same listing. Two ranges overlap when `existing.checkIn < new.checkOut` and `existing.checkOut > new.checkIn`.
- A cancelled booking no longer blocks its dates.
- Total cost is the number of nights multiplied by `pricePerNightCents`.
- Customers can cancel only their own bookings.
- Customers can review only their own non-cancelled bookings whose check-out date has passed, and only once per booking.
- Hosts can change only their own listings. New listings start as `PENDING_APPROVAL`, and editing an approved listing returns it to `PENDING_APPROVAL`.
- Removed and rejected listings cannot be booked.
- Admins approve, reject and remove listings and see analytics for all hosts.
- Analytics count `CONFIRMED` bookings only, for a period of 30, 60 or 90 days back from the current UTC date. Host analytics include only that host's listings.
- Public registration accepts only the `CUSTOMER` and `HOST` roles. Admin users are seeded.
- Login failures return the same message for an unknown email and a wrong password.

## API reference

All paths are relative to `/api/v1`. Interactive Swagger documentation is served at `/docs` on the backend.

### Conventions

- Request and response bodies are JSON except multipart photo uploads and successful image reads. IDs are UUID strings.
- Dates use `YYYY-MM-DD`. Timestamps are stored in UTC.
- Money is integer cents in USD.
- Unknown request fields are rejected with `400`.
- Protected requests send `Authorization: Bearer <token>`.

Success response:

```json
{ "data": {}, "error": null }
```

Error response:

```json
{
  "data": null,
  "error": {
    "code": "LISTING_NOT_FOUND",
    "message": "Listing was not found.",
    "fieldErrors": {}
  }
}
```

### Endpoints

| Method | Path | Access | Purpose |
| --- | --- | --- | --- |
| POST | `/auth/register` | Public | Register a customer or host |
| POST | `/auth/login` | Public | Log in and receive a token |
| GET | `/auth/me` | Signed in | Current user |
| GET | `/search/listings` | Public | Search available listings |
| GET | `/search/locations` | Public | City, state and ZIP options from approved listings |
| GET | `/listings/{id}` | Public if approved; owner or admin otherwise | Listing details |
| POST | `/listings` | Host | Create a listing |
| PATCH | `/listings/{id}` | Host owner | Update a listing |
| DELETE | `/listings/{id}` | Host owner | Remove a listing (soft delete) |
| GET | `/hosts/me/listings` | Host | My listings |
| GET | `/hosts/me/analytics?periodDays=30` | Host | Host analytics |
| GET | `/hosts/me/profile` | Host | Own contact profile |
| PUT | `/hosts/me/profile` | Host | Replace contact details and weekly schedule |
| POST | `/hosts/me/photos` | Host | Upload one photo using multipart field `photo` |
| GET | `/photos/{hostId}/{photoId}.jpg` | Public | Read an uploaded photo |
| POST | `/bookings` | Customer | Book a stay |
| GET | `/bookings` | Customer | My bookings |
| GET | `/bookings/{id}` | Customer owner or host owner | Booking details |
| GET | `/bookings/{id}/host-contact` | Customer owning a confirmed booking | Host contact details and hours |
| POST | `/bookings/{id}/cancel` | Customer owner | Cancel a booking |
| POST | `/bookings/{id}/review` | Customer owner | Review a past booking |
| GET | `/listings/{id}/reviews` | Public | Reviews for a listing |
| GET | `/admin/listings/pending` | Admin | Listings waiting for approval |
| GET | `/admin/listings` | Admin | All non-removed listings |
| DELETE | `/admin/listings/{id}` | Admin | Remove a listing, preserving bookings and reviews |
| POST | `/admin/listings/{id}/approve` | Admin | Approve a listing |
| POST | `/admin/listings/{id}/reject` | Admin | Reject a listing |
| GET | `/admin/analytics?periodDays=30` | Admin | Platform analytics |
| GET | `/health` | Public | Health check used by the load balancer |

Search takes the required query parameters `checkIn`, `checkOut` and `guests`, and the optional parameters `city`, `state`, `zipCode`, `latitude`, `longitude`, `radiusMiles` (1–100, default 25) and `arrivalTime` (`HH:MM`). When a city, state or ZIP filter is supplied, it must match an approved listing address. Google Places address search sends selected coordinates; both coordinates are required together and restrict results to listings within `radiusMiles`, sorted by distance. Each result includes `latitude`, `longitude` and `distanceMiles` (null without a search point). `arrivalTime` keeps listings whose `checkInTime` is at or before the arrival time.

Admin removal sets any listing to `REMOVED`, hides it from management and customer search, and blocks new bookings. Existing bookings and reviews are preserved. Repeated removal succeeds; an unknown listing returns `404`.

### Host contact profile

The profile contains `contactEmail`, `phone`, `timezone` and `weeklyAvailability`. Both contact fields are required on save. Phone numbers contain 7–15 digits and may include a leading `+`, spaces, parentheses and hyphens. Timezones must be valid IANA identifiers. All seven lowercase weekday keys (`monday` through `sunday`) are required; each value is `null` or a same-day window such as `{ "start": "09:00", "end": "17:00" }`, using 24-hour times with end after start. All days may be unavailable.

Hosts without a saved profile receive blank contact fields, `UTC` and seven unavailable days from their own GET endpoint. Booking contact responses include the saved profile and host `name`, or `data: null` if no profile exists. Only the customer owning a confirmed booking can retrieve it, including past stays. Cancelled bookings and other customers' bookings return `403`; unknown bookings return `404`. Public listing, search and authentication responses never expose these details. Contact hours do not restrict search or booking eligibility.

### Photo upload and delivery

Upload one file per request. Only actual JPEG, PNG and WebP images up to 10 MiB and 20 megapixels are accepted. The server converts uploads to JPEG, strips metadata and generates names to prevent path traversal and overwrites. Success is `201` with `data: { "url": "/api/v1/photos/{hostId}/{photoId}.jpg" }`. Validation errors use `PHOTO_INVALID` or `PHOTO_TOO_LARGE` (`400`), storage failures use `PHOTO_STORAGE_UNAVAILABLE` (`503`), and missing photos use `PHOTO_NOT_FOUND` (`404`). Upload errors use the JSON envelope; successful reads return `image/jpeg` with `X-Content-Type-Options: nosniff`.

Listing `photoUrls` accepts stable API photo paths and external URLs. Saving preserves the full array order without truncation or deduplication, and photo edits follow normal listing moderation. Removing a URL detaches the photo without deleting the stored object. Listing cards and details share the same carousel; booking previews use the first photo.

GCP uploads use a private Cloud Storage bucket shared by all app instances through the VM service account. Local development uses a filesystem directory, persisted in the backend data volume by Docker Compose. Credentials and bucket access remain server-side. See the [photo setup](backend/README.md#listing-photo-uploads) and [GCP infrastructure](infra/gcp/README.md).

### Example payloads

Register:

```json
{ "name": "Ada Customer", "email": "ada@example.com", "password": "minimum-password", "role": "CUSTOMER" }
```

Login response data:

```json
{ "token": "<jwt>", "user": { "id": "uuid", "name": "Ada Host", "email": "ada@example.com", "role": "HOST" } }
```

Create or update a listing:

```json
{
  "name": "Sunny Apartment",
  "description": "Two-bedroom apartment near downtown.",
  "address": "1 Main Street",
  "city": "Austin",
  "state": "TX",
  "zipCode": "78701",
  "latitude": 30.2672,
  "longitude": -97.7431,
  "pricePerNightCents": 12500,
  "maxGuests": 4,
  "photoUrls": ["https://example.com/photo.jpg"],
  "amenities": ["Wi-Fi", "Kitchen", "Free parking"],
  "checkInTime": "15:00",
  "checkOutTime": "11:00"
}
```

Search result item:

```json
{
  "id": "uuid", "name": "Sunny Apartment", "city": "Austin", "state": "TX", "zipCode": "78701",
  "photoUrls": ["https://example.com/photo.jpg"], "pricePerNightCents": 12500, "maxGuests": 4,
  "averageRating": 4.5, "reviewCount": 2
}
```

Create a booking, and the booking response:

```json
{ "listingId": "uuid", "checkIn": "2026-07-10", "checkOut": "2026-07-14", "guests": 2 }
```

```json
{
  "id": "uuid", "listingId": "uuid", "listingName": "Sunny Apartment",
  "listingPhotoUrl": "https://example.com/photo.jpg", "customerId": "uuid",
  "checkIn": "2026-07-10", "checkOut": "2026-07-14", "guests": 2,
  "totalCostCents": 50000, "status": "CONFIRMED"
}
```

Submit a review:

```json
{ "rating": 5, "comment": "Clean and comfortable." }
```

Analytics response data:

```json
{
  "periodDays": 30,
  "totalListings": 3,
  "totalBookings": 12,
  "bookingsByZipCode": [
    { "zipCode": "78701", "bookingCount": 8 },
    { "zipCode": "78702", "bookingCount": 4 }
  ]
}
```

### Status codes

| Status | Meaning |
| --- | --- |
| 200 | Successful read, update or action |
| 201 | Resource created |
| 400 | Invalid input |
| 401 | Missing or invalid authentication |
| 403 | Signed in but not allowed |
| 404 | Resource not found |
| 409 | Business conflict, such as overlapping dates |
| 500 | Unexpected server error |
| 503 | Photo storage unavailable |

### Error codes

```text
VALIDATION_ERROR              AUTH_INVALID_CREDENTIALS
AUTH_UNAUTHENTICATED          AUTH_FORBIDDEN
RESOURCE_NOT_FOUND            LISTING_NOT_APPROVED
LISTING_NOT_OWNER             LISTING_INVALID_STATUS
BOOKING_DATE_INVALID          BOOKING_TOO_LONG
BOOKING_GUEST_LIMIT_EXCEEDED  BOOKING_DATE_UNAVAILABLE
BOOKING_NOT_OWNER             BOOKING_ALREADY_CANCELLED
REVIEW_NOT_ELIGIBLE           REVIEW_ALREADY_EXISTS
PHOTO_INVALID                 PHOTO_TOO_LARGE
PHOTO_STORAGE_UNAVAILABLE     PHOTO_NOT_FOUND
```

Responses never include password hashes, secrets or stack traces.

## Data model

| Table | Columns |
| --- | --- |
| `users` | `id` (UUID PK), `name`, `email` (unique), `password_hash`, `role` (`CUSTOMER` \| `HOST` \| `ADMIN`), `created_at`, `updated_at` |
| `host_profiles` | `host_id` (PK, FK to `users.id`), `contact_email`, `phone`, `timezone`, `weekly_availability` (JSON) |
| `listings` | `id` (UUID PK), `host_id` → `users.id`, `name`, `description`, `address`, `city`, `state`, `zip_code`, `latitude` (nullable), `longitude` (nullable), `price_per_night_cents` (> 0), `max_guests` (> 0), `photo_urls` (JSON array), `amenities` (JSON array of fixed values such as `Wi-Fi`, `Kitchen`, `Pool`), `check_in_time`, `check_out_time` (`HH:MM`), `status` (`PENDING_APPROVAL` \| `APPROVED` \| `REJECTED` \| `REMOVED`), `created_at`, `updated_at` |
| `bookings` | `id` (UUID PK), `listing_id` → `listings.id`, `customer_id` → `users.id`, `check_in`, `check_out`, `guests` (> 0), `total_cost_cents`, `status` (`CONFIRMED` \| `CANCELLED`), `created_at`, `updated_at` |
| `reviews` | `id` (UUID PK), `booking_id` → `bookings.id` (unique), `listing_id` → `listings.id`, `customer_id` → `users.id`, `rating` (1 to 5), `comment` (nullable), `created_at`, `updated_at` |

The schema is created from the SQLAlchemy models when the backend starts. Startup creates the host profile table on existing databases without changing existing rows.

## Cloud deployment (GCP)

The Terraform in [`infra/gcp`](infra/gcp) deploys the application to Google Cloud Platform:

| Resource | Configuration |
| --- | --- |
| Network | Dedicated VPC and subnet. A firewall rule admits load balancer and health check traffic to the app VMs. |
| Load balancer | Global external HTTP load balancer with optional Google-managed HTTPS certificate. `/api/*` routes to the backend on port 8000. All other paths route to the frontend on port 5173. |
| Compute | Regional managed instance group of `e2-medium` VMs spread across zones `a`, `b` and `c` of `us-west1`. Each VM runs the backend and frontend Docker images. |
| Autoscaling | Regional autoscaler targeting 60% CPU utilization, 1 to 2 instances by default, 180-second cooldown. |
| Health checks | Backend `GET /health` on port 8000; frontend `GET /` on port 5173. |
| Database | Cloud SQL for PostgreSQL 15 (`db-f1-micro`) on a private IP through service networking. All instances share the database and JWT signing secret. |
| Photo storage | Private Cloud Storage bucket shared by the app VMs, accessed through their service account. Images are served through stable API photo paths. |
| Seed data | Demo data is loaded by the backend on first start. |

Deploy and tear down:

```bash
cd infra/gcp
cp terraform.tfvars.example terraform.tfvars   # set project_id (and optionally domain_name)
gcloud auth application-default login
terraform init
terraform plan
terraform apply      # prints the load balancer IP and URL
terraform destroy
```

`terraform.tfvars` and the Terraform state files contain the database password and are not committed. More detail is in [`infra/gcp/README.md`](infra/gcp/README.md).

## Running locally

### Docker Compose

```bash
docker compose up --build
```

- UI: http://localhost:5173
- API: http://localhost:8000/api/v1
- Swagger: http://localhost:8000/docs

The backend uses SQLite stored in the `backend-data` volume and seeds demo data on startup.

### Without Docker

Backend:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Frontend, in a second terminal:

```bash
cd frontend
npm install
npm run dev
```

### Configuration

| Variable | Default | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | `sqlite:///./vacation_rental.db` | Database connection; a PostgreSQL URL in the cloud |
| `AUTH_SECRET` | `change-me-in-development` | JWT signing secret; set a strong value outside development |
| `FRONTEND_ORIGIN` | `http://localhost:5173` | Allowed CORS origin |
| `GOOGLE_MAPS_API_KEY` | empty | Google Maps key |
| `SEED_DEMO_DATA` | `true` | Load mock data on startup |
| `PHOTO_BUCKET` | empty | Private GCS upload bucket; empty uses local storage |
| `PHOTO_UPLOAD_DIR` | `./uploads` | Local photo storage directory |
| `VITE_API_URL` | `http://localhost:8000/api/v1` | API base URL used by the frontend |
| `VITE_GOOGLE_MAPS_API_KEY` | empty | Browser key for Google address and ZIP suggestions and the results map (Maps JavaScript API and Places API (New)) |
| `VITE_GOOGLE_MAPS_MAP_ID` | `DEMO_MAP_ID` | Map ID for the results map's price pins |

To reset local data to a clean seed, stop the backend, delete `backend/vacation_rental.db` and start it again.

## Demo accounts and test flows

The seed is idempotent: existing rows are not overwritten, and missing fixtures are added. It includes listings across 10 states, with extra Bay Area coverage (four San Jose listings plus San Francisco, Oakland, Palo Alto and Berkeley). Newly seeded listings have three ordered public demo photo URLs for carousel testing; existing saved photo arrays are preserved, including single-photo listings and lists with removed photos. Seed photos need no GCS credentials or bucket uploads. Approved demo properties have 3–8 past guest stays with varied ratings and comments, including occasional ratings without text. The `reviewer@example.com` account contributes one review per approved property. Pending properties have no bookings or reviews. Extra properties vary in nightly price, capacity, host, and photo order; demo logins and the named core scenarios remain fixed. Confirmed dates do not overlap, cancelled stays release dates, and guest limits, stay lengths, and review eligibility are validated. Dates are anchored to the first seed, and each guest/property pair identifies one fixture, so rerunning on a later day preserves existing dates, cancellations, reviews, and host edits. Later runs do not refresh expired demo stays or repair old overlapping records. The passwords below are for development only.

| Role | Email | Password | Used for |
| --- | --- | --- | --- |
| Customer | `customer@example.com` | `Customer123!` | Search, and a fully booked listing |
| Customer | `customer.cancel@example.com` | `Customer123!` | Booking and cancelling |
| Customer | `customer.review@example.com` | `Customer123!` | Reviewing a past booking |
| Customer | `customer.reviewed@example.com` | `Customer123!` | Duplicate-review rejection |
| Customer | `customer.cancelled@example.com` | `Customer123!` | Cancelled bookings not blocking dates |
| Customer | `reviewer@example.com` | `Reviewer123!` | Review data on every listing |
| Host | `host@example.com` | `Host123!` | Approved listings |
| Host | `host.pending@example.com` | `Host123!` | Creating and editing a pending listing |
| Host | `host.analytics@example.com` | `Host123!` | Host analytics |
| Admin | `admin@example.com` | `Admin123!` | Moderation and platform analytics |

### Photo uploads, ordering, and carousels

1. Log in as `host@example.com`, open **My listings**, and add or edit a listing.
2. Under **Listing photos**, select several JPEG, PNG, or WebP files. Wait for upload completion; every successful upload appears in the preview list.
3. Use **Move earlier** / **Move later** to change the order. Remove any unwanted photo, then save. Reload the edit form to confirm the saved order.
4. Approve the pending listing as admin, then search for an available stay. Use the card carousel arrows to visit every saved photo in order without leaving the search page.
5. Open the listing and check that its carousel and all thumbnails use the same order. The first photo is the cover and booking preview.
6. Test an invalid image or oversized file: the error is visible, and previously uploaded photos remain in the form.

### Host contact and weekly hours

1. Log in as `host@example.com` and open **Contact & hours**. The seeded profile has `host@example.com`, `+1 512 555 0100`, timezone `America/Chicago`, Monday–Friday 09:00–17:00, and unavailable weekends.
2. Change contact details or hours and save. Reload to verify persistence. Restarting the backend will not overwrite an existing profile.
3. Log in as `customer.cancel@example.com`, open **My bookings**, and choose **Contact host** on the confirmed **Sunny Austin Apartment** booking.
4. Confirm the saved contact details and weekly hours are shown. Cancel that booking: the contact action disappears and the API denies contact access through the cancelled booking.
5. Public listing pages do not expose contact details. Newly registered hosts start without a saved profile; their guests see a message until a profile is saved.

All three demo hosts receive contact profiles, including when seeding an existing database with missing profiles. Existing profiles are preserved, including edits to contact details and hours.

| Host | Contact email | Phone | Timezone | Contact hours | Unavailable |
|---|---|---|---|---|---|
| Approved Host | `host@example.com` | `+1 512 555 0100` | `America/Chicago` | Mon–Fri 09:00–17:00 | Sat, Sun |
| Pending Host | `host.pending@example.com` | `+1 512 555 0101` | `America/Chicago` | Tue–Sat 10:00–18:00 | Mon, Sun |
| Analytics Host | `host.analytics@example.com` | `+1 212 555 0102` | `America/New_York` | Mon–Sat 08:00–16:00 | Sun |

### Customer flows

| Flow | Account | Steps and expected result |
| --- | --- | --- |
| Unavailable dates | `customer@example.com` | Search Austin for 2 guests, 10 to 13 days from today. **Booked Downtown Loft** is not listed because it has a confirmed booking for those dates. |
| Book and cancel | `customer.cancel@example.com` | Search for dates 7 to 10 days from today and book **Sunny Austin Apartment**. In **My bookings**, cancel it. The status becomes `CANCELLED`. |
| Review a past stay | `customer.review@example.com` | In **My bookings**, choose **Review stay** on the past booking at Sunny Austin Apartment and submit a rating and comment. The review appears on the listing. |
| Duplicate review | `customer.reviewed@example.com` | Try to review the past booking at Analytics Family Home again. The API rejects it with `REVIEW_ALREADY_EXISTS`. |
| Review coverage | `reviewer@example.com` | **My bookings** lists the seeded past stays. Any approved listing shows its review summary and seeded comment. |

### Host flows

| Flow | Account | Steps and expected result |
| --- | --- | --- |
| Create and edit a listing | `host.pending@example.com` | In **My listings**, choose **Add listing** and create one. It has status `PENDING_APPROVAL`, and stays pending after an edit. |
| Host analytics | `host.analytics@example.com` | Open **Analytics** and switch between 30, 60 and 90 days. Only this host's listings are counted. |

### Admin flows

| Flow | Account | Steps and expected result |
| --- | --- | --- |
| Approve a listing | `admin@example.com` | In **Moderation**, approve **Pending Hill Country Cabin**. It then appears in customer search. |
| Reject or remove a listing | `admin@example.com` | Reject or remove a listing created by `host.pending@example.com`. It does not appear in customer search. |
| Admin analytics | `admin@example.com` | Open **Analytics** and switch between 30, 60 and 90 days. Listings from multiple hosts are counted. |

### End-to-end demo path

```text
host creates listing -> admin approves it -> customer searches and books it
  -> customer cancels, or the stay passes -> customer reviews the past stay
  -> host and admin view analytics
```

## Testing

Backend API tests run against a temporary SQLite database loaded with the seed data, so they do not depend on local data. Run them from the repository root with the backend virtual environment active:

```bash
python -m pytest backend/tests -q
```

The tests in `backend/tests/test_api.py` cover:

- The complete customer, host and admin flow: registration, login, listing creation, approval, search, booking, cancellation and review.
- Request validation and business error codes: invalid dates, stays over 14 nights, guest limits, overlapping bookings, role checks and duplicate reviews.
- Analytics periods of 30, 60 and 90 days, with cancelled bookings excluded.

Frontend production build:

```bash
cd frontend
npm run build
```

## Scope

The application covers search, booking, reviews, listing management, photo uploads, host contact profiles, moderation and analytics. Payments, messaging, notifications, social login, password reset, favorites, dynamic pricing, video uploads, host approval of bookings, and microservices are outside its scope.
