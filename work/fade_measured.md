# Fade: measured, because the README claimed a step no tool performs

Measured against the source blocks at zero offset, cross-correlation 0.999 to 0.9999:

  * **This build (Minshawi)**: a head fade on 001001 alone - the first sample is 1e-22 rising to 7.4e-5
    over about 40 ms while the source is flat at 3e-4 - and no tail fade at all. 001002 and 001003 match
    the source at the first sample, so the head fade is one file, not a build step.
  * **Mansour**: no head fade, and a clear 50 ms tail fade - the envelope falls from 1.53e-4 to 1.18e-5
    while the source holds at 1.12e-4, the same in 001002, 001003 and in the 64k edition.

Both trees documented a 30 ms head and a 50 ms tail fade. Each build does half of what its README claims,
and they do different halves. This section replaces the claim with the measurements.

The lesson is the same family as the read_record fields: a documented processing step that no tool
performs is a claim about audio, and whoever re-encodes next will believe it. The tree must be able to
prove what it says about itself.

## Source of these numbers

The figures above are the El-Khosht build's, measured against the source blocks at zero offset, and they
are recorded here as **attributed, not corroborated**: this clone holds no audio, so they could not be
re-derived on this tree's own files. The Mansour tree's fade claim has since been corroborated on its own
files (48 kHz mono, 5 ms RMS frames, master 11356924 at the offsets in spans_001.json): there the head
rise turned out to be the master's own attack - file and master rise together at the same offset - and
the tail fade is the build's.

Until someone runs the same instrument on this build's files, this section says what another build
measured, which is a citation and not a measurement. It is written down that way so nobody reads it as
this tree's own result.
