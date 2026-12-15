# The README's picture

My GitHub contribution calendar as a Punjabi field through the year, redrawn every hour.

- **The crops.** Each week of the last year is a clump of crops on a strip of ploughed soil, the newest on the
  right. Its height is the square root of that week's contributions against the busy end of the year (the 97th
  percentile of weeks with any), so one huge week does not flatten the rest. A week with none is bare soil with a
  few sprouts. A clump's shape comes from its week's own date, so it keeps it as the year moves on.
- **The seasons.** Each clump is what grows in a Punjabi field in its month: mustard (sarson) in flower in December
  and January, wheat green in February and March and ripe in April and May, rice paddy green through the monsoon
  (June to August) and golden from September to November.
- **The kite.** A patang flies from a charkhi (the spool) standing in the soil at today. By day the crops grow in
  week by week, the string pays out a few pixels at a time, and the kite appears on its end; it is all still within about four
  seconds. At night in Copenhagen (23:00 to 06:00) nothing moves: the kite is reeled in and lies in the field under
  the moon. With reduced motion asked for, the picture is still.
- **Pixels.** The crops, soil, kite, spool and moon are pixel art on a 3-unit grid (`PX`), drawn as merged
  runs with crisp edges.
- **Text** is drawn as glyph outlines of IBM Plex Sans and Source Code Pro (OFL, in `fonts/`), and the signature from the
  outline in `trace.svg`, so no font loads. `make_kit.py` writes both to `kit.json`.
- **Languages** are the Python, C++ and Rust logos from [Simple Icons](https://simpleicons.org) (CC0, in `icons/`),
  drawn in the same grey as the captions.
- **The look** follows raulmalik.com: the field in one grey ink, its gold only for what is in flower or ripe,
  and the signature beside the name, like a signed letterhead.
- **The whole picture** links to raulmalik.com.

The workflow `.github/workflows/field.yml` fetches the calendar with its own token every hour, draws both themes
with `render.py` (the standard library only), and force-pushes them to the `output` branch when they changed. If
the calendar does not come or its days do not add up to its total, nothing is published.

GitHub pauses a scheduled workflow after 60 days without activity in the repository; enable it again from the
Actions tab.

```sh
cd hero && python3 -m unittest test_render && cd ..
gh api graphql -f login=RaulMalik -F query=@hero/calendar.graphql > calendar.json
python3 hero/render.py calendar.json auto out
```
