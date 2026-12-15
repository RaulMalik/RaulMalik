# The README's picture

My GitHub contribution calendar worked as **phulkari**, the darned silk embroidery of Punjab, redrawn every hour.

- **The stitches** sit straight on the page, with no cloth drawn behind them. Each day of the last year is a
  square, laid out as GitHub lays out the calendar (a column a week, Sunday at the top), above a ground of darned
  triangles, as a phulkari's edge is finished.
- **A day with contributions** is a diamond of darning stitches, as phulkari is worked. In the dark theme it runs
  from cream for a quiet day through saffron and gold to gold with a magenta heart; on white, from pale silk to
  madder red with a gold heart. The levels are on a log scale against the busy end of the year (its 97th
  percentile), so one huge day does not leave the rest pale. Neighbouring diamonds turn their stitches, so the silk
  catches the light two ways. A day with none shows only the traced pattern, waiting to be filled.
- **One thread** sews my signature (the outline of `trace.svg`) and runs from the top of its R up to the needle,
  parked where tomorrow's stitch goes. By day the year is stitched in over about two seconds, quiet weeks quickly
  and busy ones slowly, then the signature is sewn, the thread drawn up to the needle, and a sheen runs once
  across the silk. At night in Copenhagen (23:00 to 06:00) nothing moves and the needle lies after the full stop.
  With reduced motion asked for, the picture is still.
- **The whole picture** links to raulmalik.com, which it names under the stitches.
- **Text** is drawn as glyph outlines of IBM Plex Sans and Mono (OFL, in `fonts/`), so no font loads.
  `make_kit.py` writes those outlines to `kit.json`.

The workflow `.github/workflows/phulkari.yml` fetches the calendar with its own token every hour, draws both
themes with `render.py` (the standard library only), and force-pushes them to the `output` branch when they
changed. If the calendar does not come or its days do not add up to its total, nothing is published.

GitHub pauses a scheduled workflow after 60 days without activity in the repository; enable it again from the
Actions tab.

```sh
cd hero && python3 -m unittest test_render && cd ..
gh api graphql -f login=RaulMalik -F query=@hero/calendar.graphql > calendar.json
python3 hero/render.py calendar.json auto out
```
