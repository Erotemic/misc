# Mathematical sources and qualifications for the Shaq meme

Updated November 1, 2026. **All eight captions describe newly discovered
mathematical results, new counterexamples, or reported new proofs.** A
formalization of an already-known theorem (such as Fermat's Last Theorem) is
not used. A *new* mathematical proof expressed in Lean is still eligible.

The meme intentionally retains the short punchy wording selected by the author.
The statements about Navier–Stokes, the Exponential Time Hypothesis, and the
17-square packing are **announced proof claims**, not independently accepted
resolutions as of this writing. The caption wording is a joke, not a statement
that the academic verification process is complete.

| Tile | Default caption | Status on Nov. 1, 2026 | Reference |
| --- | --- | --- | --- |
| 1 | Erdős unit distance conjecture disproved | New AI-discovered counterconstruction; independently checked by mathematicians. | [OpenAI May 20, 2026](https://openai.com/index/model-disproves-discrete-geometry-conjecture/) |
| 2 | Navier–Stokes solved | OpenAI announced a new AI-generated finite-time blowup proof September 8, with Lean formalization. Claim still under external mathematical review; not yet recognized by the Clay Mathematics Institute as a resolved Millennium Prize problem. | [OpenAI September 8](https://openai.com/index/navier-stokes-solution/); [Nature](https://www.nature.com/articles/d41586-026-02842-5) |
| 3 | Exponential Time Hypothesis is false | OpenAI announced a new deterministic subexponential algorithm and ETH refutation October 26. AI-produced proof and formalization released; independent specialist group organizing review. This is **not** a resolution of P versus NP. | [OpenAI October 26](https://openai.com/index/building-scientific-understanding-with-academic-communities/) |
| 4 | Jacobian conjecture disproved in 3D | New Claude-assisted counterexample in dimension three (and therefore all higher dimensions). Independently verified in Isabelle/HOL. The plane case remains open. | [Isabelle AFP July 20](https://isa-afp.org/entries/Jacobian_Counterexample.html) |
| 5 | Sendov's conjecture proved | New all-degree AI-assisted proof; Terence Tao digested and separately formalized the argument. | [Tao August 12](https://terrytao.wordpress.com/2026/08/12/a-digestion-of-the-proof-of-sendovs-conjecture/) |
| 6 | Crouzeix's conjecture proved | New proof: independent AI-assisted results by Shanmu Jin and by Lorist and Schwenninger. | [TU Delft September 14](https://www.tudelft.nl/en/2026/eemcs/crouzeixs-mathematical-puzzle-has-finally-been-solved) |
| 7 | Köthe's conjecture disproved | New AI-discovered counterexample to the longstanding ring-theory conjecture. A Lean proof accompanies it, and an exposition was reviewed by algebraists Böhmler and Marczinzik. This is **not merely formalizing an old proof**. | [Original code and provenance](https://github.com/tadamcz/koethe); [arXiv 2609.07996](https://arxiv.org/abs/2609.07996) |
| 8 | Bidwell's packing is globally optimal | New October 2026 candidate proofs of global optimality for the known Bidwell 1998 17-square construction, including a Lean formalization. Independent reproduction/acceptance is still pending. | [Squares Project case](https://squaremath.org/cases/17.html); [formalization report](https://squaremath.org/result/t-154.html) |

## Optional seventh tile: Yang–Mills existence proof claimed

To replace Köthe's conjecture in tile 7, add `--include-yang-mills` when
rendering `--layout packing-experiment`.

OpenAI announced October 26, 2026 that its models had produced a *new*
mathematical existence proof for certain interacting four-dimensional quantum
field theories, including pure Yang–Mills theory. That would address the
**existence part** of the Millennium Prize question; it does **not prove a
mass gap**. The mathematical artifacts have not been publicly released at the
request of the external working group, and specialist verification is pending.
The accurate compact caption is **"Yang–Mills existence proof claimed"**, not
"Yang–Mills solved".

- [OpenAI announcement, Oct. 26](https://openai.com/index/building-scientific-understanding-with-academic-communities/)
- [Clay Mathematics Institute: Yang–Mills and the Mass Gap](https://www.claymath.org/millennium/yang-mills-the-maths-gap/)

## Figure and layout

The square centers, rotations, and enclosing side length used for the watermark
and packing mosaic come from a certificate of Bidwell's 1998 construction:
[Overbeck's upper-packing certificate](https://github.com/Kleddamag/the-seventeenth-square-candidate/blob/main/upper-packing-certificate.json).
The packed arrangement is rotated 180 degrees to match the widely reproduced
view with four axis-aligned squares at the top and three at the bottom.
The tilted bottom-right caption and bottom-right axis-aligned "real shit?"
reaction are maintained in the packing mosaic.

In the four-row stacked layout, the packing diagram is a faint watermark on
**the last text cell only** and touches that cell's border. Other text cells
have white backgrounds.
