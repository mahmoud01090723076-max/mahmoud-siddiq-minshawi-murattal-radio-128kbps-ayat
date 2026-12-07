# exit 13, exit 37, and the two ways a gate statement goes wrong

This section belongs in README.md; it is kept here because the README is outside this clone's sparse
checkout and cannot be committed from it. Whoever owns the tree should fold it in.

## exit 13 is red on twelve rows, and that is the design

Verified, not assumed: exit 13's twelve stamped row-editions and the twelve rows refused the
`inherited` marker are the same twelve - `spans_021.json` ten at 64k and `spans_073020.json` two. Each
is a row whose verdict was copied from an edition block while its instrument is a stub stamp, so the
marker is refused and the gate reports the refusal on every run. A failing gate here is the gate doing
its job, not a regression: do not close it, and do not read it as a bug.

The correction that produced this section is the point of it. For an hour this tree's record said
"exits 13/14/19 gone". Exit 13 was not gone; it was failing on those twelve, and a failing gate
described as closed is wrong in the direction that matters.

## Two ways a gate statement goes wrong, and they are the same way

A gate that is green because it cannot go red, and a gate described as closed while it is failing,
leave a reader with the same wrong belief: both are statements about the gate rather than about the
rows, and neither leaves a trace. This tree has had both in one morning - three structurally green
gates, and the "exits gone" sentence above.

So every exit code carries its current state written down with the rows it names: the code, whether it
is ok, failing or could-not-check, and the row-editions that make it so. A code with no rows named is
not a state; it is a claim.

## exit 37, NO CLEARANCE WITHOUT A CITATION: 573 and the route to zero

A cleared row-edition counts as cited when its note carries a number - a window range, a count, a level
- or an owner message id. On this tree: 3,241 cleared row-editions, 2,668 cited, **573 cleared on an
assertion**, and 9 boilerplate note texts reused on 5 or more rows covering 60 row-editions (a sentence
copied onto forty rows cites nothing on any of them).

The 573 are not one job. Sorted by what it would take to cite them:

  * **562** carry a count and the edge words in the row itself. The evidence is already in the tree;
    the citation is missing, not the measurement. These can be cited by rewriting the note from the
    row's own numbers, and the rewrite is mechanical.
  * **11** carry neither a count nor edge words. These need a read before they can be cited, and until
    then they stay uncited rather than cleared.

So the route to zero is 562 note rewrites and 11 reads, in that order. The count stays red until the
last of them is cited or withdrawn.
