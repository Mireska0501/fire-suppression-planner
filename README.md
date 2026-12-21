# Fire Suppression Planner

Clean-agent / CO2 total-flooding sizing aid and audit checklist for
data centres — Python standard library only.

> **⚠️ Read this first — this is a design AID, not certified
> fire-protection engineering.** The calculations here are a study /
> screening tool. A real suppression system must be designed, checked,
> and approved by a **licensed fire-protection engineer** to the
> applicable edition of **NFPA 2001 / ISO 14520** (clean agents),
> **NFPA 12 / ISO 6183** (CO2), and local codes. Agent properties in
> `data/agents.yaml` are **labelled example / typical values** — confirm
> every value against the manufacturer's data sheet before any real
> design. **CO2 at design concentration is lethal**: see the safety
> section below.

## What it does

- **Size** a total-flooding system: agent mass, cylinder count,
  discharge time, and an approximate hold time, from room dimensions
  and a design concentration.
- **Check** the result against screening safety rules (occupied-space
  CO2, openings too large, discharge too slow, hold time too short).
- **Audit**: print a data-centre suppression + detection walk-through
  checklist (detectors, panel, cylinders, room integrity, CO2 safety,
  documentation).

## The formula

NFPA 2001 / ISO 14520 total-flooding formula:

```
W = (V / S) × (C / (100 − C))
```

`W` = agent mass (kg), `V` = enclosure volume (m³), `S` = agent
specific volume (m³/kg) at the design temperature, `C` = design
concentration (% by volume). Specific volume is corrected for
temperature (and pressure) with the ideal-gas ratio — an
approximation; the manufacturer's tables govern for a real design.

## Install

Requires Python 3.9+. No runtime dependencies.

```
git clone https://github.com/Mireska0501/fire-suppression-planner.git
cd fire-suppression-planner
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt   # pytest, for tests only
```

## Usage

Size a CO2 system for a 10 × 8 × 3 m data hall at 34% design
concentration:

```
PYTHONPATH=src python -m suppression_planner size --agent co2 \
    --length 10 --width 8 --height 3 --concentration 34
```

Real output:

```
# Fire Suppression Sizing

Agent: Carbon dioxide (CO2) (co2)
Room: 10.0 x 8.0 x 3.0 m
Volume: 240.00 m3   Floor: 80.00 m2
Temperature: 20.0 C   Pressure: 101.3 kPa
Design concentration: 34.0%
Specific volume: 0.5581 m3/kg
Agent required: 221.53 kg
Cylinders: 5 x 45 kg
Discharge time: 60 s (limit 60 s)
Hold time: not estimated (no leakage area given)

## Safety checks
- [WARNING] co2_unoccupied: CO2 is lethal at design concentration even in unoccupied
  spaces: pre-discharge alarm and time delay are required, and entry must be
  controlled. ...
```

A clean-agent example (FK-5-1-12, 5.6%, with a leakage area so the
hold time can be estimated):

```
PYTHONPATH=src python -m suppression_planner size --agent fk-5-1-12 \
    --length 10 --width 8 --height 3 --ela-m2 0.05
```

```
Agent: FK-5-1-12 (Novec 1230 type clean agent) (fk-5-1-12)
Design concentration: 5.6%
Specific volume: 0.0719 m3/kg
Agent required: 198.02 kg
Cylinders: 4 x 50 kg
Discharge time: 10 s (limit 10 s)
Hold time (approx.): 4199 s
```

Options: `--temperature`, `--pressure-kpa` (altitude),
`--cylinder-kg`, `--discharge-time`, `--openings-m2`, `--ela-m2`,
`--occupied`, `--output report.md` / `--format json`.

Audit checklist for a site:

```
PYTHONPATH=src python -m suppression_planner audit --site "Data Hall B"
PYTHONPATH=src python -m suppression_planner audit --site "Data Hall B" --output checklist.md
```

Or install the command: `pip install -e .` then `suppression-planner size ...`

## Agents

| Key | Agent | Default conc. | Example range | Discharge limit |
| --- | --- | --- | --- | --- |
| `co2` | Carbon dioxide (CO2) | 34% | 34–50% | 60 s |
| `fk-5-1-12` | FK-5-1-12 (Novec 1230 type) | 5.6% | 4.5–6.0% | 10 s |
| `hfc-227ea` | HFC-227ea (FM-200 type) | 7.0% | 6.25–9.0% | 10 s |

All values live in `data/agents.yaml` and are **labelled examples**.
The correct design concentration depends on the fuel / hazard class
and must come from the standard for that hazard.

## Safety checks

| Check | What fires it |
| --- | --- |
| `co2_occupied` (critical) | CO2 system in a normally occupied room |
| `co2_unoccupied` (warning) | Any CO2 system — alarm + delay required |
| `openings_too_large` | Unclosable openings > 1% of floor area |
| `discharge_too_slow` | Discharge time over the agent limit |
| `hold_time_short` | Estimated hold time < 600 s (10 min) |

A clean result is **not an approval** — it only means none of these
screening rules fired.

### CO2 safety

CO2 extinguishes by displacing oxygen and is **lethal at design
concentration**. It must not be used in normally occupied spaces
without the NFPA 12 / ISO 6183 safeguards: pre-discharge alarm, time
delay, evacuation, and lock-off. Even in unoccupied spaces, entry
must be controlled and a post-discharge purge procedure must exist.

## Hold time — approximate

The hold-time figure is a rough screening estimate: concentration is
modelled as decaying exponentially as agent leaks through the
effective leakage area (`Q = ELA × 0.25 m/s`, a labelled assumption).
It is **not** the NFPA 2001 door-fan / enclosure-integrity
calculation — a real design needs a room-integrity (door-fan) test.

## Tests

```
PYTHONPATH=src pytest -q
# 28 passed
```

Tests verify the formula against hand-computed values (e.g. CO2,
240 m³ at 34% → 220.78 kg at the reference specific volume),
temperature correction, cylinder rounding, hold-time behaviour,
every safety flag, the checklist, and the CLI end to end.

## Project layout

```
data/agents.yaml            agent properties (labelled examples)
src/suppression_planner/
  agents.py                 agent data + small YAML-subset loader (stdlib only)
  room.py                   protected-zone model
  sizing.py                 NFPA 2001 / ISO 14520 formula, hold-time estimate
  safety.py                 screening safety checks
  checklist.py              audit checklist template
  cli.py                    size / audit commands
tests/
  test_suppression_planner.py   28 tests
```

## Limitations

- Screening / study tool only — not a substitute for a licensed
  fire-protection engineer, the manufacturer's design manual, or the
  applicable standard edition.
- Agent values are examples; design concentration depends on the
  hazard and must be confirmed.
- Gross room volume is used (no deduction for equipment / raised
  floor voids unless you adjust the dimensions).
- Hold time is a rough leakage estimate, not a door-fan test result.
- No flooding-factor / safety-factor practice beyond the formula
  itself is applied — the applicable standard's factors must be added
  by the designing engineer.

## Background

Built from hands-on experience with data-centre fire alarm systems,
smoke / heat detectors, and CO2 firefighting systems, and from
designing data-centre fire-suppression and detection audit tasks as a
freelance SME Task Creator (Engineering, Construction, and
Facilities).

## License

MIT — see [LICENSE](LICENSE).
