# Crane Operator Desktop App

## Purpose and Safety
Port the existing Crane Operator web game to a Python desktop application for construction management students. This is a simplified educational simulation, not a real crane safety tool; it must not be used for real-world crane operation, lift planning, or safety decisions.

## Platform
- Implement the application in Python with Tkinter.
- Launch it with `python app.py`.
- Draw the crane and construction site with a Tkinter Canvas.

## Core Game
- Show a side-view construction site, a crane, three loads, and a marked delivery target for each load.
- All loads are available at the start and may be delivered in any order. Carry only one load at a time.
- Load weights and existing web-game pickup/target radii:

| Load | Pickup radius | Target radius |
|---:|---:|---:|
| 5,000 lb | 50 ft | 56 ft |
| 8,000 lb | 60 ft | 66 ft |
| 12,000 lb | 68 ft | 74 ft |

- Start the selected difficulty's countdown when the player presses Start. Medium is the default.
- Award 100 points for each successful delivery. Invalid pickup or release attempts have no penalty and do not change game state.
- End the round when the timer reaches zero or the crane tips over. At game over, disable movement and load actions. Restart starts a new round and resets the timer, score, crane position, carried load, load positions/states, and lift history. The selected difficulty remains selected.
- Delivering all three loads does not end the round early; the timer continues until timeout or tip-over.

## Controls and Gameplay Rules
- Left/right arrows move the trolley toward smaller/larger operating radii; up/down arrows raise/lower the hook.
- Each key press moves the relevant game-world coordinate by 1 ft. Clamp operating radius to 50-150 ft and hook height to 0-30 ft. Start at radius 50 ft and hook height 8 ft.
- Space picks up a load when the hook is empty, or attempts to deliver the carried load when carrying one.
- Measure pickup/delivery proximity as straight-line distance in the radius/height game-world coordinates to the load or target at ground level. A pickup is valid if an available load is within the selected difficulty's tolerance and the hook is within 1 ft of ground level. If several loads qualify, pick the nearest.
- A delivery is valid if the carried load is within the selected difficulty's tolerance of its marked target and the hook is within 1 ft of ground level.
- Invalid pickup/release attempts show a visible status message and leave game state unchanged. An invalid release does not drop the load.
- Display Start and Restart controls, a difficulty selector, timer, score, current load and weight, operating radius, capacity chart/readout, safety status, status messages, and lift history. Communicate safety status with text as well as color.

## Capacity and Safety
Use this example crane load chart:

| Radius (ft) | Capacity (lb) |
|---:|---:|
| 50 | 20,000 |
| 75 | 13,000 |
| 100 | 9,000 |
| 125 | 7,000 |
| 150 | 5,500 |

- For a radius between chart values, conservatively use the capacity at the next larger chart radius. For example, 74 ft uses the 75-ft capacity; 76 ft uses the 100-ft capacity. Clamp radius to the 50-150 ft chart range.
- Capacity percentage = load weight / allowed capacity * 100.
- Warn at 90% or higher. Tip over only above 100%; exactly 100% warns but does not tip over.
- Check capacity when picking up a load and whenever the radius changes while carrying it. A tip-over ends the round immediately.
- Display percentage to two decimal places. The underlying calculation should retain sufficient precision for threshold comparisons.

## Difficulty
The difficulty selector cannot change during an active round. Difficulty changes only round duration and pickup/delivery tolerance; it does not change load weights, the capacity chart, or safety thresholds.

| Difficulty | Round duration | Pickup/delivery tolerance |
|---|---:|---:|
| Easy | 180 seconds | 10 ft |
| Medium (default) | 120 seconds | 5 ft |
| Hard | 60 seconds | 2 ft |

## Lift History
- Show history for the current round only.
- Record each successfully delivered load once with outcome, weight, operating radius, and capacity percentage at delivery.
- If timeout or tip-over occurs while carrying a load, record one failed lift with weight, operating radius, and capacity percentage at game end.
- Invalid pickup/release attempts do not create history entries. Restart clears history.

## CSV Export
- Provide an **Export Lift History** button that opens a save-file dialog and defaults to a `.csv` file.
- Export one row per current-game history entry with load weight in pounds, operating radius in feet, capacity percentage, and lift outcome.
- Use a UTF-8 CSV format with spreadsheet-friendly encoding and headers so the file opens correctly in Excel.
- If history is empty, show a status message and do not open the save dialog.
- If the user cancels the dialog, leave game state unchanged and return without writing a file.
- Report file-write errors visibly.

## Interactive Matplotlib Capacity Graph
- Embed a Matplotlib capacity graph in the Tkinter application.
- Plot operating radius in feet on the x-axis and allowed load in pounds on the y-axis.
- Display the conservative capacity chart as a step graph matching `capacity_for_radius`, including its chart-boundary behavior.
- Show the current operating radius and carried load on the graph; update the readout and markers as radius or carried load changes.
- Include the Matplotlib navigation toolbar for zooming, panning, and saving the graph as an image.

## Look and Feel
- Use a yellow, black, and gray construction theme.
- Make the scene, controls, targets, status messages, and safety warnings easy to distinguish.
- Keep the layout clear and usable at typical desktop window sizes.

