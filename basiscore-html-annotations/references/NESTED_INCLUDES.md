# Nested annotations and include planning — dev.2

This is an authoring standard, not BasisCore runtime syntax. Annotation-only: preserve the complete preview and original values. No INC extraction or runtime code generation.

1. Identify the entire header/footer root (including dependent wrappers where appropriate); mark as call. Record planned `fragment` such as `header.inc` in manifest, unresolved until approved. Other reusable fragments require project confirmation.
2. Recursively inspect all descendants, even inside call, menu, submenu and repeat prototypes. Use independent regions for independent sources. Explicit `parent` on START and manifest must equal nearest enclosing region; END only needs id. IDs globally unique. No crossing boundaries. Each root must be contained in its parent's root.
3. Apply `HEADER_POLICY.md`: keep logo, language and top-level navigation static; audit confirmed dynamic submenu levels, contact phones and tel links, email and mailto, address and map links, social URL/icon/label, footer menus, copyright and other editable content when present. Keep static controls, CSS classes, icons and JS hooks unless explicitly data-driven. Do not add absent content. Record intentionally static and ambiguous items in coverage audit.
4. Use data-bc-field on leaf text; data-bc-attr-* on actual intended attributes. Declare fields in nearest region's logical source. Phone display and tel URL are separate fields. Source contracts remain unresolved; field names are proposals, not backend mappings. For confirmed hierarchical submenu categories use one tree region and a child slot with a proposed, unresolved hierarchy contract, or separate sibling regions where appropriate. Never nest BC regions inside print/list/tree or any leaf command. HTML submenus and tree child slots are not BC regions.
5. Validate stack pairing, parent consistency, root containment, and local source/role ownership. Parent call has no source by default and must not inherit children's fields. Child face/mock counts must not leak into parent. Legacy flat manifests still validate. For this phase keep nested content inline in the original HTML; already separate include files require individual annotated previews and explicit project-level linkage review (multi-file validation is not implemented).
6. Deliver annotated HTML, new manifest, coverage audit, validation output and unresolved contracts. Do not claim static PASS means complete semantic coverage or runtime compatibility.

Example: `assets/nested-includes.preview.html` and `assets/bc.manifest.nested.v0.3.0-dev.5.json`.

## Command nesting policy (dev.2)
Read `references/command-registry.json` (relative to skill root) as the authoritative editable registry. Only commands with `allowsChildren: true` may own immediate BC child regions; currently call, group and server repeater, per project owner. All others are leaves. Ordinary HTML nesting, view faces and tree child slots remain allowed. Target/source restrictions still apply independently (server group and repeater documented; client repeater nesting unverified). In annotation-only mode do not extract; for explicit conversion use INCLUDE_CONVERSION.md and convert_pages.py.


Mandatory footer policy: read `references/FOOTER_POLICY.md` (or `FOOTER_POLICY.md` within references). Separate contact regions, company introduction (About Us) as an independent PRINT region, social links dynamic, all other content static except confirmed existing category submenus. This overrides earlier broad footer guidance.
