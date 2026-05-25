# Engineering Tradeoffs

This document outlines the architectural compromises and tradeoffs made during the development of the Breathe ESG prototype, comparing current implementations with production-grade alternatives.

---

## 1. Database Engine: SQLite vs. PostgreSQL
*   **Current Choice**: SQLite.
*   **Rationale**: SQLite is a zero-configuration, single-file database. It allows the prototype to run instantly without requiring a Docker container or a PostgreSQL installation.
*   **Tradeoff**: SQLite lack support for native JSON querying (e.g., PostgreSQL `jsonb` indexing) and concurrent write locking. In a production environment with multiple analysts and automated ingestion jobs executing simultaneously, PostgreSQL is mandatory to handle transaction volume and maintain robust data consistency.

---

## 2. Flight Distance: Geodesic Ellipsoid vs. Actual Flight Paths
*   **Current Choice**: Geodesic distance (great-circle line using `geopy.distance.geodesic`).
*   **Rationale**: Provides a consistent, repeatable scientific approximation of the shortest distance between two coordinates, which is the baseline calculation method recommended by the GHG Protocol.
*   **Tradeoff**: In practice, planes take off, loop, fly circuitous routes due to air traffic control, and stack in holding patterns. Real-world flight distances are typically 5% to 10% longer than geodesic paths. A production-grade system would integrate with live flight trackers or add a standard regulatory uplift factor (e.g., DEFRA recommends a 8% distance uplift for air travel to account for indirect routing).

---

## 3. Calculation Lifecycle: Synchronous API vs. Celery Task Queue
*   **Current Choice**: Synchronous execution within the API request-response cycle.
*   **Rationale**: Makes debugging, testing, and UI validation immediate and simple. When the analyst clicks "Recalculate", the calculation completes and returns in a single HTTP loop.
*   **Tradeoff**: If a user uploads a CSV containing 500,000 SAP fuel transactions, a synchronous Django view will timeout. In production, file uploads and calculations would be handled asynchronously: the upload view saves the file, creates a `PENDING` IngestionJob, and dispatches a Celery task. The UI would poll the job status and render a progress bar.

---

## 4. Frontend State: Local React State vs. React Query / Zustand
*   **Current Choice**: Local component state (`useState`, `useEffect`) and standard `fetch` calls.
*   **Rationale**: Minimizes dependencies and configuration overhead, keeping the React bundle light and easy to inspect.
*   **Tradeoff**: Lacks caching, automatic retry-on-failure, and cross-tab state sharing. In a larger production app, we would implement `TanStack Query` (React Query) for API caching and data synchronization, and `Zustand` or `Redux` to manage global user preferences and workspaces.
