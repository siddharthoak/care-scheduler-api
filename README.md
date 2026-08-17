# care-scheduler-api

Booking/cancellation business logic for the care-scheduler platform. Calls
into care-scheduler-notify via a small `Notifier` interface (not a direct
HTTP client), so this repo's tests don't depend on that service running.

One of four repos in a multi-repo Driftbridge demo:

- [care-scheduler-db](https://github.com/siddharthoak/care-scheduler-db) -- data models + repository
- **care-scheduler-api** (this repo) -- booking/cancellation logic
- [care-scheduler-ui](https://github.com/siddharthoak/care-scheduler-ui) -- patient-facing forms
- [care-scheduler-notify](https://github.com/siddharthoak/care-scheduler-notify) -- appointment notifications

Run tests: `pytest`
