# Crane Operator Desktop App

## Purpose
Convert the existing Crane Operator web game into a Python desktop application for construction management students.

## Platform
Use Python and Tkinter. The application must launch using python app.py.

## Inputs
- Arrow keys to move the trolley and hook.
- Spacebar to pick up and deliver loads.
- Loads weighing 5000, 8000, and 12000 lb.
- Operating radius between 50 and 150 ft.
- Easy, Medium, and Hard difficulty levels.

## Calculations

| Radius (ft) | Capacity (lb) |
|---|---|
| 50 | 20000 |
| 75 | 13000 |
| 100 | 9000 |
| 125 | 7000 |
| 150 | 5500 |

Use the next larger chart radius for intermediate values.

Capacity percentage = load weight / allowed capacity * 100.

Warning at 90% or higher.
Tip-over above 100%.

Award 100 points per successful delivery.

## Outputs
- Interactive crane simulation.
- Current radius and load weight.
- Capacity percentage and warnings.
- Timer and score.
- Lift history.
- Interactive capacity graph.

## Look and Feel
Use a yellow, black, and gray construction theme with a Tkinter Canvas for the crane and construction site.

## Validation
Hand-calculated cases:

1. Radius 74 ft, load 11700 lb:
   Capacity 13000 lb, 90%, warning.

2. Radius 75 ft, load 13000 lb:
   Capacity 13000 lb, 100%, warning without tip-over.

3. Radius 76 ft, load 10000 lb:
   Capacity 9000 lb, 111.11%, tip-over.

4. Property check:
   At 100 ft, doubling the load from 2000 to 4000 lb must double the capacity percentage from 22.22% to 44.44%.

## Out of Scope
- Real-world crane lift planning.
- Advanced crane physics.
- Crane operator certification.

## Added Features
1. Export lift history to a CSV file.
2. Embedded interactive Matplotlib capacity graph with navigation toolbar.

## Build Stages
1. Complete the specification.
2. Build the working Tkinter game.
3. Validate all calculations and gameplay.
4. Add CSV export and rerun validation.
5. Add Matplotlib graph and rerun validation.
6. Complete README and final testing.
