# prep-stock-api

Helps restaurant kitchens avoid running out of ingredients by suggesting daily prep quantities from recent usage and current stock.

## Why this project
A busy restaurant kitchen can serve over 500 customers a day while tracking around 35 stock lines. How much of each item to prep is usually decided by senior staff based on experience. If they underestimate, there may be no time to reorder, and a dish has to come off the menu. prep-stock-api records daily usage and suggests how much to prep, based on recent usage, current stock and a safety level for each item.

## Features
- [x] Add, view, update and delete stock items
- [x] Set a unit and a safety stock level for each item
- [x] Record daily usage (stock is deducted automatically)
- [x] View usage history for an item over a date range
- [x] Suggest tomorrow's prep from recent usage
- [x] Take current stock and safety stock into account in the suggestion

## Tech stack
Python, FastAPI, SQLAlchemy 2.0, PostgreSQL, Alembic

## Getting Started

### Prerequisites
- Python 3.12
- PostgreSQL 17
- Git

### 1. Clone the repository
```bash
git clone https://github.com/<your-username>/prep-stock-api.git
cd prep-stock-api
```

### 2. Create and activate a virtual environment
```bash
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # macOS / Linux
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Create the database
Open `psql` (or pgAdmin) and run:
```sql
CREATE DATABASE <database_name>;
```

### 5. Configure environment variables
Copy the example file, then open `.env` and fill in your PostgreSQL username, password and the database name you created in step 4:
```bash
copy .env.example .env       # Windows
cp .env.example .env         # macOS / Linux
```

### 6. Create the tables
Apply the database migrations with Alembic. This creates the `items` and `usage` tables:
```bash
alembic upgrade head
```

### 7. Run the server
```bash
uvicorn main:app --reload
```

Open http://localhost:8000/docs to try the API.

## API endpoints
| Method | Path | Description | Success | Errors |
|---|---|---|---|---|
| GET | /health | Check that the service is running | 200 | — |
| GET | /items | List all items, sorted by ID | 200 | — |
| POST | /items | Create a new item (`unit` defaults to `bag`, `safety_stock` to 0) | 201 | 409 Name already exists, 422 Invalid input |
| GET | /items/{id} | Get a single item by ID | 200 | 404 Item not found, 422 Invalid ID |
| PUT | /items/{id} | Replace an item's name, quantity, unit and safety stock. All four fields are required (ID stays the same) | 200 | 404 Item not found, 409 Name already exists, 422 Invalid input |
| DELETE | /items/{id} | Delete an item (only if it has no usage records) | 204 | 404 Item not found, 409 Item has usage records, 422 Invalid ID |
| POST | /usage | Record today's usage for an item and deduct it from stock (the date is set by the server; the response includes `stock_after`) | 201 | 404 Item not found, 422 Invalid input |
| GET | /usage | List an item's usage over a date range, with item name and unit | 200 | 404 Item not found, 422 `start` is after `end` or invalid input |
| GET | /suggestions | Suggest tomorrow's prep for every item, based on recent usage, current stock and safety stock | 200 | — |

Any endpoint that uses the database returns **503** `DATABASE_UNAVAILABLE` if the database cannot be reached.

### Input limits
| Field | Allowed values |
|---|---|
| `name` | 1–50 characters after trimming spaces. Must be unique, ignoring upper and lower case |
| `unit` | 1–20 characters after trimming spaces |
| `quantity` (item stock) | 0–100 |
| `safety_stock` | 0–100 |
| `quantity` (usage) | 1–30 |

Extra fields in a request body are rejected (422).

### GET /usage query parameters
| Parameter | Required | Default | Example |
|---|---|---|---|
| `item_id` | Yes | — | `1` |
| `start` | No | 6 days before `end` | `2026-11-01` |
| `end` | No | Today | `2026-11-07` |

With no dates, it returns the last 7 days including today. Results are sorted by date. An item with no usage in the range returns an empty list.

### How GET /suggestions works
1. **Target day** is tomorrow (London time).
2. **Day type**: Saturday is calculated on its own; every other day (including Sunday) is one group.
3. **Reference days**: starting from yesterday (today is not counted, because today's usage may not be fully recorded yet), go back and take the 4 most recent days of the same type that have usage records for that item. Each item is looked up separately.
4. **Average** (`avg_usage`): total usage on those days ÷ number of days found.
5. **Forecast** (`forecast`): the average rounded **up** to a whole bag.
6. **Suggested prep** (`suggested`): `forecast + safety_stock − current_stock`, never below 0.

The search goes back at most 8 weeks. If fewer than 4 days are found, the average uses the days that were found. If none are found, `avg_usage`, `forecast` and `suggested` are all `null`.

Example response:
```json
{
  "target_date": "2026-12-20",
  "day_type": "other",
  "items": [
    {
      "item_id": 1,
      "name": "Pork",
      "unit": "bag",
      "avg_usage": 7.75,
      "days_used": 4,
      "based_on_dates": ["2026-12-18", "2026-12-17", "2026-12-16", "2026-12-15"],
      "forecast": 8,
      "safety_stock": 5,
      "current_stock": 6,
      "suggested": 7
    }
  ]
}
```
Here 7.75 rounds up to 8, and 8 + 5 − 6 = 7 bags. `days_used` and `based_on_dates` show how reliable each number is and make it easy to check by hand.

## Error responses
Every error has the same shape:
```json
{
  "error": {
    "code": "ITEM_NAME_EXISTS",
    "message": "An item named 'Pork' already exists",
    "details": {"existing_item_id": 1, "existing_name": "Pork", "current_quantity": 6}
  }
}
```

| Code | Status | When |
|---|---|---|
| `VALIDATION_ERROR` | 422 | Input fails validation. `details` lists each field, its message and type |
| `INVALID_DATE_RANGE` | 422 | `GET /usage` with `start` after `end` |
| `ITEM_NOT_FOUND` | 404 | The item ID does not exist |
| `ITEM_NAME_EXISTS` | 409 | Another item already has this name (ignoring case). `details` shows the existing item |
| `ITEM_HAS_USAGE` | 409 | Deleting an item that has usage records |
| `NOT_FOUND` / `METHOD_NOT_ALLOWED` | 404 / 405 | Unknown URL or wrong HTTP method |
| `DATABASE_UNAVAILABLE` | 503 | The database cannot be reached |
| `INTERNAL_ERROR` | 500 | An unexpected error (logged with a full traceback) |

## Data model

### items
| Column | Type | Notes |
|---|---|---|
| `id` | integer | Primary key |
| `name` | text | Item name. Unique, ignoring case (index on `lower(name)`) |
| `quantity` | integer | Current stock |
| `unit` | text | Defaults to `bag` |
| `safety_stock` | integer | Minimum level to keep in stock; defaults to 0 |

### usage
| Column | Type | Notes |
|---|---|---|
| `id` | integer | Primary key |
| `item_id` | integer | Foreign key to `items.id` |
| `used_on` | date | Set by the server to today (London time) |
| `quantity` | integer | Bags used; must be greater than 0 |
| `shortfall` | integer | How many bags the usage was above the stock at the time; 0 when there was enough |

One item can have many usage records (one-to-many).

## Design decisions
- **Usage is counted in whole bags.** Ingredients arrive from the central kitchen already packed, and an opened bag counts as one bag used, so `quantity` is an integer.
- **Staff can only record usage for today.** `POST /usage` does not accept a date; the server sets it. The rule lives in the API, not the database, so a future manager feature can add past records without changing the table.
- **Quantity must be greater than 0.** Checked twice: by Pydantic (returns 422) and by a database `CHECK` constraint (protects data written outside the API).
- **Numbers have realistic upper limits.** Stock rarely goes above 50 bags and daily usage above 20, so the limits are set at 100 and 30. Without them, a number larger than PostgreSQL's `integer` (about 2.1 billion) passed validation and failed only when written to the database, as a 500 error. Now it is a clear 422.
- **Item names are unique, ignoring case.** "Pork" and "pork" are the same ingredient. The API checks first and returns a clear 409 with the existing item's details. A unique index on `lower(name)` in the database is the final guard, so two staff creating the same item at the same moment still cannot both succeed. Names keep the capitalisation they were typed with.
- **`PUT` requires every field.** When `unit` or `safety_stock` was optional, leaving one out quietly reset it to the default (`bag`, 0). Now a missing field is a 422, so nothing changes without the caller saying so. `POST` still uses the defaults, because a new item has no earlier value to lose.
- **The API checks the item exists before saving usage.** The foreign key would also block it, but that surfaces as a 500 error; checking first returns a clear 404.
- **Dates use London time.** The server may run in UTC once deployed. During British Summer Time, UTC is an hour behind, so usage recorded just after midnight would land on the previous day. All "today" dates come from one helper, `today_london()`.
- **Recording usage deducts stock in the same transaction.** The usage record and the stock change are committed together, so a failure never leaves one without the other. The item row is locked while it is updated (`with_for_update`) so two staff recording at the same time cannot overwrite each other.
- **If usage is more than the stock, stock goes to 0 and the full usage is still recorded.** The usage really happened; the stock count was simply off. The missing amount is stored in `shortfall` and logged as a warning, ready for a future manager feature to review.
- **Stock is a whole number of bags**, for the same reason usage is.
- **Suggestions treat Saturday separately.** Saturday is the busiest day; Sunday has shorter opening hours and usage close to weekdays, so it is grouped with them.
- **A day with no usage record is skipped, not counted as 0.** In practice an item that is in use is used every day, so a missing record means it was not logged, not that nothing was used. Counting it as 0 would make the suggestion too low.
- **Forecasts round up.** Prep is done in whole bags, and running out mid-service costs more than one extra bag.
- **Items are listed by ID.** Without `ORDER BY`, PostgreSQL returns rows in storage order, and every update (including the stock deduction when usage is recorded) moved an item to the end of the list.
- **Items with usage records cannot be deleted.** Prep suggestions are calculated from past usage, so deleting that history would make them wrong. `DELETE /items/{id}` checks for usage first and returns 409 Conflict instead of letting the foreign key raise a 500 error.
- **Database constraint errors (`IntegrityError`) are left as 500.** The API checks before writing (404 for a missing item, 409 for an item with usage or a duplicate name), so this error should only happen when two requests collide at the same moment, such as two staff creating the same item. Turning every `IntegrityError` into a 409 would also hide real bugs as "conflicts", and in a staff-only app this timing is very unlikely. If it does happen, it is logged as an error with a full traceback, so it can be investigated.
- **Database connections time out after 3 seconds** (`connect_timeout`). Without a timeout, requests hung indefinitely while the database was down (tested: still waiting after 80+ seconds), and the server could not even reload. Now they fail fast with 503 `DATABASE_UNAVAILABLE`. With `localhost`, both the IPv6 and IPv4 addresses are tried, so it takes about 6 seconds in local development.
- **Connections are checked before use** (`pool_pre_ping`). SQLAlchemy reuses open connections. In testing, after the database restarted, the first request picked up a dead connection and returned 503 even though the database was back. Pre-ping costs one tiny query per request and removed that error.
- **Unknown URLs and wrong methods are not logged by the app.** These are the 404 and 405 errors raised by routing. Uvicorn's access log already records the method, path and status, and the error code adds nothing beyond the status. Once deployed, bots scanning for paths like `/wp-admin` or `/.env` would fill the log with them. `ITEM_NOT_FOUND` is still logged, because its code tells it apart from a mistyped URL.
- **Every table is created by Alembic.** The first migration creates `items` exactly as it was first designed, and later migrations change it step by step, so `alembic upgrade head` builds the full schema on an empty database.

## Logging
Logs are written to the terminal and to `logs/app.log`. The file rotates at 5 MB and keeps 3 old files; the `logs/` folder is not committed.

| Level | Used for | Example |
|---|---|---|
| ERROR | Something needs fixing: a bug (500, logged with the full traceback) or the database being unreachable (503) | `Database unavailable on GET /items: connection timeout expired` |
| WARNING | The system still works, but the data looks wrong | `Stock shortfall: item 5 (Truffle) used 2, stock was 0, short by 2` |
| INFO | Expected client errors, logged with their error code | `GET /items/99999 -> 404 ITEM_NOT_FOUND` |

The app does not log the values clients send: validation errors log only the names of the fields that failed, and database errors hide their SQL parameters (`hide_parameters=True`). One exception remains: when a unique rule is broken (two staff creating the same item at the same moment), PostgreSQL's own error message names the clashing value, for example `Key (lower(name))=(pork) already exists`, and it appears in that traceback. It only happens in that rare case and only ever contains an ingredient name, so it is accepted.

## Known limitations
- **Low-usage items are over-suggested.** Some ingredients are used only 0.2–0.3 bags a day and are recorded only when a whole bag is opened. Each record is then 1 bag, so the average comes out close to 1 bag a day. Suggestions are only reliable for items that are used and recorded every day.
- **Typos create new items.** "Prok" is not recognised as "Pork"; only differences in capitalisation and surrounding spaces are caught.

## Out of scope (for now)
Features were frozen in week 13. These were left out on purpose:

| Not built | Why |
|---|---|
| **Manager permissions** (correcting or back-filling usage, reviewing stock shortfalls) | Needs login and role-based permissions. Regular staff can only record today's usage; `shortfall` is already stored for this feature |
| **Recording deliveries** | Stock can currently only be raised by editing the item (`PUT`). A proper delivery record needs its own table and its own rules |
| **Merging a duplicate item into the existing one** (add the new quantity after the user confirms the total) | Needs a front end to ask the user, and is really a delivery record. For now the API returns 409 with the existing item's details |
| **Suggesting the right item for a typo** ("Prok" → "Pork", e.g. with PostgreSQL's `pg_trgm`) | Needs a similarity threshold and a front end to show "Did you mean…?" |
| **Weekly estimates for low-usage items** | Needs a way to mark these items and to estimate from the days between opened bags |

## Project status
Features frozen — week 13 of 26. Next: automated tests with pytest.
