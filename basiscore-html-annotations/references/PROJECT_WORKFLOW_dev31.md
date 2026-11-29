# Project workflow — dev.31 (current)

Read `PROJECT_WORKFLOW_dev30.md` for all unchanged rules. This revision supersedes only conflicting CALL ownership and responsive-source rules. The skill authors the semantic selector plan after reviewing the full front end. The user supplies project-specific IDs, not the selectors.

## CALL ownership and dependency boundaries

A component's location in the HTML does not determine its semantic owner. For a shared, position-independent floating contact widget, first inspect all pages, CSS, JS, parent/stacking context, and presence. Record the reviewed relocation in the plan (legacy `relocateTo`, `relocationReview` with nonempty `css`, `js`, `parent`, `presence`), or an explicitly reviewed `detachedParts` dependency of the owning CALL. Use only components actually present on that page. No separate INC for the widget.

* If the dependency immediately follows its owner (whitespace/comments only in between), extend `endSelector` to the end of the dependency. `BC:END` comes after the dependency closing tag. Its dynamic children use the owning CALL as their `parent`; the manifest records `callParts` and `mergedDependencies`.
* If separated by other content, keep preview HTML in its original location. `data-bc-detached-part`, `data-bc-call-owner` and `data-bc-call-placement="after"` explicitly identify the destination in HTML; `detachedParts` and `detachedOwner` identify ownership in the manifest. Convert by moving the rendered dependency to the end of the owning INC, never by enclosing intervening main content or inventing ownership at conversion. Remove it from the original position; keep exactly one CALL.
* A page without the owning footer/header keeps its component inline. Shared INCs must still be used by at least two distinct pages. Do not force relocation where parent, layout, JS ordering, or CSS dependencies are unsafe. Current executable detached relocation supports direct body siblings; nested/interleaved or root-level dynamic dependencies require explicit reviewed restructuring or inline preservation. Do not change external CSS/JS.

## Responsive DataMember identity

Compare the complete compiled DBSource attributes and Member parameters in the same producer scope: source, MID, LID, CATID/usedforid, request, BLGID, Size, TypeID, PropertyID, perpage, link, postsql, format and all other emitted parameters. Different faces, CSS breakpoints or HTML structures alone are not reasons for separate data members. Reuse an existing member if the compiled parameters are identical. Never deduplicate just because the visible titles match. Symbolic project keys remain distinct until the actual IDs are supplied.

The internal plan must identify reviewed desktop/mobile source pairs, including fallback pairs. Use a descriptive desktop member name and identify the mobile source with `mobileOf`, or use this page-level macro (after dev.30 sidebar sources are prepared):

```json
{"responsivePairs":[{"desktop":"blog.related0","mobile":"blog.related3","member":"related-product"},{"desktop":"blog.fallback0","mobile":"blog.fallback3","member":"fallback-product"}]}
```

If the data contract is identical, both logical source IDs resolve to `db.related-product` (one producer member). If the image size or any other source parameter differs, the mobile source resolves to `db.related-product-vmobile`. Further distinct mobile variants get `-2-vmobile`, etc. An already identical source is reused rather than duplicated, even if it was used by a different region. Face and binding differences are preserved. For an existing plan with no explicit responsive pairing, review actual responsive DOM and supply pair metadata; do not guess mobile roles from numeric suffixes. The review manifest's `sources.*.output` exposes the resolved member names; generation recomputes them with final IDs and updates every reference and empty-data condition. A desktop/mobile pair must belong to the same scope.

## Verification and limits

Run `python -m unittest discover -s tests -v`. New tests cover adjacent and separated dependencies in one shared INC, no-footer page, equal and differing Size, other differing producer parameters and full responsive annotation/conversion. The checks are static; no live BasisCore compiler was used. The full demo project project is not regenerated in this skill-only revision. Keep a Git repository private until the historical fixtures and examples have been reviewed for publication rights and client-specific data.
