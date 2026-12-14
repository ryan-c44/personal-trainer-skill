# Coach data format

The athlete's profile, lift log and nutrition data are **JSON files** in `coach-data/`,
each checked by a JSON Schema in [`../schemas/`](../schemas/). Any agent or app that
reads or writes them must follow this format, so the same data works in every tool.

| File | Schema | Blank template | Filled example |
|------|--------|----------------|----------------|
| `coach-data/athlete-profile.json` | [athlete-profile.schema.json](../schemas/athlete-profile.schema.json) | [assets/athlete-profile.json](../assets/athlete-profile.json) | [examples/athlete-profile.json](../examples/athlete-profile.json) |
| `coach-data/lift-log.json` | [lift-log.schema.json](../schemas/lift-log.schema.json) | [assets/lift-log.json](../assets/lift-log.json) | [examples/lift-log.json](../examples/lift-log.json) |
| `coach-data/nutrition.json` | [nutrition.schema.json](../schemas/nutrition.schema.json) | [assets/nutrition.json](../assets/nutrition.json) | [examples/nutrition.json](../examples/nutrition.json) |

`exercise-library.md` and `programme.md` stay Markdown for now.

## Rules for every file

- **Every key is always present.** Use `null` for something not yet known and `[]`
  for an empty list. Never add keys the schema doesn't define, and never drop one.
- **Units are in the key name:** `weight_kg`, `height_cm`, `kcal`, `protein_g`. Always
  store metric, even if the athlete talks in lb; convert when you speak to them.
- **Dates are ISO 8601** (`YYYY-MM-DD`). Show them to the athlete in whatever form
  suits them (e.g. `05/01/2026`).
- **Enums are lower-case snake_case** (`fat_loss`, `upper_compound`). Use the exact
  values in the schema; if nothing fits, use `null` (or `other` where offered) and put
  the detail in the nearby notes field.
- **Lists that grow over time are kept oldest first** and are append-only:
  `sessions`, `check_ins`, `meal_plans`, `previous_targets`.
- Leave `schema_version` as `"1.0"` and keep the `$schema` line.
- Write the whole file back as pretty-printed JSON (2-space indent). Read it
  fresh first, so you never overwrite data you haven't seen.

The athlete never needs to see the JSON. Present the data as tables, as before.

## Athlete profile

Mirrors the onboarding interview: `identity`, `goals`, `training`, `diet`, `lifestyle`,
`current_diet`, `health`, `mindset`. Update `updated_on` whenever you change it.

- `identity.sex` (`male` / `female`) picks the Mifflin-St Jeor equation.
- `identity.weight_kg` is the latest bodyweight. When a new check-in comes in, add it to
  `nutrition.json` → `check_ins` and update this field too.
- `training.injuries` is a list of `{ "area", "description" }`; `[]` means none.
- `diet.allergies` and `diet.dislikes` are hard exclusions for meal plans.
- Any entry in `health.conditions` means: adapt where general evidence allows, and
  recommend a GP or registered dietitian.

## Lift log

**`working_weights`** — one entry per exercise, the weight actually lifted (never a
1RM):

```json
{ "exercise": "Squat", "category": "lower_compound", "weight_kg": 110, "updated_on": "2026-01-12", "calibration": false }
```

- `exercise` uses the exact name from `exercise-library.md`, and is unique.
- `category` sets the progression step: `upper_compound` +2.5 kg,
  `lower_compound` +5 kg, `accessory` reps before weight.
- `weight_kg: null` means bodyweight only, or not yet established.
- `calibration: true` marks an estimated starting weight. Set it to `false` once a
  logged session confirms it.

**`sessions`** — append one object per session, in date order. Never edit or delete
a past session.

```json
{
  "date": "2026-01-05",
  "name": "Lower A",
  "week": 1,
  "block": 1,
  "deload": false,
  "bodyweight_kg": 88.2,
  "exercises": [
    { "exercise": "Squat", "sets": 4, "reps": 6, "weight_kg": 105, "rpe": 7.5, "notes": null },
    { "exercise": "Romanian Deadlift", "sets": 3, "reps": [10, 10, 8], "weight_kg": 100, "rpe": 8, "notes": "Grip went on the last set" }
  ],
  "notes": "Slept 6 h, energy fine."
}
```

- `reps` is one number when every set matched, or one number per set (the list's
  length must equal `sets`). Per-set reps are what tell you whether the top of the rep
  range was hit.
- `rpe` is the RPE of the hardest set, in steps of 0.5; `null` if not given.
- `week` / `block` come from `programme.md`; `null` if no programme is running.
- `bodyweight_kg` is optional.

## Nutrition

- **`targets`** — the targets in force now, or `null` until first calculated. Holds
  `bmr_kcal`, `activity_multiplier` (1.2 / 1.375 / 1.55 / 1.725), `tdee_kcal`,
  `adjustment_kcal` (negative = deficit), `calorie_target_kcal`, `protein_g`, `fat_g`,
  `carbs_g`, `set_on`, and `working` (the calculation you showed the athlete).
- **`previous_targets`** — when targets change, move the old object here, then write
  the new one to `targets`.
- **`calorie_cycling`** — `null`, or `{ "training_day": { "kcal", "carbs_g" }, "rest_day": { ... } }`.
- **`meal_plans`** — one object per planned week: `week_of` (the Monday) and `days`,
  each with `day` (`mon`…`sun`), `meals` (`meal`, `description`, `kcal`, `protein_g`)
  and the day's totals.
- **`check_ins`** — `{ "date", "weight_kg", "notes" }`, append-only.

## Validating

Run `python3 personal-trainer/scripts/validate.py coach-data` (needs
`pip install jsonschema`) after writing, when you can run commands. It checks each file
against its schema plus the rules a schema can't express: rep counts matching sets,
no duplicate working weights, and lists in date order.

## Migrating from the old Markdown files

If `coach-data/` holds `athlete-profile.md`, `lift-log.md` or `nutrition.md` from an
earlier version, convert each into its JSON file once: copy the blank template, fill it
from the Markdown (dates to `YYYY-MM-DD`, "4 x 6" to `"sets": 4, "reps": 6`), validate,
tell the athlete what you converted, then delete the old `.md` file only after the
athlete agrees.