## Validation
The four required hand-calculated checks below use the capacity rule and safety thresholds above. Expected percentages are shown rounded to two decimal places; comparisons use unrounded values.

| Case | Radius | Load | Capacity used | Percentage | Expected result |
|---|---:|---:|---:|---:|---|
| 1 | 74 ft | 11,700 lb | 13,000 lb | 90.00% | Warning, no tip-over |
| 2 | 75 ft | 13,000 lb | 13,000 lb | 100.00% | Warning, no tip-over |
| 3 | 76 ft | 10,000 lb | 9,000 lb | 111.11% | Warning and tip-over |
| 4a | 100 ft | 2,000 lb | 9,000 lb | 22.22% | No warning, no tip-over |
| 4b | 100 ft | 4,000 lb | 9,000 lb | 44.44% | No warning, no tip-over; exactly double case 4a |

Case 1 is exactly 11,700 / 13,000 * 100 = 90%. Case 2 is exactly 100%. Case 3 is 111.111...%, which rounds to 111.11% and is above the tip-over threshold. At 100 ft the capacity is 9,000 lb: 2,000 / 9,000 * 100 = 22.222...% and 4,000 / 9,000 * 100 = 44.444...%, so doubling the load exactly doubles the percentage.

Additional web-spec regression check: at 100 ft with an 8,100 lb load, capacity is 9,000 lb and utilization is exactly 90%, so the result is warning without tip-over.

### Validation Results

The cases below were run against the desktop app's `evaluate_capacity` calculator. Expected and actual warning/tip-over values are Boolean outcomes; percentages are displayed to two decimal places. All cases passed.

| Test | Expected capacity | Actual capacity | Expected utilization | Actual utilization | Expected warning / tip-over | Actual warning / tip-over | Result |
|---|---:|---:|---:|---:|---|---|---|
| Case 1: 11,700 lb at 74 ft | 13,000 lb | 13,000 lb | 90.00% | 90.00% | Yes / No | Yes / No | Pass |
| Case 2: 13,000 lb at 75 ft | 13,000 lb | 13,000 lb | 100.00% | 100.00% | Yes / No | Yes / No | Pass |
| Case 3: 10,000 lb at 76 ft | 9,000 lb | 9,000 lb | 111.11% | 111.11% | Yes / Yes | Yes / Yes | Pass |
| Case 4a: 2,000 lb at 100 ft | 9,000 lb | 9,000 lb | 22.22% | 22.22% | No / No | No / No | Pass |
| Case 4b: 4,000 lb at 100 ft | 9,000 lb | 9,000 lb | 44.44% | 44.44% | No / No | No / No | Pass |
| Case 4 property: 4b is twice 4a | Same 9,000 lb chart capacity | Same 9,000 lb chart capacity | 2 x 22.22% = 44.44% | 2 x 22.22% = 44.44% | No / No for both | No / No for both | Pass |
| Web regression: 8,100 lb at 100 ft | 9,000 lb | 9,000 lb | 90.00% | 90.00% | Yes / No | Yes / No | Pass |

All seven existing capacity/gameplay unit tests passed, including the validation cases, load-doubling property, exact-capacity threshold, radius selection/clamping, and web regression check.

#### CSV export validation

The CSV export writes the four requested columns (`Load Weight (lb)`, `Operating Radius (ft)`, `Capacity Percentage (%)`, and `Lift Outcome`) with percentage formatted to two decimal places. The export test cases passed: saved rows and headers were readable with a UTF-8 BOM, successful dialog selection wrote a file, empty history skipped the dialog and reported status, canceled save did not write, and a write error was reported visibly. The user also ran `python -m unittest -v` in the terminal and reported that all tests passed (12 tests total).

#### Matplotlib graph validation

Matplotlib 3.11.2 installed successfully in the project virtual environment (Python 3.15.2) from `requirements.txt`. A unit test was added to verify every graph step point against the conservative capacity calculation. The test/full-suite execution was interrupted before a result was captured; graph rendering, live updates, and toolbar operation have not yet been confirmed by a completed test run. The previously confirmed 12-test CSV/base suite and capacity validation results remain as recorded above.

#### Manual desktop validation

The user manually tested the playable 12,000 lb load at a 74 ft operating radius. The app displayed an allowed capacity of 13,000 lb and utilization of 92.31%, showed a capacity warning, and did not tip over. This manual result passed and confirms the 75 ft chart-step rule in gameplay.

## Out of Scope
- Real-world crane lift planning, certification, or safety decisions.
- Advanced crane physics.

## Build Stages
1. Complete and confirm this specification.
2. Build the working Tkinter game and core controls/gameplay.
3. Implement capacity, safety, timer, game-over, and Restart; validate all cases above.
4. Add Easy/Medium/Hard and validate timer/tolerance behavior and capacity regressions.
5. Add lift history and validate success, failure, invalid-action, and Restart behavior.
6. Add CSV export as a separate feature and rerun relevant validation. **Completed:** export handling, file-format tests, empty-history/cancel/error tests, and all existing tests passed.
7. Add the interactive Matplotlib capacity graph as a separate feature and rerun relevant validation. **Implemented; verification pending:** dependency installation succeeded, but graph/full-suite test output was interrupted.
8. Complete README and final testing. **README completed; final test confirmation remains outstanding.**
