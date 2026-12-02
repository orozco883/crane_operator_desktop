# Crane Operator Desktop App

A Tkinter-based educational crane-capacity game. This is a simplified simulation and must not be used for real-world crane operation, lift planning, or safety decisions.

## Requirements

- Python 3.10 or newer
- Tkinter (included with most standard Python installations)
- Matplotlib (installed from `requirements.txt`)

## Install

From the project directory, run:

```powershell
python -m pip install -r requirements.txt
```

## Launch

```powershell
python app.py
```

## Controls

- Press **Start**, then use the arrow keys to move the trolley and hook in 1 ft steps.
- Press **Space** to pick up a nearby load or deliver the carried load to its marked target.
- The on-screen directional and pickup/delivery buttons are also available.
- Choose Easy, Medium, or Hard before starting a round.
- Use **Restart** to reset the current round.

The capacity panel shows the current allowed capacity and utilization. The **Interactive graph** tab shows the conservative step capacity by radius and updates with the current crane radius and carried load. Its Matplotlib toolbar supports zoom, pan, and saving the graph as an image. Use **Export Lift History** to save completed/failed lift records as a CSV file.

## Tests

Run the unit tests from the project directory:

```powershell
python -m unittest -v
```
