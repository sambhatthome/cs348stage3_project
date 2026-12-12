# CS348 Project – Ski Resort Explorer (Django + SQLite)

A web app that stores facts about ski resorts (location, mountain range, nearest major metro area, snowfall by season, monthly temperatures) and lets me plan ski days at them and report on those days.

## Run it

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate          # creates all tables (db.sqlite3)
python manage.py seed --reset     # loads the data: 8 resorts, 36 planned ski days (2027–28)
python manage.py runserver
```
Open http://127.0.0.1:8000/. The pages are **Resorts** (resort facts, snowfall, climate), **Ski Days** (Requirement 1), **Report** (Requirement 2), and `/hello/` (Stage 1).
Run the tests with `python manage.py test skilog`.

## Database design (Stage 2, deliverable 1)

| Table | Columns | Keys |
|---|---|---|
| `skilog_mountainrange` | id, name | PK id; name UNIQUE |
| `skilog_metroarea` | id, name, state | PK id; UNIQUE(name, state) |
| `skilog_skipass` | id, name | PK id; name UNIQUE |
| `skilog_resort` | id, name, city, state, mountain_range_id, nearest_metro_id, miles_to_nearest_metro, base_elev_ft, summit_elev_ft, skiable_acres, num_lifts | PK id; name UNIQUE; FK mountain_range_id → mountainrange.id; FK nearest_metro_id → metroarea.id |
| `skilog_resort_passes` | id, resort_id, skipass_id | PK id; FK resort_id → resort.id; FK skipass_id → skipass.id; UNIQUE(resort_id, skipass_id) |
| `skilog_seasonsnowfall` | id, resort_id, season, total_snowfall_in | PK id; FK resort_id → resort.id (ON DELETE CASCADE); UNIQUE(resort_id, season) |
| `skilog_monthlyclimate` | id, resort_id, month (1–12), avg_high_f, avg_low_f | PK id; FK resort_id → resort.id (ON DELETE CASCADE); UNIQUE(resort_id, month) |
| `skilog_snowcondition` | id, name | PK id; name UNIQUE |
| `skilog_friend` | id, name | PK id; name UNIQUE |
| **`skilog_skiday`** (main table) | id, date, resort_id, condition_id, runs, vertical_skied_ft, rating (1–5), notes | PK id; FK resort_id → resort.id; FK condition_id → snowcondition.id |
| `skilog_skiday_companions` | id, skiday_id, friend_id | PK id; FK skiday_id → skiday.id (ON DELETE CASCADE); FK friend_id → friend.id; UNIQUE(skiday_id, friend_id) |

Design reasoning:
- **Facts that repeat get their own table.** One resort has many seasons of snowfall and 12 months of climate data, so those are separate one-to-many tables with a foreign key back to the resort. The UNIQUE constraints stop a resort from having two rows for the same season or month.
- **Shared values are lookup tables.** Several resorts share a mountain range (Alta, Snowbird and Park City are all in the Wasatch Range) or a nearest major metro (Salt Lake City). Storing each name once avoids typos, and these tables feed the report's drop-downs.
- Vertical drop is calculated as summit minus base rather than stored, so it can't get out of sync.
- A resort is on many passes, and a pass covers many resorts (many-to-many). A ski day can include many friends (many-to-many).

Data sources:
- Season snowfall (2021–22 to 2024–25) and resort facts (elevations, acres, lifts) are from OnTheSnow (checked November 2026).
- Monthly temperatures are long-term averages for a nearby town or weather station; Breckenridge's are approximate because no complete source was found.
- Miles to the nearest metro are approximate driving distances.
- Ski days are hypothetical plans for the 2027–28 season.

Indexes for Stage 3 are already defined: `skiday(date)` and `skiday(resort_id, date)`, plus the automatic indexes on foreign keys and UNIQUE columns.
To print the actual SQL schema, run `python manage.py sqlmigrate skilog 0001`.

## Where things are in the code

| Requirement | Code |
|---|---|
| 1: Insert, update and delete ski days, including the companions linking table | `skilog/views.py` (`skiday_create`, `skiday_update`, `skiday_delete`) and `skilog/forms.py` (`SkiDayForm`) |
| 2: Filtered report and statistics | `skilog/views.py` (`report`) and `skilog/forms.py` (`ReportFilterForm`) |
| Point c: UI built from database data | `ReportFilterForm`: each drop-down is a `ModelChoiceField` with a database queryset (resorts, mountain ranges, metro areas, passes, snow conditions, friends). `SkiDayForm`: the resort and condition drop-downs and the friend check-boxes. |
| Resort facts pages | `skilog/views.py` (`resort_list`, `resort_detail`) |
| Data loading | `skilog/management/commands/seed.py` |

## Demo script (5–15 min)

1. Show the tables in `models.py` and the output of `sqlmigrate`. Explain why snowfall and climate are separate tables, and open a resort on the **Resorts** page to show that data.
2. **Requirement 1:** Add a ski day (pick a resort, a condition and two friends), then edit it (change the runs and remove a friend), then delete it. Then walk through the three view functions and `SkiDayForm`.
3. **Requirement 2:** Open the Report page and filter by, for example, Nearest metro = Salt Lake City. Point out the statistics. Edit a day that matches the filter, then run the report again to show it before and after the change. Open "Show generated SQL".
4. **Point c:** Show `ReportFilterForm`, where each drop-down is a queryset. Add a mountain range in `/admin/` and show that it appears in the drop-down without any code change.

## AI Usage

**Tools used:** Claude (Anthropic).

**What the AI helped with:**
- Generated the initial Django code: models, forms, views, templates, seed data, and tests.
- Explained Django concepts (ModelForms, querysets, migrations) and helped debug errors,
  including a Django 4.2 / Python 3.14 incompatibility.
- Looked up resort facts and snowfall (OnTheSnow) and climate averages for the seed data.

**My contributions and how I verified the output:**
- Chose the project idea and redesigned the database: added resort facts
  (city, mountain range, nearest major metro, elevations, acres), the SeasonSnowfall and
  MonthlyClimate tables, removed the cost column, and moved ski days to 2027–28.
- Applied some of the code changes myself (forms, admin, URLs, parts of views and templates);
  other files were provided by Claude as full replacements, which I reviewed, installed, and tested.
- Verified with the test suite (`python manage.py test skilog`), by clicking through every
  page, and by checking the generated SQL. Upgraded to Django 5.2 after the tests failed
  on Python 3.14.
- Asked for the data to be checked against real sources; Breckenridge temperatures remain approximate.