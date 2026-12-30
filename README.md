# Farm Water Mapper

A student project to help farmers see which parts of a field are short of water, using temperature readings from a drone.

**Status:** early prototype. The software runs on simulated data. It has not yet been tested with a real drone or field.

![Sample map made from simulated data](water_map.png)

## Run it

You need Python 3.9 or newer.

```bash
python -m pip install -r requirements.txt
python water_map.py
```

It prints the zones that need attention and saves `water_map.png` and `zones.csv`.

To use your own readings, save a grid of leaf temperatures in °C as a CSV (numbers only, no header), then run:

```bash
python water_map.py readings.csv --air-temp 32
```

## How it works

Plants with enough water cool themselves, so dry plants run hotter. The script compares each spot with the coolest leaves in the field and with an estimated "fully dry" temperature (air temperature + 5 °C). This is a simplified Crop Water Stress Index.

## Limits

- The readings should be of plants. Bare soil runs hot and will look like stress.
- If the whole field is dry, comparing with its coolest leaves will understate the problem.
- The liter estimates and status cutoffs are placeholders and are not calibrated for any crop.

## Next steps

- [ ] Read images from a thermal camera
- [ ] Attach GPS positions to each zone
- [ ] Compare results with soil moisture measurements

## License

MIT. See `LICENSE`.
