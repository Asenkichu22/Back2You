# Back2You — Campus Lost and Found

A beginner-friendly Flask and SQLite mini-project. The project keeps its original cream and purple visual direction and uses the linked list, stack, queue, BST, campus graph/BFS, searching/sorting, and greedy matching in the working application.

## Run locally

1. Install Python 3.10+ and create a virtual environment.
2. Run `python -m pip install -r requirements.txt`.
3. Set a private secret key before running: PowerShell `$env:BACK2YOU_SECRET_KEY = "a-long-random-value"` (or `export BACK2YOU_SECRET_KEY=...` on macOS/Linux).
4. Create the first administrator with `python create_admin.py`.
5. Start the app with `python app.py`, then open http://127.0.0.1:5000.
6. Students create accounts through **Sign up**. Signup always creates a regular student account.

The bundled SQLite file contains no pre-existing accounts or reports. If working with an older database, initialization adds the claims, images, history, indexes, and optional report metadata without deleting old rows. You can point the app at another database with `BACK2YOU_DATABASE`.

## Main workflow

- Anyone can search and browse approved, unresolved reports.
- Signed-in students submit lost/found reports with an optional JPG/JPEG/PNG/WebP photo up to 5 MB. Files are signature-checked and saved under `static/uploads` with generated names.
- New reports wait for admin approval. Students see each report's moderation state in **My dashboard**.
- Students can claim an approved found item and track or withdraw a pending claim.
- Admins review reports and claims. Approving an ownership claim records the return by resolving the found report; admins can also resolve a report directly. Status history records moderation and resolution changes.
- Matching uses a greedy top-candidate selection. Scores are weighted similarity points, not probabilities: item name (35), category (15), exact/nearby BFS location (20/10), same date (20), and shared description term overlap (up to 10).

## Data structure integration

- `LinkedList`: approved reports loaded from SQLite for traversal and matching.
- `Stack`: latest approved report actions; pending user report undo is safely restricted to that user's latest pending report.
- `Queue`: pending moderation work, rebuilt from the database after changes.
- `BST`: approved reports indexed by date, including range browsing and traversals.
- `Graph` with BFS: campus location proximity in matching.
- Linear and binary search plus merge and insertion sort: report browse/search workflow.
- Greedy selection and stack-based score arithmetic: ordered possible-match results.

## Security and configuration

Set `BACK2YOU_SECRET_KEY` to a persistent random secret so sessions survive app restarts. If omitted, a random process-local key is generated for development. For HTTPS deployments set `BACK2YOU_HTTPS=true` so session cookies are Secure. The app uses hashed passwords, HTTP-only/SameSite cookies, CSRF tokens on every POST form, role-protected admin actions, ownership-filtered claims, parameterized SQL, field limits, and SQLite foreign keys. Use a production WSGI server and disable debug mode on a hosted system.

Admin account recovery/promotion is intentionally an operator action, never a public signup feature. To promote a specific existing account directly in SQLite:

```sql
UPDATE users SET role='admin' WHERE email='campus-admin@example.edu';
```

## Tests

Run the included algorithm checks with `python test_search_sort.py` and `python test_greedy.py`, and `python test_app.py` plus `python test_migration.py`. `python test_app.py` runs route-level workflow checks using an isolated temporary database.


