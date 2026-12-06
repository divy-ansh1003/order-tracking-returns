# Changelog

All notable changes to this project. Versions follow [semantic versioning](https://semver.org): a new feature raises the middle number (1.1.0), a fix raises the last (1.0.1).

## [Unreleased]

Nothing yet.

## [1.0.0] — MVP demo build

### Added
- Customer app: phone OTP sign-in, orders, per-parcel tracking with a failed-delivery banner, a 3-step return with the exact refund before confirming, return status with cancel, messages, store credit, public tracking. Responsive for phone and laptop.
- Admin panel: orders with filter and search by order number or phone, test orders, packing into parcels, courier simulator, returns with accept or reject, failed refunds with retry, message log.
- Backend: signed courier webhook with duplicate and late-event handling, order status rolled up from parcels, return pickups as shipments, rule-based refunds to the original payment or store credit, a fake gateway with safe retries, a transactional outbox and worker.
- 95 automated tests; CI with Ruff, pytest, frontend lint and build, and GitGuardian.

### Fixed (Week 4 checks)
- Customer order list made one database query per order; now one query for all items (238 ms to 23 ms median with 498 orders).
- Admin search now finds orders by phone number, as the PRD specifies.
- `/api/v1/health` returns 503 when the database is down, so a load balancer stops sending traffic.
- Two low-contrast labels in the admin panel (WCAG 2 AA).

### Not in this version
- Exchanges, customer order cancellation, refunds for parcels returned to origin, hosted deployment.
