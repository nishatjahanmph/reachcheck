# reachcheck

Find the groups a prevention program is under-reaching.

Prevention programs usually report what they did: tests performed, people served, referrals made. Whether they reached the people they were funded to reach often becomes clear only when the year's data are compiled. `reachcheck` takes a small table of counts and shows, in one screen, which groups are being reached at a clearly lower rate than everyone else.

Python 3.9 or later. No other dependencies.

## Input

A CSV file with one row per group:

```
group,eligible,served
"English, urban",4100,2542
"Navajo, frontier",620,229
```

`eligible` is the number of people in the group the program is meant to reach. `served` is the number it reached. Only counts are needed; no person-level data.

## Example

```
reachcheck examples/groups.csv
```

```
Overall reach: 5914 of 10319 (57.3%)

Group             Eligible  Served  Reach  95% CI          Vs. others  Status             People short
English, urban    4100      2542    62.0%  60.5% to 63.5%  1.14x       ok
English, rural    2300      1357    59.0%  57.0% to 61.0%  1.04x       ok
Spanish, urban    1800      1044    58.0%  55.7% to 60.3%  1.01x       ok
Spanish, rural    1250      600     48.0%  45.2% to 50.8%  0.82x       ok
Navajo, frontier  620       229     36.9%  33.2% to 40.8%  0.63x       under-reached      134
Other languages   240       139     57.9%  51.6% to 64.0%  1.01x       ok
Unhoused          <11                                                  too few to report

Under-reached: Navajo, frontier
```

The example counts are invented.

## How a group is flagged

- **Reach** is served divided by eligible, with a 95% Wilson confidence interval.
- **Vs. others** is the group's reach divided by the reach of all other groups combined.
- A group is **under-reached** when that ratio is below 0.80 and the difference is statistically clear (two-proportion test, corrected for the number of groups tested).
- A group below 0.80 without a clear difference is shown as **lower, not clear**.
- **People short** is how many more people the group would have had served at the others' rate.
- Groups with fewer than 11 eligible people are not tested and their counts are not printed.

Options: `--ratio`, `--alpha`, `--min-cell`, `--format markdown|json`, and `--group/--eligible/--served` to name the columns.

## Limits

- The result is only as good as the `eligible` count. If the denominator is an estimate, say so when sharing the table.
- A flag shows a difference in reach, not its cause.
- Groups are tested one at a time against everyone else; overlapping groups are not handled.
- It has been tested on synthetic data only.

## Tests

```
python -m unittest -v
```

## License

MIT. See `LICENSE`.
