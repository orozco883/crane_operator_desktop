# Request Log

## 2026-12-01 — Review and complete Option A specification
- **Asked:** Read `AGENTS.md` and `spec.md`; compare the desktop spec with the existing web project's `index.html` and `spec.md` if accessible; do not modify the web project; identify missing requirements; clarify gameplay; check all four validation cases; defer CSV export and the interactive Matplotlib graph; do not write `app.py`; record the request here; ask about remaining decisions.
- **Changed:** Expanded the desktop specification to include the web game's core controls, load/target locations, capacity and safety rules, difficulty, timer, restart, and lift-history behavior. Corrected and explained the three numeric validation cases and the load-doubling property check; retained the web spec's 100-ft/8,100-lb case as an additional regression check. Moved CSV export and Matplotlib graph into separate later build stages. No `app.py` was created and the web project was not modified.
- **Decision:** The user confirmed that the timer continues after all loads are delivered, matching the web implementation.
- **Worked:** Yes. The web files were accessible and inspected; the desktop specification and request log were updated. No `app.py` was created and the web project was not modified.

## 2026-12-01 — Build first Tkinter game version
- **Asked:** Read `AGENTS.md` and `spec.md`; build the first working desktop app with the web game's crane scene, controls, deliveries, capacity safety, tip-over animation, difficulty, timer, score, restart, and lift history. Do not add CSV export or Matplotlib; run initial tests, explain manual checks, and update this log.
- **Changed:** Created `app.py` with the Tkinter game and `test_app.py` with focused calculation/gameplay-helper tests. CSV export and Matplotlib remain unimplemented. Started the app for manual play; the web project was not modified.
- **Worked:** Yes for startup and automated checks: all 7 unit tests passed, editor diagnostics reported no errors, and the app window remained open and responding. Interactive gameplay still needs manual verification.
