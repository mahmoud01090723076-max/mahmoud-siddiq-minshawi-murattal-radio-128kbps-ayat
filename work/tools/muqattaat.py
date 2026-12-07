"""muqattaat.py - the one place the muqatta'at form set and the vowel list live on this tree.

Rule 152 in its two-condition form: a reference word qualifies as a muqatta'at only if, stripped of its
marks, it is one of the forms below AND it carries no vowel mark - a muqatta'at is written with madda,
sukun or a dagger alef and never with fatha, damma, kasra, shadda or tanwin.

The vowel test has to be applied to the RAW word, before any normalisation: our normaliser strips every
mark, so a normalised word looks perfectly valid and the evidence of which marks it carried is gone. Any
class that ever needs to know what marks a word carried will hit this, and will hit it silently.

The single implementation on the Mansour tree is edgeclass.muqattaat_form. This file exists because that
tree is not mounted beside this one; the constants are identical and the missing fourteenth form here
would be عسق, the opening of 042002, which a derivation from "the first word of the opening ayah" cannot
see because حم is 042001's word. If the two trees are ever co-mounted, rederive.py should import
edgeclass and this file should be deleted rather than kept in step.
"""
MUQATTA_FORMS = {'الم', 'المص', 'المر', 'الر', 'كهيعص', 'طه', 'طسم', 'طس', 'يس', 'ص', 'حم', 'عسق', 'ق', 'ن'}
VOWEL_MARKS = set('\u064b\u064c\u064d\u064e\u064f\u0650\u0651')

def form(raw):
    """The muqatta'at form the raw reference word matches, or None. Both conditions or nothing."""
    if not raw:
        return None
    if any(c in VOWEL_MARKS for c in raw):
        return None
    stripped = ''.join(c for c in raw if not ('\u064b' <= c <= '\u065f' or c in '\u0670\u0640'))
    return stripped if stripped in MUQATTA_FORMS else None
