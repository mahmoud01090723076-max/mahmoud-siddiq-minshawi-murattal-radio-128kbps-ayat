# Facts blocks

What a row in `work/spans_*.json` carries beyond its cut in its `facts` block, and the rule that keeps the block
readable in a diff.

The name is deliberate: the Khosht corpus carries its own `work/ROW_SCHEMA.md`, a different document, and two files
with one name in two corpora is the ambiguity rule 207 is about, one level up from boundary numbers.

## The facts block

A row's `facts` block is measured, not asserted. It says what the instrument heard on the master, where the
published cut sits relative to that measurement, and what the published file itself carries at its head. It is
written by the lane that measured the row, and where it corrects a status the row already carried it says so.

Keys:

| key | what it holds |
| --- | --- |
| `instrument` | the tool's name and the commit the file came from |
| `ladder` | the thresholds actually run in dB, the runs at each, and the seam standard named |
| `run_start_s`, `run_end_s`, `run_duration_s` | the quiet run at the seam standard |
| `run_range_across_ladder` | the same three across the whole ladder, beside the standard reading rather than instead of it |
| `midpoint_s` | the run's midpoint, which is where a cut belongs |
| `published_cut_s` | the row's own cut time |
| `offset_s` | published cut minus midpoint, signed |
| `clip_s_negative_means_cut_inside_the_pause_so_nothing_of_the_previous_word_is_in_the_next_file` | signed; negative means the cut lies inside the pause |
| `published_head` | the leading silence and the speech onset measured on the delivered file, both editions |
| `master_ref` | the master the measurement was taken in, by id, not the one the row claims |
| `editions` | which editions were measured |
| `verdict` | `placement_ok`, `placement_defect` or `unmeasurable`; unmeasurable is a real value, not a failure |

`published_head` is the one field measured on the artifact rather than on the master, and that is the field that
catches a row whose master ref is wrong.

## Insert it as one line, never by re-serialising the row

A facts block goes in as a single line - `"facts": {...},` - immediately after the row's opening brace. Every
other byte of the row stays as it was.

Re-dumping the row with `json.dumps(indent=1)` rewrites every line of it, and diffguard reads that as churn: the
first attempt at these blocks changed 294 lines for 3 rows against an allowance of 280, and diffguard was right to
fail it. The churn is real, not cosmetic - a row that has been rewritten is a row whose values someone has to
re-read, whether or not they changed. It is the same failure as a stale whole-file copy that loses work, one
scale down: the tool wrote more than the change it was making.
