Sheikh محمود صديق المنشاوي — murattal, as broadcast by Egyptian Quran Radio.

Cut per ayah at 44100 Hz.

The masters are 48000 Hz from misrquran.gov.eg.

21. A commit that replaces audio rewrites the plan in the same commit. bb1e3ed
    created 003153 and 003154 with their plan; 4584dfb moved the 003153|003154
    boundary 43.5 s earlier, replaced both binaries and edited spans_003.json,
    but left plan_span behind. Nothing compared plan to file until the
    whole-tree check did, hours later. The audio and the plan move together or
    neither moves.

22. A pair whose deltas cancel to within one frame is rounding; a pair whose
    deltas cancel to a real number is a boundary that moved. wF measured 12
    equal-and-opposite pairs on part 56, every one plus or minus one sample:
    mp3 frame rounding. 003:153|154 cancelled to 1,920,776 samples. The test is
    not whether a pair is equal and opposite, it is what the pair sums to.

23. A delta past tolerance fails the row, but it has two possible causes: a bad
    cut or a stale plan. The words either side decide which, and the gate names
    the one it believes. A stale plan whose delta lands INSIDE tolerance is
    invisible to this rule; nothing in the build currently detects it.

24. A whole surah's table is work/spans_<surah>.json. A slice of a surah cut
    from one part and completed by another is work/spans_<surah>_part<NN>.json.
    A table never takes a name that already exists on main; if the name is
    taken, the table is a slice and its name says which part it came from.
    Every row carries its own surah field regardless of the file name.

25. A converter must detect a read record by SHAPE, not by one key name: n or
    heard_words present with instrument, verdict and transcript. If a record
    already names its instrument, skip the row. If the shape is right and the
    key is old, move it rather than rewriting it. Never write a placeholder over
    a populated record. c6985f9 replaced 48 tables' populated "read" records
    with anonymous counts because its test asked only for "read_counts".

26. Instrument strings are not standardised and must not be retro-standardised.
    A table naming "readcheck.read_file (tools/ pipeline 09b3ba5, whole-file
    pass)" is telling the truth about which reader ran. A mass rewrite of
    instrument strings across 105 tables is the same operation that destroyed
    evidence, and tidiness is not worth the risk. The census accepts any
    non-empty instrument naming a reader and a pass type and counts the rest as
    anonymous; future rows use a canonical prefix, past rows keep what they said.

27. The template counter skips empty and null notes explicitly. Rows with no
    note must never be read as a repeat of one another.
