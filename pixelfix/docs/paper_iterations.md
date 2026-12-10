# Paper iteration log (/loop, started Dec 9)

Backup of the starting version: docs/.paper_draft.before_loop.md

## Review: weaknesses, in priority order
1. [x] Structure: the intro is a bullet list, not an argument; "Summary of findings" repeats the abstract and §5; §9 (budget) is project bookkeeping, not paper content.
2. [x] §5.4 mixes "second model" with "turn-budget curves"; the "Both models agree: limiting reasoning does not make fixes better" bullet is contradicted by gpt-oss at 30 turns. Split into its own section and reconcile.
3. [x] No Discussion: what should practitioners do (report success vs turn budget, log finish reasons, count empty turns), and when the cap is the wrong choice.
4. [x] §6 qualitative examples are placeholders ("to add"). Fill with real transcript excerpts.
5. [x] Citations are bare arXiv IDs; no reference list.
6. [x] Redundancy: edit-protocol numbers appear in §5.1 twice and in Limitations; controls table and edit paragraph overlap.
7. [x] Only one figure. Add a turn-outcome figure (valid/empty/malformed by set and arm).
8. [x] Final consistency pass: every number in the abstract and intro matches its section; section references correct; length.

## Passes

### Pass 1
- Introduction rewritten as five paragraphs of argument (question → null result → what limits the agent → why it is not "less reasoning is better" → what is new), plus 4 contributions.
- "Summary of findings" removed: every number in it is in §5–§6.
- §9 budget moved to `docs/budget.md`; §8 gets a one-line compute total.
- The intro now cites §5.5 (curves), §5.6 (PyFix) and §7 (discussion), which pass 2 and pass 3 must create.

### Pass 2
- §5.4 now holds only the second model (gpt-oss) and the partial models (Qwen, DeepSeek).
- New §5.5 "The turn budget decides the ranking": the 20-turn ablations for both models, both 5–30 curves, and a closing summary paragraph.
- The "both models agree" bullet is scoped to 20 turns and points to the curves; the gpt-oss 30-turn bullet no longer contradicts it.
- PyFix is now §5.6; all cross-references are checked.

### Pass 3
- New §7 Discussion: why the waste is invisible, a 5-item reporting checklist, when to cap and when not, what this means for reward-design comparisons (RL +3.2 vs setting +38 vs noise 15.7), and why condition overfitting did not appear (66/76 held-out failures involve long content, which no regime samples).
- Limitations → §8, Reproducibility → §9; the §6 script reference is updated.
- I checked every number used in §7 against its source section.

### Pass 4
- §6 placeholders replaced with two real episodes from the 20-turn runs:
  - a default episode with 18 consecutive empty turns (4,095 reasoning tokens each, 76k tokens, unsubmitted) against the same task capped (10 turns, success);
  - a long-content failure: a hard-coded 210 px offset under a fixed header that passes all widths and fails long content.
- The probe overwrite is already described in the taxonomy paragraph.

### Pass 5
- All 30 arXiv IDs resolved with the arXiv API; inline IDs are replaced with author-year citations, and a References section is added (33 entries).
- **Citation error fixed:** 2103.01991 was labelled "PAIRED" but is Gur et al. 2021 (adversarial environment generation for web navigation). PAIRED is Dennis et al. 2020 (2012.02096); both are now cited correctly.
- Added the missing citations for HumanEvalFix (Muennighoff et al., 2023) and GRPO (Shao et al., 2024).
- Still open: ReLook, DesignBench, SVRepair and GUIRepair have no verified identifier.

### Pass 6
- The edit-protocol result is stated once (§5.1, now framed as the answer to the "whole-file writes are long" objection); the duplicate controls bullet and the Limitations copy are removed.
- The "turn limit" limitation is cut from 7 sentences to 4 and points to §5.5 instead of repeating its numbers.
- The T²PO citation is tidied.

### Pass 7
- New Figure 1 (`docs/figures/turn_outcomes.svg`): valid, empty and malformed turns by page set and setting, with success beside each bar. The red empty-turn segment (27% → 0% on big pages) is the paper's core result in one picture.
- The turn curves are now Figure 2a/2b. The figures are referenced from §5.1 and §5.5.

### Pass 8
- All 37 numbers in the abstract and introduction appear in the body; the only exception, "390 px", is an illustrative example.
- No broken section references; Figures 1, 2a and 2b exist and are referenced; every `docs/` path cited exists.

## Verdict
The draft is ready as the competition writeup and as the base for the ICML version. What is left cannot be fixed by editing:
- **Evidence:** one training seed per regime, and single runs for the curve points beyond 10 turns. A second seed (~$25) is the main gap a reviewer will press on.
- **Format:** convert to the ICML LaTeX template and cut to 8 pages, moving §5.4's partial models, §5.6 detail and the §6 tables to an appendix.
- **Citations:** read in full the four papers described from abstracts (Zhu et al. 2026; Lamb et al. 2026; Cheng et al. 2026; Mia & Amini 2026), and find identifiers for ReLook, DesignBench, SVRepair and GUIRepair.
