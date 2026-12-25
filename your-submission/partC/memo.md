# Launch review | Try a prompt first

**Decision.** Test prompt engineering with per-language rollback. Consider Hindi and Kannada for a limited launch in week three. Retain baseline Tamil, Telugu, Bengali and Marathi until native review is available. Automated checks cannot certify tone.

**Assumptions.** The local assistant fits on the A100, accepts system instructions and has adequate baseline accuracy. Approved de-identified prompts and reference facts exist. One reviewer covers Hindi and Kannada. All inference stays local.

**Day 1.** Use 20 development prompts per reviewed language, five each for chat, support, factual questions and sensitive situations. Compare baseline with the following addition under identical decoding.

> Match the user's language and formality. Use everyday sentences, as with a colleague. Keep names, numbers, qualifications and safety advice intact. Avoid forced slang.

Randomize left/right, hide labels and ask which sounds more natural, allowing ties. Separately flag meaning, respect and safety errors against the reference. Revise once and freeze before opening the holdout.

**Resources.** Add 100 unseen prompts per reviewed language across the same four categories and 20 automated name/date/amount checks per remaining language. That gives 320 prompts × 2 = 640 replies. Assuming 256 input and 128 output tokens per reply and 10 combined tokens/s, allow 245,760 tokens or 6.83 of 336 GPU-hours. Measure speed on day one. A 64-token prompt cap adds at most 64,000 input tokens per 1,000 requests. A rewriter would generate another 128,000 tokens at the assumed length, plus read its inputs. SFT would require trusting synthetic targets in four unreviewed languages.

**Reviewer budget.** Four minutes per pair × 240 pairs = 16 hours. Week one covers 40 development and 80 blind pairs. Week two covers 120 blind pairs. Reserve two hours weekly for calibration and flagged cases. Seal holdout votes until scoring.

**Success.** Require 65 or more outright naturalness wins per 100 in each language, at most two new minor fidelity errors and zero serious regressions. Ties earn no wins. Why 65: if the prompt made no difference, the chance of 65 or more wins out of 100 is 0.18% (binomial, p = 0.5), so passing is unlikely to be luck; at a true 75% preference it passes 99% of the time, and at 70%, 88%. Reproduce these with `python partC/check.py`; the calculation assumes independent judgments with a constant win probability. A single reviewer measures one person's taste, so a pass licenses a limited Hindi and Kannada launch, not a claim about all speakers.

**Kill criterion.** Stop a language immediately for a changed safety instruction or other critical meaning error. Abandon the prompt wherever it misses any gate by day 14. Present failures and request broader reviewer coverage in week three.