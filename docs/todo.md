# TODO

## CURRENT BUG

Ranking Editor Improvements

- Add Move Up button
- Add Move Down button
- Prevent duplicate ranks
- Auto-renumber ranks
- Eventually support drag-and-drop ordering

## High Priority

- Implement historical desirability groups

- Validate grouped programs:
  - Duke Therapy
  - Penn Therapy
  - BC Cancer
  - Texas Oncology
  - Mary Bird
  - Wake Forest
  - University of Toronto

- Add reliability-weighted validation metrics
  
- Fully implement year-aware simulation
  - Add config.year support throughout data loading
  - Replace match_program, match_code, and positions_this_year usage
  - Use positions_YEAR, match_program_YEAR, and match_code_YEAR everywhere
  - Enable historical replay (2020-2027)
  - Enable validation against historical Match cycles

- src/data/preferences_repository.py:
    - add_program()
    - remove_program()
    - add_program()
    - remove_program()

- Refactor source tree

- Improve simulation history

- Add ranking hash

- Add run metadata

- Remove application list concept from personalized simulation

- Finish editable ranking interface

- Store rankings in database

- Add run names

- Add match-only filtering

## Medium Priority

- Historical desirability noise using applicant-ratio standard deviations
- Therapy vs Imaging preference modeling
- Historical replay validation (2020-2026)
- Remove match_program_YEAR fields
- Derive participation directly from match_code_YEAR
- Migrate all code to use match_code_YEAR != None
- Match-code support
- Therapy-only mode
- Imaging-only mode
- Program Explorer improvements
- Program desirability studies
- Program desirability analysis
- Match destination plots

## Low Priority

- Non-match simulation
- Offer timing simulation
- Mobile UI