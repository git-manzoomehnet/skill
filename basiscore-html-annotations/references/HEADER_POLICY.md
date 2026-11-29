# Header annotation policy — dev.3

Mandatory for all new header annotations. The full header remains a CALL, even if it has no dynamic children. Logo (including link, src, alt), language selector, and every top-level navigation item (label and link) remain static. Never annotate these as dynamic. Repetition alone is not evidence of dynamic data.

Inspect desktop/mobile menus and inventory each existing submenu separately. Ask the owner in one concise question which existing submenu branches are CMS/data-driven (e.g. products, projects, about). Do not assume from the label or presence of children. If already explicitly confirmed, do not ask again. If unanswered, keep the branch unchanged and record pending; do not block other confirmed regions. Never invent missing submenus. Only confirmed dynamic category lists are annotated; fixed submenus remain static. Use PRINT for flat category lists or TREE for actual hierarchical categories, with unresolved source contract. The root must be the submenu list, not its top-level item or entire nav. No BC nesting inside leaf commands. Footer rules are governed by FOOTER_POLICY.md.

Record each decision in the manifest `headerMenuDecisions` array: `region` (planned unique region ID), `header` (CALL region ID), `label`, `status` (dynamic/static/pending), `hasSubmenu` (boolean). For dynamic entries use the same region ID in HTML and manifest, with parent equal to header or an approved container within it. Static/pending entries must not have a region. The validator checks declared decisions, not semantic identification of DOM elements; human review of actual markup remains mandatory. Do not generate runtime code in annotation-only mode.


Mandatory footer policy: read `references/FOOTER_POLICY.md` (or `FOOTER_POLICY.md` within references). Separate contact regions, company introduction (About Us) as an independent PRINT region, social links dynamic, all other content static except confirmed existing category submenus. This overrides earlier broad footer guidance.

For alternative face templates use FACE_FILTER_POLICY.md; preserve approved filters and convert all prototypes, including inside INC files.
